"""Pinned new-A/new-C retrieval integration through unchanged O and real B."""
from __future__ import annotations

import argparse
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_ab_live_no_rag as live
from scripts import run_abc_integration as common

ROOT = common.ROOT
DEFAULT_CONFIG = ROOT / 'docs/integration/config.abc-retrieval.live.example.json'
PUBLIC = ROOT.parent / 'reliable_codegen_framework/experiments/abc-retrieval-20261205'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    secret = os.environ.get('DEEPSEEK_API_KEY')
    if secret and secret in text:
        raise RuntimeError('Credential in integration record')
    path.write_text(text, encoding='utf-8', newline='\n')


def preflight(config, config_path=DEFAULT_CONFIG):
    if set(config) != {'sources','provider','a_sdk','runtime','image','retrieval','output_root'}:
        raise ValueError('Unexpected retrieval integration configuration')
    provider = config['provider']
    if (provider['base_url'] != 'https://api.deepseek.com' or provider['model'] != 'deepseek-flash'
            or provider['api_key_env'] != 'DEEPSEEK_API_KEY' or provider['max_calls'] != 2):
        raise ValueError('Use the selected official provider, at most one decide and one assess')
    if config['runtime']['routing_mode'] != 'always_rag' or config['runtime']['max_repairs'] != 1:
        raise ValueError('This experiment fixes always_rag and at most one repair')
    if config['a_sdk']['context_profile']['max_evidence_tokens'] <= 0:
        raise ValueError('Authorize a nonzero evidence allowance')
    # Pinned O reserves four model allowances for retrieve after generate/decide.
    profile=config['a_sdk']['context_profile'];limits=config['runtime']['budget_limits']
    if (limits['model_calls'] < 6 or limits['tokens'] < 6*(profile['max_input_tokens']+profile['reserved_output_tokens'])
            or limits['retrieval_calls'] < 2 or limits['execution_calls'] < 3):
        raise ValueError('Total budget cannot cover the pinned O retrieval reservation')
    sources = {}
    for name, spec in config['sources'].items():
        directory = (ROOT / spec['path']).resolve()
        revision = common.git(directory, 'rev-parse', '--verify', spec['revision']+'^{commit}')
        paths = common.RUNTIME_PATHS[name]
        changed = set(common.git(directory, 'diff', '--name-only', revision, '--', *paths).splitlines())
        declared = spec.get('patches', {})
        if changed != set(declared) or common.git(directory, 'ls-files', '--others', '--exclude-standard', '--', *paths):
            raise ValueError(f'{name} differs from its declared source')
        if declared and name != 'A':
            raise ValueError('Only explicit A Windows compatibility patches are allowed')
        for rel, expected in declared.items():
            target = (directory/rel).resolve()
            if not target.is_relative_to(directory) or sha(target) != expected:
                raise ValueError('Declared A patch hash mismatch')
        sources[name] = {'path':str(directory),'revision':revision,'patches':declared}
    if set(sources) != {'A','B','C'} or sources['A']['path'] != sources['C']['path']:
        raise ValueError('Use the new A workspace as the source of both A and C/O')
    for spec in [config['a_sdk']['tokenizer'], config['retrieval']]:
        target = (ROOT/spec['path']).resolve()
        if sha(target) != spec['sha256']:
            raise ValueError('Tokenizer or public document snapshot changed')
    output = (ROOT/config['output_root']).resolve()
    if not output.is_relative_to(ROOT/'python_service/.interop'):
        raise ValueError('Keep raw records in the private ignored directory')
    if json.loads(Path(config_path).read_text(encoding='utf-8')) != config:
        raise ValueError('Configuration differs from its declared file')
    return {'sources':sources,'runner_sha256':sha(__file__),'config_sha256':sha(config_path),
            'dependencies':{p:version(p) for p in ['claude-agent-sdk','openai','anthropic','tokenizers','lxml']},
            'sqlite_version':sqlite3.sqlite_version,'output_root':str(output)}


def load_sources(checked):
    a = Path(checked['sources']['A']['path'])
    sys.path[:0] = [str(a), str(a/'modules/a'), str(ROOT/'python_service')]
    for name, directory in [('reliable_a',a/'modules/a'),('reliable_codegen',a),('my_c',a),('srp_b',ROOT/'python_service')]:
        if not Path(importlib.import_module(name).__file__).resolve().is_relative_to(directory):
            raise ValueError('Configured module shadowed by another checkout: '+name)


def create_real_c_module(document, index_path, tokenizer):
    from tokenizers import Tokenizer
    from my_c.adapter import create_module
    counter = Tokenizer.from_file(str((ROOT/tokenizer['path']).resolve()))
    return create_module(retrieval_config={
        'document_path':str((ROOT/document['path']).resolve()), 'index_path':index_path,
        'tokenizer_id':tokenizer['tokenizer_id'],
        'token_counter':lambda text:len(counter.encode(text,add_special_tokens=False).ids),
    })


def c_options(config):
    return {'document':config['retrieval'],
            'index_path':str((ROOT/config['output_root']/'knowledge.sqlite').resolve()),
            'tokenizer':{**config['a_sdk']['tokenizer'],
                         'tokenizer_id':config['a_sdk']['context_profile']['target_tokenizer_id']}}


def prepare(config, checked):
    load_sources(checked)
    module = create_real_c_module(**c_options(config))
    snapshot = module.knowledge_snapshot()
    manifest = {'record_version':'1.0','document':config['retrieval'], 'knowledge_snapshot_ref':snapshot,
                'tokenizer':config['a_sdk']['tokenizer'],
                'target_tokenizer_id':config['a_sdk']['context_profile']['target_tokenizer_id'],
                'source_scope':['official_docs'], 'excludes':'No task references, hidden tests or final feedback indexed.'}
    path = PUBLIC/'knowledge_manifest.json'
    if path.exists() and json.loads(path.read_text(encoding='utf-8')) != manifest:
        raise ValueError('Existing knowledge manifest differs')
    save(path,manifest)
    print(json.dumps({'prepared':str(path),'snapshot_id':snapshot['snapshot_id']}))


def run(config, checked, scenario, *, case=None, experiment=PUBLIC, index_path=None):
    load_sources(checked)
    frozen = json.loads((experiment/'runtime-freeze.json').read_text(encoding='utf-8'))
    if (frozen['runner_sha256'] != sha(__file__) or frozen['config_sha256'] != checked['config_sha256']
            or frozen['knowledge_manifest_sha256'] != sha(experiment/'knowledge_manifest.json')
            or frozen['sources'] != checked['sources']):
        raise ValueError('Source or configuration differs from pre-model freeze')
    secret = os.environ['DEEPSEEK_API_KEY']
    from reliable_codegen.orchestrator import Orchestrator, demo_inputs
    from reliable_codegen.transport import build_transport
    from reliable_codegen.utils import canonical,file_entry,files_hash
    from openai import OpenAI
    from reliable_a.sdk import public_runner

    root = Path(checked['output_root'])/scenario
    root.mkdir(exist_ok=False)
    inputs = demo_inputs()
    if case is not None:
        from scripts.dataset_pilot import build_inputs
        inputs = build_inputs(case)
    elif scenario == 'natural-rounding':
        bundle = json.loads((ROOT/'python_service/.interop/b-dataset-batch40-20261205/bundle.json').read_text(encoding='utf-8'))
        case = next(c for c in bundle['cases'] if c['id']=='HumanEval/103')
        planned=json.loads((PUBLIC/'plan.json').read_text(encoding='utf-8'))['scenarios'][0]
        if (hashlib.sha256(case['public_tests'].encode()).hexdigest()!=planned['public_hash'] or
                hashlib.sha256(case['final_tests'].encode()).hexdigest()!=planned['final_hash']):
            raise ValueError('Frozen public or hidden tests changed')
        from scripts.dataset_pilot import build_inputs
        inputs = build_inputs(case)
    elif scenario == 'controlled-add':
        inputs['task_spec']['constraints'] += ['Only src/main.py; preserve the external fixed tests.']
        for key, final in [('public_tests',False),('final_tests',True)]:
            inputs[key]['files']=[file_entry('tests/test_main.py',common.unittest_review_source(final))]
            inputs[key]['test_hash']=files_hash(inputs[key]['files'])
    else:
        raise ValueError('Unknown planned scenario')
    knowledge=json.loads((experiment/'knowledge_manifest.json').read_text(encoding='utf-8'))
    inputs['knowledge_snapshot_ref']=knowledge['knowledge_snapshot_ref']
    protected=[inputs['final_tests']['artifact_id'],inputs['final_tests']['test_hash'],
               *[f['content'] for f in inputs['final_tests']['files']]]
    runtime={**config['runtime'],'schema_version':'2.0','transport':'local','modules':{
        'A':{'factory':'scripts.run_ab_live_no_rag:create_live_a_module','options':{'sdk_config':config['a_sdk']}},
        'B':{'factory':'srp_b:create_module','options':{'state_dir':str(root/'b-state'),'image':config['image']}},
        'C':{'factory':'scripts.run_abc_retrieval_live:create_real_c_module','options':c_options(config)},
    }}
    if index_path is not None:
        runtime['modules']['C']['options']['index_path'] = str(index_path)
    seeded = case is not None and case['kind'] == 'existing_bug'
    record={'record_version':'1.0','scenario':scenario,'status':'prepared',
            'started_at':datetime.now(timezone.utc).isoformat(),'config':config,'checked':checked,
            'generation_origin':('upstream QuixBugs defective parent; real repair only' if seeded else
                                 'real A SDK' if case is not None or scenario=='natural-rounding' else
                                 'controlled add-minus fixture; real repair only'),
            'a_calls':[],'c_calls':[],'c_model_calls':[],'a_sdk_queries':[],'calls':[]}
    path=root/'integration.json'
    def persist():save(path,record)
    persist()
    original_query=public_runner._query
    async def observe(prompt,work,sdk,turn,result):
        if secret in prompt or any(marker in prompt for marker in protected):
            raise ValueError('Protected data in actual A SDK prompt')
        item={'prompt':prompt,'status':'submitted'};record['a_sdk_queries'].append(item);persist()
        try:
            text=await original_query(prompt,work,sdk,turn,result)
            item.update(status='completed',text=text);return text
        finally:
            item['usage']={k:getattr(result,k) for k in ['model_calls','input_tokens','output_tokens']};persist()
    previous=Path.cwd();engine=None
    try:
        os.chdir(checked['sources']['A']['path'])
        with ExitStack() as stack:
            stack.enter_context(live.scoped_environment({
                'ANTHROPIC_BASE_URL':'https://api.deepseek.com/anthropic','ANTHROPIC_API_KEY':secret,
                'ANTHROPIC_AUTH_TOKEN':'','CLAUDE_CODE_OAUTH_TOKEN':'','ANTHROPIC_MODEL':config['provider']['model'],
                'CLAUDE_CONFIG_DIR':str(root/'claude-config'),'DASHSCOPE_API_KEY':'runtime-provider-adapter',
            }))
            adapter=common.DeepSeekAdapter(config['provider'],secret,record['c_model_calls'],protected,persist,OpenAI)
            stack.enter_context(patch('my_c.qwen_decision.OpenAI',adapter.factory('decide')))
            stack.enter_context(patch('my_c.qwen_assessor.OpenAI',adapter.factory('assess')))
            stack.enter_context(patch.object(public_runner,'_query',observe))
            transport=build_transport(runtime);native=transport.call
            if seeded:
                from scripts.dataset_pilot import create_seed_module
                seed=create_seed_module(case,root/'seed')
            else:
                seed=common.create_a_review_module(root/'seed',native_unittest=True) if scenario=='controlled-add' else None
            if seed is not None:
                native_caps=transport.capabilities
                def capabilities(service):
                    caps=deepcopy(native_caps(service))
                    if service=='A':
                        caps['extensions']['mock']={'scope':record['generation_origin']}
                        caps['execution_guarantees']['mock']=True
                    return caps
                transport.capabilities=capabilities
            def call(service,operation,request):
                if service in ['A','C'] and (secret in canonical(request) or any(marker in canonical(request) for marker in protected)):
                    raise ValueError('Protected input to A/C')
                response=seed.call(operation,request) if seed is not None and service=='A' and operation.endswith('/generate') else native(service,operation,request)
                item={'service':service,'operation':operation,'request':request,'response':response}
                record['calls'].append(item)
                if service=='A':record['a_calls'].append(item)
                if service=='C':record['c_calls'].append(item)
                persist();return response
            transport.call=call
            engine=Orchestrator(transport,root/'o-run',**{k:runtime[k] for k in ['max_repairs','routing_mode','budget_limits','deadline_seconds']})
            record['status']='running';persist()
            with (root/'console.log').open('w',encoding='utf-8') as console,redirect_stdout(console):
                summary=engine.run(**inputs)
            details=common.collect_result(engine,inputs,protected)
            checks=details.pop('checks')
            received=[c['request']['payload']['repair_context'].get('evidence_bundle') for c in record['a_calls'] if c['operation'].endswith('/repair')]
            cited=[c['response']['payload']['data'].get('evidence_ids',[]) for c in record['a_calls']
                   if c['operation'].endswith('/repair') and c['response']['payload']['status']=='completed']
            checks.update(accepted_terminal=summary['state']=='accepted',
                          no_module_errors_or_unknown_usage=not summary['module_errors'] and not summary['unknown_usage_ids'],
                          real_retrieval_called=any(c['operation'].endswith('/retrieve') for c in record['c_calls']),
                          accepted_evidence_received_and_cited=bool(received and cited and received[0] and cited[0]) and
                            set(cited[0]).issubset({i['evidence_id'] for i in received[0]['evidence']}))
            record.update(status='finished',finished_at=datetime.now(timezone.utc).isoformat(),run_summary=summary,
                          checks=checks,**details)
            persist()
    except Exception as error:
        record.update(status='failed',error_type=type(error).__name__)
        if engine is not None:record['budget_at_failure']=engine.budget.snapshot()
        persist();raise RuntimeError('Integration failed; inspect '+str(path)) from None
    finally:
        os.chdir(previous)
    print(json.dumps({'scenario':scenario,'record':str(path),'state':summary['state'],'mock':summary['mock'],
                      'checks':record['checks'],'used':summary['budget']['used']},ensure_ascii=False))
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare',action='store_true');p.add_argument('--run',action='store_true')
    p.add_argument('--scenario',choices=['natural-rounding','controlled-add'],default='natural-rounding')
    args=p.parse_args();config=json.loads(DEFAULT_CONFIG.read_text(encoding='utf-8'));checked=preflight(config)
    if args.prepare:prepare(config,checked)
    elif args.run:run(config,checked,args.scenario)
    else:print(json.dumps({'mode':'check_only',**checked},indent=2))


if __name__=='__main__':main()

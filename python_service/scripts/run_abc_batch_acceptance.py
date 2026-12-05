"""Frozen development acceptance batch: native A/O/C and real B Docker.

Only preparation and --run execute target code; --run also calls real models.
Raw tasks, solutions, final tests and model messages remain in ignored .interop.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import json
import math
from pathlib import Path
import random
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]
from scripts import dataset_pilot as data
from scripts import run_abc_retrieval_live as chain

ROOT = chain.ROOT
PRIVATE = ROOT / 'python_service/.interop/abc-batch50-20261205'
PUBLIC = ROOT.parent / 'reliable_codegen_framework/experiments/abc-batch50-20261205'
CONFIG = PRIVATE / 'config.json'
SEED = 2026120502
CAP = {'model_calls':200, 'tokens':2000000, 'target_executions':450}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    chain.save(path, value)


def bounded(value):
    if isinstance(value, str):
        return len(value) <= 32
    if isinstance(value, list):
        return len(value) <= 32 and all(bounded(x) for x in value)
    if isinstance(value, (int, float)):
        return math.isfinite(value) and abs(value) <= 1000
    return value is None


def selected_cases():
    old = ROOT/'python_service/.interop/b-dataset-batch40-20261205'
    used = {c['id'] for bundle in [read(data.PRIVATE/'bundle.json'), read(old/'bundle.json')] for c in bundle['cases']}
    dataset = data.PRIVATE/'HumanEvalPlus-v0.1.10.jsonl.gz'
    if chain.sha(dataset) != '272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101':
        raise ValueError('Upstream release digest differs')
    eligible = {}
    for row in map(json.loads, gzip.decompress(dataset.read_bytes()).decode().splitlines()):
        source = row['prompt']+row['canonical_solution']
        tree=ast.parse(source)
        imports={a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names}
        imports|={n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.module}
        if (row['task_id'] in used or row.get('atol',0)!=0 or imports-sys.stdlib_module_names
                or not row['base_input'] or len(row['base_input'])>64
                or not all(bounded(x) for x in row['base_input'])):
            continue
        seen={data.digest(x) for x in row['base_input']};extra=[]
        for args in row['plus_input']:
            if bounded(args) and data.digest(args) not in seen:
                extra.append(args);seen.add(data.digest(args))
                if len(extra)==16:break
        if len(extra)==16:
            eligible[row['task_id']] = (row,extra)
    chosen=random.Random(SEED).sample(sorted(eligible),40)
    cases=[]
    for key in chosen:
        row,extra=eligible[key]
        cases.append({'id':key,'kind':'generation','entry':row['entry_point'],'instruction':row['prompt'],
                      'reference':row['prompt']+row['canonical_solution'],
                      'public_inputs':row['base_input']+extra[:8], 'hidden_inputs':extra[8:],
                      'source_version':'HumanEvalPlus-v0.1.10','source_sha256':data.digest(row)})
    # Reuse downloaded exact source bytes; this repair stratum has prior B-only exposure.
    pool=[c for c in read(old/'bundle.json')['cases'] if c['group']=='upstream_bug']
    from evals.runners.run_dataset_batch_eval import quix_tests
    for original in random.Random(SEED).sample(sorted(pool,key=lambda c:c['id']),10):
        name=original['entry'];source_root=old/'quixbugs'
        pairs=[json.loads(s) for s in (source_root/f'json_testcases/{name}.json').read_text().splitlines() if s.strip()]
        wrapper=(source_root/f'python_testcases/test_{name}.py').read_text(encoding='utf-8')
        skipped=[]
        for node in ast.walk(ast.parse(wrapper)):
            if (isinstance(node,ast.Compare) and isinstance(node.left,ast.Name) and node.left.id=='input_data'
                    and len(node.comparators)==1 and isinstance(node.comparators[0],ast.List)):
                skipped.append(ast.literal_eval(node.comparators[0]))
        seen=set();usable=[]
        for pair in pairs:
            key=data.digest(pair[0])
            if pair[0] not in skipped and key not in seen:
                usable.append(pair);seen.add(key)
        if len(usable)<2:raise ValueError('No disjoint final partition')
        public,hidden=usable[::2],usable[1::2]
        reference=(source_root/f'correct_python_programs/{name}.py').read_text(encoding='utf-8')
        buggy=(source_root/f'python_programs/{name}.py').read_text(encoding='utf-8')
        cases.append({'id':original['id'],'kind':'existing_bug','entry':name,
                      'instruction':f'Implement {name} in src/main.py.\n'+original['instruction'],
                      'reference':reference,'buggy':buggy,'public_tests':quix_tests(name,public),
                      'final_tests':quix_tests(name,hidden),'reference_tests':quix_tests(name,usable),
                      'public_count':len(public),'final_count':len(hidden),
                      'source_version':original['source_version'],'source_sha256':original['source_sha256'],
                      'upstream_count':len(pairs),'usable_unique_count':len(usable),
                      'upstream_slow_cases_skipped':len([p for p in pairs if p[0] in skipped])})
    return cases, {'human_pool':len(eligible),'seed':SEED,'excluded_previous_ids':sorted(used),
                   'human':'40 new task IDs; exact-comparison rows, standard library, all base inputs bounded and <=64; first 16 unique bounded extras, 8 public/8 final.',
                   'quix':'10 fixed upstream defects sampled from the prior 20 B-only tasks; default upstream slow skips retained, duplicate inputs deduplicated, even/odd unique cases public/final. Prior public exposure means development holdout, not a blind benchmark.',
                   'comparison':'Expected Python literals from the pinned canonical implementation; exact assertEqual including tuple/list types. Adapted subset, not official EvalPlus or QuixBugs score.'}


def decode_outputs(stdout, count):
    lines=[s.split(':',1)[1] for s in stdout.splitlines() if s.startswith('REFERENCE_OUTPUTS:')]
    if len(lines)!=1:raise ValueError('Missing or truncated reference outputs')
    outputs=ast.literal_eval(lines[0])
    if not isinstance(outputs,list) or len(outputs)!=count:raise ValueError('Reference output count differs')
    return outputs


def prepare():
    if (PRIVATE/'bundle.json').exists():raise ValueError('Prepared batch is immutable; do not overwrite')
    config=read(chain.DEFAULT_CONFIG);config['output_root']=str(PRIVATE.relative_to(ROOT)).replace('\\','/')
    write(CONFIG,config)
    checked=chain.preflight(config,CONFIG);chain.load_sources(checked)
    cases,selection=selected_cases()
    from evals.runners.run_live_diagnosis_eval import oracle
    # Freeze selected IDs and policies before even the reference sandbox work.
    plan={'record_version':'1.0','created_at':datetime.now(timezone.utc).isoformat(),'planned':50,
          'strata':{'real_generation':40,'upstream_defect_real_repair':10},'selection':selection,
          'case_ids':[c['id'] for c in cases],'budget_caps':CAP,'per_run':config['runtime'],
          'protocol':'Native O local transport; A real SDK generation/repair; B rules and controlled Docker; C from A 1c8c0ad with actual SQLite FTS5 retrieval and real DeepSeek decide/assess. Max one repair; no automatic retries or omitted failures.',
          'independent_oracle':'Separate Docker unittest collector on each distinct actual B execute input, after the model phase; no final feedback returned to A/C.',
          'data_policy':'No references or final tests in A/C; only pinned official Python expressions documentation indexed. Final failure stops the run. No raw tasks/model requests/final tests in Git.',
          'analysis_policy':'All 50 planned cases retained, preparation blocks counted; generation and upstream defects separate. Untriggered retrieval excluded from its denominator. Natural all-real chain distinguished from seeded repair. No claims of RAG benefit or formal M1 sign-off.'}
    write(PUBLIC/'plan.json',plan)
    journal_path=PRIVATE/'reference_checks.json';journal=read(journal_path) if journal_path.exists() else {}
    def verify(case,tests,stage):
        key=data.digest({'id':case['id'],'source':case['reference'],'tests':tests,'stage':stage})
        if key not in journal:
            journal[key]={'id':case['id'],'stage':stage,'fact':oracle(case['reference'],tests,config['image'])}
            write(journal_path,journal)
        return journal[key]['fact']
    for case in cases:
        try:
            if case['kind']=='generation':
                args=case['public_inputs']+case['hidden_inputs']
                extractor=(f'import unittest\nfrom src.main import {case["entry"]}\nclass TestOracle(unittest.TestCase):\n'
                           f'    def test_extract(self):\n        print("REFERENCE_OUTPUTS:"+repr([{case["entry"]}(*a) for a in {args!r}]))\n')
                fact=verify(case,extractor,'materialize')
                if fact['label']!='none':raise ValueError('Reference materialization '+str(fact.get('label')))
                values=decode_outputs(fact['stdout'],len(args));split=len(case['public_inputs'])
                pairs=list(zip(args,values))
                case.update(public_tests=data.test_source(case['entry'],pairs[:split]),
                            final_tests=data.test_source(case['entry'],pairs[split:]),
                            reference_tests=data.test_source(case['entry'],pairs),public_count=split,final_count=len(args)-split)
            fact=verify(case,case['reference_tests'],'assertions')
            if fact['label']!='none':raise ValueError('Reference assertion replay '+str(fact.get('label')))
            case['preparation_status']='ready'
        except (ValueError,SyntaxError,RecursionError) as error:
            case.update(preparation_status='blocked_reference',preparation_reason=str(error))
        print(json.dumps({'prepared':case['id'],'status':case['preparation_status']}),flush=True)
    write(PRIVATE/'bundle.json',{'cases':cases})
    manifest={'record_version':'1.0','bundle_sha256':chain.sha(PRIVATE/'bundle.json'),
              'source_urls':['https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10',
                             'https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf'],
              'licenses':{'HumanEvalPlus':'Apache-2.0; original HumanEval MIT','QuixBugs':'MIT'},
              'cases':[{k:c[k] for k in ['id','kind','entry','source_version','source_sha256','preparation_status']}
                       |{k:c.get(k) for k in ['public_count','final_count','preparation_reason']}
                       |{k+'_sha256':data.digest(c[k].encode()) for k in ['reference','public_tests','final_tests'] if k in c}
                       for c in cases]}
    write(PUBLIC/'dataset_manifest.json',manifest)
    write(PUBLIC/'knowledge_manifest.json',read(chain.PUBLIC/'knowledge_manifest.json'))
    frozen={**checked,'batch_runner_sha256':chain.sha(__file__),
            'knowledge_manifest_sha256':chain.sha(PUBLIC/'knowledge_manifest.json'),
            'dataset_manifest_sha256':chain.sha(PUBLIC/'dataset_manifest.json'),
            'plan_sha256':chain.sha(PUBLIC/'plan.json'),'created_at':datetime.now(timezone.utc).isoformat(),
            'helpers':{str(Path(p).relative_to(ROOT)).replace('\\','/'):chain.sha(p) for p in [data.__file__,
                       chain.live.__file__,chain.common.__file__,ROOT/'evals/runners/run_live_diagnosis_eval.py',
                       ROOT/'evals/runners/run_dataset_batch_eval.py']}}
    write(PUBLIC/'runtime-freeze.json',frozen)
    print(json.dumps({'ready':sum(c['preparation_status']=='ready' for c in cases),'planned':len(cases)}),flush=True)


def validate_freeze():
    config=read(CONFIG);checked=chain.preflight(config,CONFIG);frozen=read(PUBLIC/'runtime-freeze.json')
    expected={'batch_runner_sha256':chain.sha(__file__),'runner_sha256':chain.sha(chain.__file__),
              'config_sha256':chain.sha(CONFIG),'knowledge_manifest_sha256':chain.sha(PUBLIC/'knowledge_manifest.json'),
              'dataset_manifest_sha256':chain.sha(PUBLIC/'dataset_manifest.json'),'plan_sha256':chain.sha(PUBLIC/'plan.json'),
              'sources':checked['sources']}
    if any(frozen[k]!=v for k,v in expected.items()):raise ValueError('Frozen experiment changed')
    if any(chain.sha(ROOT/p)!=digest for p,digest in frozen['helpers'].items()):raise ValueError('Helper changed')
    if chain.sha(PRIVATE/'bundle.json')!=read(PUBLIC/'dataset_manifest.json')['bundle_sha256']:
        raise ValueError('Frozen tests or task bytes changed')
    chain.load_sources(checked)
    return config,checked,read(PRIVATE/'bundle.json')['cases']


def record_path(index):
    return PRIVATE/f'case-{index:03d}'/'integration.json'


def usage(record):
    summary=record.get('run_summary') or {'budget':record.get('budget_at_failure',{})}
    return summary.get('budget',{}).get('used',{})


def reconciled(record):
    summary=record.get('run_summary',{})
    budget=summary.get('budget',record.get('budget_at_failure',{}))
    return (record['status'] in ['finished','failed'] and not summary.get('unknown_usage_ids')
            and not budget.get('unknown_usage_ids') and not budget.get('pending')
            and not any(budget.get('reserved',{}).values())
            and all(q['status']=='completed' for q in record.get('a_sdk_queries',[]))
            and all(q.get('status')=='completed' for q in record.get('c_model_calls',[])))


def execution_agrees(fact):
    if fact['b_call_status']!='completed':return False
    if fact['truth']=='none':
        return fact['b_test_outcome']=='passed' and fact['b_execution_status']=='completed'
    if fact['truth']=='timeout':return fact['b_execution_status']=='timeout'
    return fact['b_test_outcome']=='failed'


def run():
    config,checked,cases=validate_freeze()
    for index,case in enumerate(cases):
        if case['preparation_status']!='ready':continue
        records=[read(record_path(i)) for i in range(len(cases)) if record_path(i).exists()]
        if any(not reconciled(r) for r in records):raise ValueError('Unknown or in-flight result: reconcile before continuing; never retry')
        if record_path(index).exists():continue
        totals={k:sum(usage(r).get(k,0) for r in records) for k in ['model_calls','tokens','execution_calls']}
        if totals['model_calls']+4>CAP['model_calls'] or totals['tokens']+250000>CAP['tokens']:
            raise ValueError('Batch cost cap reached before next task')
        try:
            chain.run(config,checked,f'case-{index:03d}',case=case,experiment=PUBLIC,
                      index_path=ROOT/'python_service/.interop/abc-retrieval-20261205/knowledge.sqlite')
        except RuntimeError:
            if not record_path(index).exists() or not reconciled(read(record_path(index))):raise
            print(json.dumps({'case':case['id'],'status':'failed_preserved'}),flush=True)


def analyze():
    config,checked,cases=validate_freeze()
    from evals.runners.run_live_diagnosis_eval import oracle
    journal_path=PRIVATE/'independent_checks.json';journal=read(journal_path) if journal_path.exists() else {}
    references=read(PRIVATE/'reference_checks.json')
    rows=[]
    for index,case in enumerate(cases):
        row={k:case[k] for k in ['id','kind','preparation_status']}
        if not record_path(index).exists():
            rows.append(row|{'state':'not_run'});continue
        record=read(record_path(index));summary=record.get('run_summary',{})
        row.update(state=summary.get('state',record['status']),mock=summary.get('mock'),
                   stop_reason=summary.get('stop_reason'),used=usage(record),
                   module_errors=summary.get('module_errors',[]),unknown_usage_ids=summary.get('unknown_usage_ids',[]),
                   checks=record.get('checks',{}),executions=record.get('executions',[]),
                   calls=[{'service':c['service'],'operation':c['operation'],'status':c['response']['payload']['status'],
                           'error_code':(c['response']['payload'].get('error') or {}).get('code')} for c in record['calls']],
                   independent=[],diagnoses=[],c_decisions=[],retrieval=[],
                   assessments=[{k:v for k,v in a.items() if k in ['assessment_id','accepted_ids','rejected_ids',
                                'unassessed_ids','completion_status','recommended_fallback','support_level']}
                                for a in record.get('assessments',[])],
                   record_sha256=chain.sha(record_path(index)))
        for call in record['calls']:
            request=call['request']['payload'];response=call['response']['payload'];value=response.get('data') or {}
            if call['service']=='B' and call['operation'].endswith('/execute'):
                source=next(f['content'] for f in request['code_artifact']['files'] if f['path']=='src/main.py')
                tests='\n'.join(f['content'] for f in request['test_artifact']['files'])
                key=data.digest({'source':source,'tests':tests,'image':config['image']})
                if key not in journal:
                    spent=(sum(x['fact'].get('target_executions',0) for x in references.values())+
                           sum(x.get('target_executions',0) for x in journal.values())+
                           sum(usage(read(record_path(i))).get('execution_calls',0) for i in range(len(cases)) if record_path(i).exists()))
                    if spent>=CAP['target_executions']:raise ValueError('Target execution cap reached')
                    journal[key]=oracle(source,tests,config['image']);write(journal_path,journal)
                truth=journal[key]
                row['independent'].append({'execution_id':value.get('execution_id'),'purpose':request.get('purpose'),
                                           'truth':truth.get('label'),'truth_reason':truth.get('reason'),
                                           'b_test_outcome':value.get('test_outcome'),'b_execution_status':value.get('execution_status'),
                                           'b_call_status':response['status']})
            if call['operation'].endswith('/diagnose') and 'diagnosis_report' in value:
                report=value['diagnosis_report'];failure=request['failure_source']
                row['diagnoses'].append({'failure_class':report['failure_class'],
                                         'execution_id':failure.get('execution_result',{}).get('execution_id'),
                                         'execution_calls':response['usage']['execution_calls']})
            if call['operation'].endswith('/decide'):
                row['c_decisions'].append(value)
            if call['operation'].endswith('/retrieve'):
                # Queries may contain task text; export only a digest and metadata.
                queries=request.get('retrieval_decision',{}).get('queries',[])
                row['retrieval'].append({'query_sha256':data.digest(queries),
                                          'status':response['status'],'result_keys':sorted(value),
                                          'evidence_count':len(value.get('collection',{}).get('items',[]))})
        rows.append(row)
        print(json.dumps({'analyzed':case['id'],'state':row['state']}),flush=True)
    # Decide responses can contain prose copied from task prompts. Export only routing metadata.
    for row in rows:
        row['c_decisions']=[{k:v for k,v in item.items() if k in ['decision','retrieval_decision','next_action','should_retrieve']}
                            for item in row.get('c_decisions',[])]
    operations=sorted({c['operation'] for r in rows for c in r.get('calls',[])})
    b_facts=[f for r in rows for f in r.get('independent',[])]
    known=[f for f in b_facts if f['truth'] is not None]
    correct=[f for f in known if execution_agrees(f)]
    diagnoses=[]
    for row in rows:
        by_id={f['execution_id']:f for f in row.get('independent',[]) if f['execution_id']}
        for d in row.get('diagnoses',[]):
            fact=by_id.get(d['execution_id'])
            if fact and fact['truth'] is not None:diagnoses.append(d|{'truth':fact['truth']})
    metrics={kind:{'planned':sum(c['kind']==kind for c in cases),
                   'ran':sum(r['kind']==kind and r['state']!='not_run' for r in rows),
                   'accepted':sum(r['kind']==kind and r['state']=='accepted' for r in rows),
                   'states':dict(Counter(r['state'] for r in rows if r['kind']==kind))}
             for kind in ['generation','existing_bug']}
    for kind,item in metrics.items():
        group=[r for r in rows if r['kind']==kind]
        item['initial_public_passed']=sum(bool(r.get('executions')) and r['executions'][0]['purpose']=='feedback'
                                          and r['executions'][0]['test_outcome']=='passed' for r in group)
        item['repair_requested']=sum(any(c['operation'].endswith('/repair') for c in r.get('calls',[])) for r in group)
        item['accepted_after_repair']=sum(r['state']=='accepted' and any(c['operation'].endswith('/repair')
                                         for c in r.get('calls',[])) for r in group)
    analysis={'record_version':'1.0','generated_at':datetime.now(timezone.utc).isoformat(),
              'scope':'Real C is the implementation from A 1c8c0ad; seeded upstream initial candidates remain labeled. Development acceptance only; no formal sign-off or paired RAG benefit claim.',
              'metrics':metrics,'states':dict(Counter(r['state'] for r in rows)),
              'used':{k:sum(r.get('used',{}).get(k,0) for r in rows) for k in ['model_calls','tokens','execution_calls','retrieval_calls']},
              'target_executions':{'preparation':sum(x['fact'].get('target_executions',0) for x in references.values()),
                                   'independent':sum(x.get('target_executions',0) for x in journal.values())},
              'b_execution_agreement':{'correct':len(correct),'known':len(known),'unknown':len(b_facts)-len(known)},
              'b_diagnosis_accuracy':{'correct':sum(d['failure_class']==d['truth'] for d in diagnoses),'known':len(diagnoses),
                                      'diagnosis_target_executions':sum(d['execution_calls'] for d in diagnoses)},
              'coverage':{
                  'retrieval_triggered':sum(bool(r.get('retrieval')) for r in rows),
                  'assessment_triggered':sum(any(c['operation'].endswith('/assess') for c in r.get('calls',[])) for r in rows),
                  'accepted_evidence_received_and_cited':sum(r.get('checks',{}).get('accepted_evidence_received_and_cited',False) for r in rows),
                  'natural_all_eight_and_accepted':[r['id'] for r in rows if r['kind']=='generation'
                      and r['state']=='accepted' and r.get('mock') is False and r.get('checks',{}).get('all_eight_operations')],
                  'hidden_protection_failures':[r['id'] for r in rows if r.get('checks',{}).get('hidden_tests_absent_from_a_c') is False],
                  'unsettled_records':[cases[i]['id'] for i in range(len(cases)) if record_path(i).exists() and not reconciled(read(record_path(i)))]},
              'operations':operations,'rows':rows}
    write(PUBLIC/'analysis.json',analysis)
    print(json.dumps({k:v for k,v in analysis.items() if k!='rows'},ensure_ascii=False),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['select','prepare','run','analyze'])
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.action=='select':
        cases,selection=selected_cases();print(json.dumps({'selection':selection,'cases':[{k:c[k] for k in ['id','kind','entry']} for c in cases]},ensure_ascii=False));return
    if not args.execute:parser.error('--execute required for target sandbox and/or real model calls')
    {'prepare':prepare,'run':run,'analyze':analyze}[args.action]()


if __name__=='__main__':main()

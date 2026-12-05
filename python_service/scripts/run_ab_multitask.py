"""Run the frozen A/B multi-task handoff experiment through existing O/no_rag."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_ab_live_no_rag as live

ROOT = live.ROOT
sys.path.insert(0, str(ROOT))
PRIVATE = ROOT / 'python_service/.interop/ab-multitask-20261205'
PUBLIC = ROOT.parent / 'reliable_codegen_framework/experiments/ab-multitask-20261205'


def sha(value):
    return hashlib.sha256(value).hexdigest()


def write(path, value):
    body = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    secret = os.environ.get('DEEPSEEK_API_KEY')
    if secret and secret in body:
        raise RuntimeError('Credential in experiment record')
    path.write_text(body, encoding='utf-8', newline='\n')


def load_cases():
    old = ROOT / 'python_service/.interop/dataset-pilot-20261205/bundle.json'
    new = ROOT / 'python_service/.interop/b-dataset-batch40-20261205/bundle.json'
    lookup = {c['id']: c for c in json.loads(old.read_text(encoding='utf-8'))['cases']}
    added = {c['id']: c for c in json.loads(new.read_text(encoding='utf-8'))['cases']}
    for cid in ['HumanEval/103', 'HumanEval/115']:
        case = deepcopy(added[cid])
        case['provenance'] = {'dataset': 'HumanEvalPlus-v0.1.10', 'record_sha256': case['source_sha256'],
                              'frozen_bundle': 'b-dataset-batch40-20261205/bundle.json'}
        lookup[cid] = case
    manifest = json.loads((PUBLIC / 'dataset_manifest.json').read_text(encoding='utf-8'))
    cases = []
    for item in manifest['cases']:
        case = lookup[item['id']]
        if sha(json.dumps(case, ensure_ascii=False, sort_keys=True).encode()) != item['case_sha256']:
            raise ValueError('Frozen dataset case changed')
        cases.append((item['scenario'], case))
    return cases


def observed_query(native, observations, path, protected):
    """Observe real SDK output; never rewrite the prompt, response or usage."""
    async def call(prompt, work, sdk, turn, result):
        if any(marker in prompt for marker in protected):
            raise RuntimeError('Protected test content in A SDK prompt')
        entry = {'status': 'submitted', 'prompt': prompt}
        observations.append(entry)
        write(path, observations)
        try:
            text = await native(prompt, work, sdk, turn, result)
            entry.update(status='completed', text=text)
            return text
        finally:
            entry['usage'] = {key: getattr(result, key) for key in ['model_calls', 'input_tokens', 'output_tokens']}
            write(path, observations)
    return call


def run_case(config, scenario, case):
    directory = PRIVATE / case['id'].replace('/', '_')
    if directory.exists() and any(directory.iterdir()):
        raise ValueError('Existing task records require reconciliation before another request')
    directory.mkdir(exist_ok=True)
    options = deepcopy(config)
    options['output_root'] = str(directory.relative_to(ROOT).as_posix())
    checked = live.preflight(options)
    sys.path[:0] = [str(Path(checked['sources']['A']['path']) / 'modules/a'), str(Path(checked['sources']['C']['path']))]
    runner = importlib.import_module('reliable_a.sdk.public_runner')
    observations = []
    observer = observed_query(runner._query, observations, directory / 'a-sdk-observations.json', [case['final_tests']])
    with patch.object(runner, '_query', observer):
        record, path = live.run(options, checked, scenario=scenario, task_case=case)
    # Exact source/test lineage is checked by O; retain additional feedback checks
    # for natural failures too, rather than checking only the seeded scenario.
    repairs = [c for c in record['a_calls'] if c['operation'].endswith('/repair')]
    checks = deepcopy(record['checks'])
    expected_origin = 'real_sdk' if scenario == 'natural' else 'upstream_dataset_bug'
    checks['generation_origin_matches_scenario'] = all(
        c['origin'] == expected_origin for c in record['a_calls'] if c['operation'].endswith('/generate'))
    checks['observed_A_calls_match_usage'] = len(observations) == sum(
        c['response']['payload']['usage']['model_calls'] for c in record['a_calls'])
    if repairs:
        public = [e for e in record['executions'] if e['purpose'] == 'feedback']
        checks['repair_received_B_failure'] = all(
            c['request']['payload']['repair_context']['failure_source']['execution_result']['execution_id'] == public[0]['execution_id']
            for c in repairs)
        checks['repair_preserved_fixed_tests'] = all(
            c['response']['payload']['status'] != 'completed' or
            c['response']['payload']['data']['preserved_test_hash'] == record['public_test_hash'] for c in repairs)
    return {'case_id': case['id'], 'scenario': scenario, 'record': str(path),
            'state': record['run_summary']['state'], 'mock': record['run_summary']['mock'],
            'natural_repair_covered': record['natural_repair_covered'], 'checks': checks,
            'executions': record['executions'], 'used': record['run_summary']['budget']['used'],
            'unknown_usage_ids': record['run_summary']['unknown_usage_ids'],
            'a_calls': [{'operation': c['operation'], 'origin': c['origin'], 'status': c['response']['payload']['status'],
                         'reason': (c['response']['payload']['data'] or {}).get('reason'),
                         'usage': c['response']['payload']['usage']} for c in record['a_calls']]}


def run(config, checked, cases, *, resume=False):
    sys.path.insert(0, checked['sources']['C']['path'])
    frozen = json.loads((PUBLIC / 'plan-amendment.json').read_text(encoding='utf-8'))
    if (sha(Path(__file__).read_bytes()) != frozen['batch_runner_sha256'] or
            sha(Path(live.__file__).read_bytes()) != frozen['live_runner_sha256'] or
            sha(live.DEFAULT_CONFIG.read_bytes()) != frozen['config_sha256'] or
            sha((PUBLIC / 'dataset_manifest.json').read_bytes()) != frozen['manifest_sha256'] or
            checked['sources'] != frozen['checked_sources']):
        raise ValueError('Configuration or runner differs from pre-model freeze')
    plan = json.loads((PUBLIC / 'plan.json').read_text(encoding='utf-8'))
    index_path = PRIVATE / 'batch_index.json'
    if index_path.exists():
        if not resume:
            raise ValueError('Existing batch requires explicit reconciliation, not silent repetition')
        journal = json.loads(index_path.read_text(encoding='utf-8'))
        pending = journal.get('in_flight')
        directory = PRIVATE / pending.replace('/', '_') if pending else None
        if (journal['status'] != 'running' or not pending or directory is None or
                not directory.is_dir() or any(directory.iterdir())):
            raise ValueError('Resume requires an interrupted task with no model or target records')
        journal.setdefault('resume_checks', []).append({'case_id': pending,
            'basis': 'Explicit resume: fresh source preflight passed; interrupted task directory is empty; no API or target work recorded.'})
    else:
        if resume:
            raise ValueError('No existing batch to resume')
        journal = {'status': 'running', 'started_at': datetime.now(timezone.utc).isoformat(), 'rows': [], 'new_reference_checks': []}
    write(index_path, journal)
    from evals.runners.run_live_diagnosis_eval import oracle
    for _, case in cases:
        if case['id'] in {'HumanEval/103', 'HumanEval/115'}:
            prior_check = [c for c in journal['new_reference_checks'] if c['case_id'] == case['id']]
            if prior_check:
                if len(prior_check) != 1 or prior_check[0]['fact']['label'] != 'none':
                    raise ValueError('Existing reference result requires reconciliation')
                continue
            fact = oracle(case['reference'], case['final_tests'], config['image'])
            journal['new_reference_checks'].append({'case_id': case['id'], 'fact': fact})
            write(index_path, journal)
            if fact['label'] != 'none':
                raise RuntimeError('New hidden reference suite failed; no model requests submitted')
    prior = [json.loads(p.read_text(encoding='utf-8'))['run_summary']['budget']['used'] for p in
             (PRIVATE / 'diagnostic-before-fix').glob('*/integration.json')]
    for scenario, case in cases:
        if any(row['case_id'] == case['id'] for row in journal['rows']):
            continue
        spent = {key: sum(row['used'][key] for row in journal['rows']) + sum(row[key] for row in prior)
                 for key in ['tokens', 'model_calls', 'execution_calls']}
        limits = plan['limits']
        if (spent['tokens'] + config['runtime']['budget_limits']['tokens'] > limits['tokens_total'] or
                spent['model_calls'] + (3 if scenario == 'natural' else 2) > limits['model_calls_total'] or
                spent['execution_calls'] + 5 > limits['target_execution_calls']):
            raise RuntimeError('Cumulative experiment limit cannot admit another task')
        journal['in_flight'] = case['id']; write(index_path, journal)
        try:
            row = run_case(config, scenario, case)
        except subprocess.CalledProcessError as error:
            journal.setdefault('driver_errors', []).append({'case_id': case['id'], 'type': type(error).__name__,
                'returncode': error.returncode, 'stderr': error.stderr})
            write(index_path, journal)
            raise
        journal['rows'].append(row); journal.pop('in_flight'); write(index_path, journal)
        print(json.dumps({'case': case['id'], 'scenario': scenario, 'state': row['state'],
                          'natural_repair': row['natural_repair_covered'], 'used': row['used']}), flush=True)
        if row['unknown_usage_ids']:
            raise RuntimeError('Unknown model usage requires reconciliation before another task')
    journal.update(status='finished', finished_at=datetime.now(timezone.utc).isoformat())
    write(index_path, journal)
    print(json.dumps({'record': str(index_path), 'finished_tasks': len(journal['rows'])}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--resume', action='store_true', help='Only reconcile an interrupted task that has no API/target records')
    args = parser.parse_args()
    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding='utf-8'))
    checked = live.preflight(config); cases = load_cases()
    if not args.run:
        print(json.dumps({'mode': 'check_only', 'cases': [c['id'] for _, c in cases], 'sources': checked['sources']}, indent=2))
        return
    run(config, checked, cases, resume=args.resume)


if __name__ == '__main__':
    main()

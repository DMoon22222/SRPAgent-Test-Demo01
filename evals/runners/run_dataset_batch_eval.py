"""Fixed 40-case dataset evaluation of B, reusing the paired diagnosis tools.

20 new HumanEval+ normal generations and 20 original QuixBugs defects.
No imposed model defects, model retries, B algorithm changes or hidden feedback.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import json
import math
from pathlib import Path
import random
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "python_service"), str(ROOT.parent / "framework-c")]
from evals.runners import run_live_diagnosis_eval as paired
from scripts import dataset_pilot as data
from scripts import run_ab_live_no_rag as live

PRIVATE = ROOT / "python_service/.interop/b-dataset-batch40-20261205"
PUBLIC = ROOT.parent / "reliable_codegen_framework/experiments/b-dataset-batch40-20261205"
SEED = 20261205


def safe_input(value):
    if isinstance(value, str):
        return len(value) <= 32
    if isinstance(value, list):
        return len(value) <= 32 and all(safe_input(x) for x in value)
    if isinstance(value, int):
        return abs(value) <= 1000
    if isinstance(value, float):
        return math.isfinite(value) and abs(value) <= 1000
    return value is None


def quix_tests(name, pairs):
    """Preserve the upstream exact assertion, including its two conversions."""
    lines = ["import unittest", f"from src.main import {name}", "", "class TestFixed(unittest.TestCase):"]
    for i, (args, expected) in enumerate(pairs):
        if name == "hanoi":
            expected = [tuple(item) for item in expected]
        call = f"{name}(*{args!r})"
        if name in {"flatten", "kheapsort"}:
            call = f"list({call})"
        lines += [f"    def test_{i:03d}(self):", f"        self.assertEqual({call}, {expected!r})"]
    return "\n".join(lines) + "\n"


def selected_cases():
    rows = [json.loads(line) for line in gzip.decompress((data.PRIVATE / "HumanEvalPlus-v0.1.10.jsonl.gz").read_bytes()).decode().splitlines()]
    excluded_human = {"HumanEval/" + str(n) for n in data.HUMAN_IDS}
    eligible = {}
    for row in rows:
        tree = ast.parse(row["prompt"] + row["canonical_solution"])
        imports = {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imports |= {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        if row["task_id"] not in excluded_human and not imports - sys.stdlib_module_names and row["base_input"] and row["plus_input"]:
            eligible[row["task_id"]] = row
    human_ids = random.Random(SEED).sample(sorted(eligible), 20)
    cases = []
    for key in human_ids:
        row = eligible[key]; seen = {data.digest(x) for x in row["base_input"]}; extra = []
        for args in row["plus_input"]:
            if safe_input(args) and data.digest(args) not in seen and len(extra) < 16:
                extra.append(args); seen.add(data.digest(args))
        cases.append({"id": key, "group": "natural", "entry": row["entry_point"], "instruction": row["prompt"],
                      "reference": row["prompt"] + row["canonical_solution"], "base_inputs": row["base_input"],
                      "extra_inputs": extra, "source_sha256": data.digest(row), "source_version": "HumanEvalPlus-v0.1.10",
                      "selection_note": "All base + first 16 unique bounded extra inputs; first 8 extras public, remaining held out and unused for diagnosis."})
    paths = {x["path"] for x in json.loads((PRIVATE / "quix-tree.json").read_text())["tree"] if x["type"] == "blob"}
    names = []
    excluded_quix = set(data.QUIX_IDS) | {"__init__", "sqrt"}
    for path in sorted(paths):
        if not path.startswith("python_programs/") or path.count('/') != 1 or not path.endswith('.py'):
            continue
        name = Path(path).stem
        if name not in excluded_quix and f"json_testcases/{name}.json" in paths:
            names.append(name)
    quix_ids = random.Random(SEED).sample(sorted(names), 20)
    for name in quix_ids:
        source_root = PRIVATE / "quixbugs"
        reference = (source_root / f"correct_python_programs/{name}.py").read_text(encoding="utf-8")
        buggy = (source_root / f"python_programs/{name}.py").read_text(encoding="utf-8")
        test_text = (source_root / f"python_testcases/test_{name}.py").read_text(encoding="utf-8")
        pairs = [json.loads(s) for s in (source_root / f"json_testcases/{name}.json").read_text().splitlines() if s.strip()]
        skipped = []
        for node in ast.walk(ast.parse(test_text)):
            if (isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == "input_data"
                    and len(node.comparators) == 1 and isinstance(node.comparators[0], ast.List)):
                skipped.append(ast.literal_eval(node.comparators[0]))
        usable = [p for p in pairs if p[0] not in skipped]
        tree = ast.parse(reference)
        description = ast.get_docstring(tree) or next((n.value.value for n in tree.body if isinstance(n, ast.Expr)
                      and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)), "")
        cases.append({"id": "QuixBugs/" + name, "group": "upstream_bug", "entry": name,
                      "instruction": description, "reference": reference, "source": buggy,
                      "public_tests": quix_tests(name, usable), "base_tests": quix_tests(name, usable),
                      "final_tests": "UNUSED_NO_FINAL_TEST_IN_THIS_B_ONLY_EVALUATION", "public_count": len(usable),
                      "upstream_count": len(pairs), "upstream_slow_cases_skipped": len(pairs) - len(usable),
                      "source_sha256": data.digest({"reference": reference, "source": buggy, "test_wrapper": test_text, "pairs": pairs}),
                      "source_version": "QuixBugs-4257f44b0ff1181dedaedee6a447e133219fcebf"})
    return cases, {"human_pool": len(eligible), "quix_pool": len(names), "excluded_previous_human": sorted(excluded_human),
                   "excluded_previous_quix": list(data.QUIX_IDS), "other_exclusion": "sqrt needs a separate approximate-comparison adapter; graph/helper programs have no standalone JSON cases"}


def prepare(config):
    if (PRIVATE / "raw.json").exists():
        raise ValueError("Dataset already evaluated; keep frozen artifacts")
    cases, selection = selected_cases()
    journal_path = PRIVATE / "reference_checks.json"
    journal = json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.exists() else {}
    def verify(case, source, tests, stage):
        key = data.digest({"id": case["id"], "source": source, "tests": tests, "stage": stage})
        if key not in journal:
            journal[key] = {"case_id": case["id"], "stage": stage, "fact": paired.oracle(source, tests, config["image"])}
            data.write(journal_path, journal)
        return journal[key]["fact"]
    for case in cases:
        if case["group"] == "natural":
            inputs = case["base_inputs"] + case["extra_inputs"]
            extractor = (f"import unittest,json\nfrom src.main import {case['entry']}\nclass TestOracle(unittest.TestCase):\n"
                         f"    def test_extract(self):\n        print('REFERENCE_OUTPUTS:'+json.dumps([{case['entry']}(*a) for a in {inputs!r}],allow_nan=False))\n")
            extracted = verify(case, case["reference"], extractor, "reference_outputs")
            lines = [s.split(':', 1)[1] for s in extracted.get("stdout", "").splitlines() if s.startswith('REFERENCE_OUTPUTS:')]
            if extracted["label"] != "none" or len(lines) != 1:
                case["preparation_status"] = "blocked_reference_outputs"; continue
            outputs = json.loads(lines[0]); n = len(case["base_inputs"])
            if len(outputs) != len(inputs):
                raise ValueError("Reference output length mismatch")
            pairs = list(zip(inputs, outputs)); public_end = n + min(8, len(case["extra_inputs"]))
            case.update(public_tests=data.test_source(case["entry"], pairs[:public_end]),
                        base_tests=data.test_source(case["entry"], pairs[:n]), public_count=public_end,
                        heldout_count=len(inputs) - public_end,
                        final_tests=data.test_source(case["entry"], pairs[public_end:]) if pairs[public_end:] else "NO_HELDOUT_CASES")
        checked = verify(case, case["reference"], case["public_tests"], "reference_assertions")
        case["preparation_status"] = "ready" if checked["label"] == "none" else "blocked_reference_assertions"
        print(json.dumps({"prepared": case["id"], "status": case["preparation_status"], "tests": case.get("public_count")}), flush=True)
    data.write(PRIVATE / "bundle.json", {"cases": cases, "selection": selection})
    manifest = {"record_version": "1.0", "dataset_id": "B-new-dataset-40-v1", "seed": SEED, "selection": selection,
                "scope": "development B-only evaluation; no overlap with previous task IDs; no imposed model faults",
                "bundle_sha256": data.digest((PRIVATE / "bundle.json").read_bytes()),
                "source_urls": ["https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10",
                                "https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf"],
                "licenses": {"HumanEvalPlus": "Apache-2.0; original HumanEval MIT", "QuixBugs": "MIT"},
                "heldout_policy": "Never sent to generator or B diagnosis; no final-hidden evaluation or feedback in this experiment.",
                "cases": [{k: c.get(k) for k in ["id", "group", "entry", "source_version", "source_sha256", "preparation_status",
                            "public_count", "heldout_count", "upstream_count", "upstream_slow_cases_skipped"]}
                          | {"public_tests_sha256": data.digest(c["public_tests"].encode()) if "public_tests" in c else None} for c in cases]}
    data.write(PUBLIC / "dataset_manifest.json", manifest)


def evaluate(config, checked):
    path = PRIVATE / "raw.json"
    if path.exists():
        raise ValueError("Existing run must not be overwritten or silently repeated")
    manifest = json.loads((PUBLIC / "dataset_manifest.json").read_text(encoding="utf-8"))
    raw = (PRIVATE / "bundle.json").read_bytes()
    if data.digest(raw) != manifest["bundle_sha256"]:
        raise ValueError("Frozen bundle changed")
    cases = json.loads(raw)["cases"]
    secret = __import__('os').environ["DEEPSEEK_API_KEY"]
    record = {"record_version": "1.0", "status": "running", "local_inputs": checked,
              "runner_sha256": data.digest(Path(__file__).read_bytes()),
              "paired_helper_sha256": data.digest(Path(paired.__file__).read_bytes()),
              "generation_calls": [], "diagnosis_calls": [], "rows": []}
    def save():
        text = json.dumps(record, ensure_ascii=False, indent=2)
        if secret in text:
            raise RuntimeError("Credential in run record")
        path.write_text(text + '\n', encoding='utf-8', newline='\n')
    save()
    natural = [c for c in cases if c["group"] == "natural" and c["preparation_status"] == "ready"]
    generated = {}
    for start in range(0, len(natural), 5):
        slots = [{"id": c["id"], "group": "natural", "fault": None,
                  "case": {**c, "public_tests": c["base_tests"]}} for c in natural[start:start + 5]]
        generated.update(paired.generate(slots, record, save))
    from srp_b import create_module
    from srp_b.samples import diagnostic
    from srp_b.module import EXECUTE, STATIC, DIAGNOSE
    from anthropic import Anthropic
    rules = create_module(state_dir=str(PRIVATE / 'rules-state'), image=config['image'])
    model = create_module(state_dir=str(PRIVATE / 'model-state'), image=config['image'], diagnosis_backend='anthropic',
                          anthropic_model='deepseek-flash', anthropic_base_url='https://api.deepseek.com/anthropic',
                          anthropic_api_key_env='DEEPSEEK_API_KEY', anthropic_max_tokens=1024, anthropic_timeout_seconds=30)
    native = Anthropic
    with patch('anthropic.Anthropic', lambda **opts: paired.DeepSeekClient(native(**opts), record['diagnosis_calls'], save, max_calls=40)):
        for case in cases:
            row = {'sample_id': case['id'], 'group': case['group'], 'truth': {'label': None}}
            record['rows'].append(row); save()
            if case['preparation_status'] != 'ready':
                row['status'] = case['preparation_status']; save(); continue
            source = generated.get(case['id']) if case['group'] == 'natural' else case['source']
            if source is None:
                row['status'] = 'generation_missing'; save(); continue
            row['source'] = source
            truth = paired.oracle(source, case['public_tests'], config['image']); row['truth'] = truth; save()
            if truth['label'] is None:
                row['status'] = 'truth_unavailable'; save(); continue
            static = truth['label'] == 'syntax_error'
            original = paired.b_request({'case': case}, source, static)
            if case['group'] == 'upstream_bug':
                original['payload']['code_artifact']['generation_provenance'].update(
                    model_id=None, prompt_version='upstream-quixbugs-no-model',
                    input_tokens=None, output_tokens=None)
            response = rules.call(STATIC if static else EXECUTE, original)
            row.update(b_original_request=original, b_fact_response=response); save()
            if response['payload']['status'] != 'completed':
                row['status'] = 'b_fact_failed'; save(); continue
            fact = response['payload']['data']
            request = diagnostic(fact, original, static=static)
            if static:
                # Current selected references/bugs are valid Python. Keep any unexpected
                # generated syntax failure visible rather than dispatching an add fixture.
                from reliable_codegen.utils import file_entry, files_hash, canonical, digest, uid
                tests = request['payload']['test_artifact']
                tests.update(task_id=original['task_id'], artifact_id=uid('public-tests'),
                             files=[file_entry('tests/test_main.py', case['public_tests'])])
                tests['test_hash'] = files_hash(tests['files'])
                context = request['payload']['execution_context']
                context['build_manifest'].update(dependencies=[], test_command=['python','-m','unittest','discover','-s','tests','-p','test_*.py','-v'])
                context['execution_config_hash'] = digest(canonical({'manifest':context['build_manifest'],'policy':context['execution_policy']}))
            request.update(trace_id=original['trace_id'], attempt_id=original['attempt_id'])
            request['payload']['task_spec']['instruction'] = case['instruction']
            request = paired.authorize_diagnosis(request)
            for backend, module in [('rules', rules), ('model', model)]:
                output = module.call(DIAGNOSE, deepcopy(request))
                row[backend] = {'request': request, 'response': output}
                if output['payload']['status'] == 'completed':
                    report = output['payload']['data']['diagnosis_report']
                    row[backend].update(prediction=report['failure_class'], next_action=report['next_action'],
                                        root_cause=report['root_cause'], evidence_valid=paired.evidence_valid(report, fact, static))
                save()
            row['status'] = 'finished'; save()
            print(json.dumps({'case':case['id'],'truth':truth['label'],'rules':row['rules'].get('prediction','FAILED'),
                              'model':row['model'].get('prediction','FAILED')}), flush=True)
    record.update(status='finished', metrics={b:paired.metrics(record['rows'],b) for b in ['rules','model']})
    save(); print(json.dumps(record['metrics'], indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['select','prepare','run'])
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding='utf-8')); checked = live.preflight(config)
    if args.action == 'select':
        cases, selection = selected_cases()
        print(json.dumps({'selection':selection,'ids':[c['id'] for c in cases]},ensure_ascii=False,indent=2)); return
    if not args.execute:
        parser.error('--execute required for Docker and/or actual DeepSeek calls')
    if args.action == 'prepare':
        prepare(config)
    else:
        evaluate(config, checked)


if __name__ == '__main__':
    main()

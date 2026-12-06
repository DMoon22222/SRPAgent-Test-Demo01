"""Prepare a bounded development subset; execute dataset code only through B.

Raw data, references, fixed final tests and journals remain under .interop.
The public manifest contains provenance and hashes, never reference solutions.
"""

from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_ab_live_no_rag as live

ROOT = live.ROOT
PRIVATE = ROOT / "python_service/.interop/dataset-pilot-20261205"
MANIFEST = ROOT.parent / "reliable_codegen_framework/experiments/b-dataset-pilot-20261205/dataset_manifest.json"
HUMAN_IDS = (6, 14, 26, 35, 43, 63)
QUIX_IDS = ("find_first_in_sorted", "is_valid_parenthesization", "lis", "max_sublist_sum")
SMOKE_IDS = ("HumanEval/26", "QuixBugs/find_first_in_sorted", "SRP/decimal_round")


def digest(value):
    data = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def bounded(value):
    if isinstance(value, str):
        return len(value) <= 32
    if isinstance(value, list):
        return len(value) <= 32 and all(bounded(x) for x in value)
    return value is None or type(value) in {bool, int, float}


def candidates(root):
    rows = [json.loads(line) for line in gzip.decompress((root / "HumanEvalPlus-v0.1.10.jsonl.gz").read_bytes()).decode().splitlines()]
    by_id = {row["task_id"]: row for row in rows}
    cases = []
    for number in HUMAN_IDS:
        row = by_id[f"HumanEval/{number}"]
        seen = {digest(args) for args in row["base_input"]}
        hidden, excluded = [], 0
        for args in row["plus_input"]:
            allowed = bounded(args) and (number != 63 or 0 <= args[0] <= 100)
            if not allowed:
                excluded += 1
            elif digest(args) not in seen and len(hidden) < 16:
                hidden.append(args)
                seen.add(digest(args))
        if not hidden:
            raise ValueError("No independent extra inputs after bounded selection")
        cases.append({"id": row["task_id"], "kind": "generation", "entry": row["entry_point"],
                      "instruction": row["prompt"], "reference": row["prompt"] + row["canonical_solution"],
                      "public_inputs": row["base_input"], "hidden_inputs": hidden,
                      "provenance": {"source": "HumanEvalPlus", "version": "v0.1.10", "license": "Apache-2.0; original HumanEval MIT",
                                     "source_url": "https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10",
                                     "source_record_sha256": digest(row), "base_available": len(row["base_input"]),
                                     "plus_available": len(row["plus_input"]), "plus_bounds_excluded": excluded,
                                     "adaptation": "all base inputs + first 16 unique bounded extra inputs; upstream canonical oracle; not full EvalPlus score"}})
    quix = root / "quixbugs"
    revision = json.loads((quix / "source.json").read_text())["revision"]
    for name in QUIX_IDS:
        pairs = [json.loads(line) for line in (quix / f"json_testcases/{name}.json").read_text().splitlines() if line.strip()]
        source = (quix / f"correct_python_programs/{name}.py").read_text(encoding="utf-8")
        buggy = (quix / f"python_programs/{name}.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        description = ast.get_docstring(tree) or next((node.value.value for node in tree.body
                      if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)), "")
        cases.append({"id": "QuixBugs/" + name, "kind": "existing_bug", "entry": name,
                      "instruction": f"Implement {name} in src/main.py according to this upstream contract:\n{description}",
                      "reference": source, "buggy": buggy, "public_pairs": pairs[::2], "hidden_pairs": pairs[1::2],
                      "provenance": {"source": "QuixBugs", "version": revision, "license": "MIT",
                                     "source_url": "https://github.com/jkoppel/QuixBugs/tree/" + revision,
                                     "source_record_sha256": digest({"reference": source, "buggy": buggy, "pairs": pairs}),
                                     "adaptation": "upstream JSON assertions unchanged; even indices public, odd indices final_hidden; existing bug, not A-generated failure"}})
    cases += [
        {"id": "SRP/bisect_count", "kind": "api_generation", "entry": "count_equal",
         "instruction": "Implement count_equal(values, target). values is a sorted list of integers. Return the number of elements equal to target, including duplicates. Empty input returns 0. Use only the Python standard library; deliver only src/main.py.",
         "reference": "from bisect import bisect_left, bisect_right\ndef count_equal(values, target):\n    return bisect_right(values, target) - bisect_left(values, target)\n",
         "public_pairs": [[[[1, 2, 2, 3], 2], 2], [[[1, 3], 2], 0]],
         "hidden_pairs": [[[[], 1], 0], [[[2, 2, 2], 2], 3], [[[-3, -3, 0, 1], -3], 2], [[[1, 2], 3], 0]],
         "provenance": {"source": "self-authored API task", "version": "pilot-1", "license": "project-internal",
                        "documentation": "Python 3.11.5 bisect", "adaptation": "new task, not an upstream benchmark row"}},
        {"id": "SRP/decimal_round", "kind": "api_generation", "entry": "round_amount",
         "instruction": "Implement round_amount(text). text is a finite valid decimal number string. Return a string rounded to exactly two decimal places using decimal ROUND_HALF_UP (ties away from zero). Preserve two fractional digits. Construct Decimal directly from text, never through float. Examples: '2.675' -> '2.68', '1' -> '1.00'. Use only the Python standard library; deliver only src/main.py.",
         "reference": "from decimal import Decimal, ROUND_HALF_UP\ndef round_amount(text):\n    return format(Decimal(text).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP), 'f')\n",
         "public_pairs": [[["2.675"], "2.68"], [["1"], "1.00"]],
         "hidden_pairs": [[["1.005"], "1.01"], [["-1.235"], "-1.24"], [["0.004"], "0.00"], [["999.995"], "1000.00"]],
         "provenance": {"source": "self-authored API task", "version": "pilot-1", "license": "project-internal",
                        "documentation": "Python 3.11.5 decimal", "adaptation": "new task with manually fixed assertions"}},
    ]
    for case in cases:
        tree = ast.parse(case["reference"])
        imports = {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imports |= {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        if imports - sys.stdlib_module_names:
            raise ValueError("Candidate requires a third-party or auxiliary module")
    return cases


def test_source(entry, pairs):
    lines = ["import unittest", f"from src.main import {entry}", "", "class TestFixed(unittest.TestCase):"]
    for number, (args, expected) in enumerate(pairs):
        lines += [f"    def test_{number:03d}(self):", f"        self.assertEqual({entry}(*{args!r}), {expected!r})"]
    if not pairs:
        raise ValueError("Fixed test set must be nonempty")
    return "\n".join(lines) + "\n"


def build_inputs(case):
    from reliable_codegen.orchestrator import demo_inputs
    from reliable_codegen.utils import file_entry, files_hash

    inputs = demo_inputs()
    inputs["task_spec"].update(instruction=case["instruction"], constraints=["Only src/main.py; standard library; preserve the external fixed tests."])
    for key, text in (("public_tests", case["public_tests"]), ("final_tests", case["final_tests"])):
        inputs[key]["files"] = [file_entry("tests/test_main.py", text)]
        inputs[key]["test_hash"] = files_hash(inputs[key]["files"])
    return inputs


def create_seed_module(case, directory):
    """Deliver a clearly labeled upstream defective parent via A's envelope."""
    from reliable_a import create_module
    from reliable_a.sdk import RunnerResult

    def fixture(operation, request):
        if not operation.endswith("/generate"):
            raise ValueError("The dataset seed must never replace real A repair")
        root = Path(directory) / request["call_id"]
        files = [{"path": "src/main.py", "content": case["buggy"]}, *request["payload"]["provided_tests"]["files"]]
        for item in files:
            path = root / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item["content"].encode())
        return RunnerResult(status="CODEGEN_COMPLETE", sandbox=root, model_calls=0, input_tokens=0, output_tokens=0,
                            truncated=False, finish_reason="recorded-parent-replay" if "generation_origin" in case else "upstream-dataset-seed",
                            prompt_version="dataset-no-model",
                            summary=case.get("generation_origin", "Existing QuixBugs defective program; not real A generation"))

    return create_module(runner=fixture)


def prepare(root, checked):
    if (root / "live_index.json").exists():
        raise ValueError("This development subset has model results; keep its frozen bundle and manifest")
    from srp_b import create_module
    from srp_b.module import EXECUTE
    from srp_b.samples import request
    from srp_b.sandbox import UNITTEST_COMMAND
    from reliable_codegen.utils import uid

    journal_path = root / "oracle.json"
    journal = json.loads(journal_path.read_text(encoding="utf-8")) if journal_path.exists() else {"executions": []}
    module = create_module(state_dir=str(root / "oracle-state"), image=checked["image"], diagnosis_backend="rules")

    def execute(case, source, tests, stage):
        key = digest({"id": case["id"], "source": source, "tests": tests})
        existing = next((x for x in journal["executions"] if x["key"] == key), None)
        if existing:
            return existing["response"]["payload"]["data"]
        value = request(EXECUTE, source=source, tests=tests, task_id=uid("dataset-task"), run_id=uid("dataset-run"))
        value.update(attempt_id=uid("attempt"), trace_id=uid("trace"))
        payload = value["payload"]
        payload["code_artifact"].update(artifact_id=uid("reference-code"), attempt_id=value["attempt_id"])
        payload["code_artifact"]["generation_provenance"].update(prompt_version="dataset-reference-or-buggy-no-model", content_status="complete")
        payload["test_artifact"]["artifact_id"] = uid("fixed-tests")
        payload["build_manifest"].update(dependencies=[], test_command=list(UNITTEST_COMMAND))
        response = module.call(EXECUTE, value)
        journal["executions"].append({"key": key, "case_id": case["id"], "stage": stage, "request": value, "response": response})
        write(journal_path, journal)
        if response["payload"]["status"] != "completed":
            raise RuntimeError("B did not complete oracle execution; inspect private oracle.json")
        return response["payload"]["data"]

    cases = candidates(root)
    summaries = []
    for case in cases:
        if "public_inputs" in case:
            args = case["public_inputs"] + case["hidden_inputs"]
            extractor = (f"import unittest,json\nfrom src.main import {case['entry']}\nclass TestOracle(unittest.TestCase):\n"
                         f"    def test_extract(self):\n        print('SRP_ORACLE:' + json.dumps([{case['entry']}(*a) for a in {args!r}], ensure_ascii=True, allow_nan=False))\n")
            fact = execute(case, case["reference"], extractor, "materialize_reference_outputs")
            if fact["test_outcome"] != "passed":
                raise RuntimeError("Reference output materialization failed")
            rows = [line[len("SRP_ORACLE:"):] for line in fact["stdout"].get("text", "").splitlines() if line.startswith("SRP_ORACLE:")]
            if len(rows) != 1:
                raise RuntimeError("Missing or truncated reference output; do not weaken the tests")
            outputs = json.loads(rows[0])
            if len(outputs) != len(args):
                raise RuntimeError("Reference output count mismatch")
            boundary = len(case["public_inputs"])
            case["public_pairs"] = list(zip(args[:boundary], outputs[:boundary]))
            case["hidden_pairs"] = list(zip(args[boundary:], outputs[boundary:]))
        case["public_tests"] = test_source(case["entry"], case["public_pairs"])
        case["final_tests"] = test_source(case["entry"], case["hidden_pairs"])
        if ({digest(args) for args, _ in case["public_pairs"]} & {digest(args) for args, _ in case["hidden_pairs"]}):
            raise ValueError("Identical inputs occur across public and final partitions")
        validation = execute(case, case["reference"], test_source(case["entry"], case["public_pairs"] + case["hidden_pairs"]), "frozen_assertion_replay")
        if validation["test_outcome"] != "passed":
            raise RuntimeError("Reference failed frozen assertions; task remains blocked")
        summary = {"id": case["id"], "kind": case["kind"], "entry": case["entry"], "provenance": case["provenance"],
                   "public_count": len(case["public_pairs"]), "final_count": len(case["hidden_pairs"]),
                   "public_sha256": digest(case["public_tests"].encode()), "final_sha256": digest(case["final_tests"].encode()),
                   "reference_sha256": digest(case["reference"].encode()), "reference_test_outcome": validation["test_outcome"]}
        if "buggy" in case:
            buggy = execute(case, case["buggy"], case["public_tests"], "upstream_buggy_public_baseline")
            summary.update(buggy_sha256=digest(case["buggy"].encode()), buggy_test_outcome=buggy["test_outcome"], buggy_execution_status=buggy["execution_status"])
            if buggy["test_outcome"] == "passed":
                raise RuntimeError("Fixed public selection did not reproduce the upstream defect; retain this blocked task")
        summaries.append(summary)
        print(json.dumps({"prepared": case["id"], "public": summary["public_count"], "final": summary["final_count"]}), flush=True)
    bundle = {"record_version": "1.0", "dataset_id": "srp-development-pilot-1", "cases": cases}
    write(root / "bundle.json", bundle)
    knowledge = []
    for name in ("bisect", "decimal"):
        path = root / f"python-docs/{name}.rst"
        text = path.read_text(encoding="utf-8")
        start = 1
        for block in text.split("\n\n"):
            if block.strip():
                knowledge.append({"source_id": name, "version": "CPython-v3.11.5", "line_start": start,
                                  "text": block, "sha256": digest(block.encode())})
            start += block.count("\n") + 2
    write(root / "knowledge.json", {"version": "paragraphs-v1", "documents": knowledge,
                                   "excludes": ["dataset prompts", "reference implementations", "fixed tests", "model outputs", "final acceptance feedback"]})
    manifest = {"record_version": "1.0", "dataset_id": bundle["dataset_id"], "split": "development_only",
                "prepared_at": datetime.now(timezone.utc).isoformat(), "private_bundle_sha256": digest((root / "bundle.json").read_bytes()),
                "selection": "fixed IDs, independent of model results; 6 HumanEval+, 4 QuixBugs, 2 self-authored API tasks",
                "test_policy": "public/final_hidden frozen before model calls; development isolation, not unseen benchmark",
                "human_selection": "all base + first 16 unique plus inputs with strings/lists <=32; fibfib n<=100; skipped counts retained",
                "raw_artifacts": {str(p.relative_to(root)): digest(p.read_bytes()) for p in
                                  [root / 'HumanEvalPlus-v0.1.10.jsonl.gz', root / 'HumanEvalPlus-LICENSE', root / 'quixbugs/LICENSE', root / 'python-docs/LICENSE']},
                "knowledge": {"version": "CPython-v3.11.5", "paragraphs": len(knowledge), "connected_to_C": False,
                              "sources": [{"url": f"https://github.com/python/cpython/blob/v3.11.5/Doc/library/{name}.rst",
                                           "sha256": digest((root / f'python-docs/{name}.rst').read_bytes()), "license": "PSF-2.0; code examples also 0BSD"} for name in ("bisect", "decimal")]},
                "cases": summaries, "smoke_ids": list(SMOKE_IDS), "not_claimed": ["full upstream benchmark score", "unseen model evaluation", "real C retrieval", "RAG benefit", "M1 acceptance"]}
    write(MANIFEST, manifest)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "live"))
    parser.add_argument("--docker", action="store_true", help="Authorize reference/buggy executions in B Docker")
    parser.add_argument("--task", choices=SMOKE_IDS)
    args = parser.parse_args(argv)
    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    checked = live.preflight(config)
    sys.path[:0] = [checked["sources"]["C"]["path"], str(Path(checked["sources"]["A"]["path"]) / "modules/a"), str(ROOT / "python_service")]
    if args.action == "prepare":
        if not args.docker:
            parser.error("--docker is required; target code is never executed on host")
        result = prepare(PRIVATE, {"image": config["image"]})
        print(json.dumps({"tasks": len(result["cases"]), "manifest": str(MANIFEST)}))
        return 0
    if args.task is None:
        parser.error("Select one predeclared --task; live mode calls real DeepSeek")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = (PRIVATE / "bundle.json").read_bytes()
    if digest(raw) != manifest["private_bundle_sha256"]:
        raise ValueError("Frozen task bundle changed; refusing model run")
    case = next(x for x in json.loads(raw)["cases"] if x["id"] == args.task)
    index_path = PRIVATE / "live_index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    if any(x["task_id"] == args.task for x in index):
        raise ValueError("Task already attempted; do not silently repeat model/final evaluation")
    index.append({"task_id": args.task, "status": "submitted"})
    write(index_path, index)
    config["output_root"] = "python_service/.interop/dataset-pilot-20261205/live"
    checked = live.preflight(config)
    record, path = live.run(config, checked, scenario="seeded-repair" if "buggy" in case else "natural", task_case=case)
    index[-1].update(status=record["status"], state=record["run_summary"]["state"], record=str(path),
                     budget=record["run_summary"]["budget"]["used"])
    write(index_path, index)
    print(json.dumps(index[-1], ensure_ascii=False, indent=2))
    return 0 if record["checks"]["accepted_terminal"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

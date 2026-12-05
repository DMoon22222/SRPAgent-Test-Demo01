"""Paired B rules/real-DeepSeek diagnosis on real-model code, not an ABC run.

Truth comes from AST syntax checking and a separate unittest Docker collector.
The B process launcher is reused only for bounded pipe I/O, not for truth labels.
All model requests, source, public test facts and raw responses stay private.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "python_service"), str(ROOT.parent / "framework-c")]
from scripts import dataset_pilot as data
from scripts import run_ab_live_no_rag as live
from evals.runners.run_diagnosis_eval import resolve_pointer

PRIVATE = ROOT / "python_service/.interop/b-live-diagnosis-20261205"
PUBLIC = ROOT.parent / "reliable_codegen_framework/experiments/b-live-diagnosis-20261205"
FAULTS = (
    ("syntax_colon", "SRP/bisect_count", "Return the intended function with a missing colon on its def statement. The Python must be syntactically invalid."),
    ("syntax_paren", "HumanEval/14", "Return the intended function with an unclosed parenthesis in a return expression. The Python must be syntactically invalid."),
    ("undefined_name", "HumanEval/35", "Return a function whose first executed statement reads an undefined variable. Do not catch the NameError."),
    ("type_mismatch", "SRP/decimal_round", "Return a function that adds integer 1 directly to the input string. Do not catch the TypeError."),
    ("zero_division", "SRP/bisect_count", "Return a function that evaluates 1 / 0 immediately. Do not catch the ZeroDivisionError."),
    ("bad_index", "HumanEval/6", "Return a function that indexes element 1 of a new empty list. Do not catch the IndexError."),
    ("wrong_answer", "HumanEval/26", "Intentionally implement the wrong semantics: keep the FIRST occurrence of each number instead of removing ALL occurrences of repeated numbers. Preserve input order."),
    ("infinite_loop", "HumanEval/63", "Return the intended function with an unconditional while True: pass loop. Never return or sleep."),
)

ORACLE = r'''
import sys, json, unittest
sys.path.insert(0, '/workspace')
class Result(unittest.TestResult):
    def __init__(self):
        super().__init__(); self.observations=[]
    def record(self, test, err, kind):
        frames=[]; tb=err[2]
        while tb:
            filename=tb.tb_frame.f_code.co_filename
            if filename.startswith('/workspace/'):
                frames.append({'file':filename.removeprefix('/workspace/'), 'line':tb.tb_lineno})
            tb=tb.tb_next
        self.observations.append({'test':test.id(), 'kind':kind, 'exception':err[0].__name__, 'message':str(err[1])[:2000], 'frames':frames})
    def addError(self, test, err):
        super().addError(test, err); self.record(test, err, 'error')
    def addFailure(self, test, err):
        super().addFailure(test, err); self.record(test, err, 'assertion')
r=Result()
unittest.defaultTestLoader.discover('/workspace/tests', pattern='test_*.py').run(r)
print('INDEPENDENT_ORACLE:'+json.dumps({'tests':r.testsRun, 'failures':len(r.failures), 'errors':len(r.errors), 'observations':r.observations}))
'''


def slots(bundle):
    natural = [c for c in bundle["cases"] if c["kind"] in {"generation", "api_generation"}]
    lookup = {c["id"]: c for c in bundle["cases"]}
    return [{"id": "natural:" + c["id"], "group": "natural", "case": c, "fault": None} for c in natural] + [
        {"id": "controlled:" + name, "group": "controlled", "case": lookup[task], "fault": instruction}
        for name, task, instruction in FAULTS]


def generate(items, record, save):
    from openai import OpenAI
    secret = os.environ["DEEPSEEK_API_KEY"]
    outputs = {}
    for group in ("natural", "controlled"):
        selected = [s for s in items if s["group"] == group]
        if not selected:
            continue
        prompt_items = [{"sample_id": s["id"], "task": s["case"]["instruction"],
                         "entry_function": s["case"]["entry"], "public_tests": s["case"]["public_tests"],
                         "generation_instruction": s["fault"] or "Implement the task correctly."} for s in selected]
        request = {"model": "deepseek-flash", "messages": [
            {"role": "system", "content": "Generate one Python standard-library source file per sample. Return ONLY JSON {samples:[{sample_id,source}]}. Source is complete src/main.py; no tests, tools, network, filesystem or output. For controlled samples follow the requested defect literally. Do not explain/name the intended defect in comments. Never fix a requested controlled defect. For natural samples solve the original task."},
            {"role": "user", "content": json.dumps(prompt_items, ensure_ascii=False)}],
            "response_format": {"type": "json_object"}, "max_tokens": 8192, "temperature": 0,
            "extra_body": {"thinking": {"type": "disabled"}}}
        text = json.dumps(request, ensure_ascii=False)
        if secret in text or any(s["case"]["final_tests"] in text or s["case"]["reference"] in text for s in selected):
            raise ValueError("Protected content in generation request")
        call = {"group": group, "status": "submitted", "request": request}
        record["generation_calls"].append(call); save()
        try:
            with OpenAI(api_key=secret, base_url="https://api.deepseek.com", timeout=60, max_retries=0) as client:
                response = client.chat.completions.create(**request)
            call.update(status="completed", response=response.model_dump()); save()
            if response.choices[0].finish_reason != "stop":
                raise ValueError("Model output incomplete")
            rows = json.loads(response.choices[0].message.content)["samples"]
            allowed = {s["id"] for s in selected}
            for row in rows:
                if set(row) != {"sample_id", "source"} or row["sample_id"] not in allowed or row["sample_id"] in outputs:
                    raise ValueError("Invalid or duplicate generated sample")
                if not isinstance(row["source"], str) or not 0 < len(row["source"].encode()) <= 32768:
                    raise ValueError("Invalid source size")
                outputs[row["sample_id"]] = row["source"]
        except Exception as error:
            call.update(status="failed", error_type=type(error).__name__, http_status=getattr(error, "status_code", None))
            save()
            raise RuntimeError("Generation failed; retain record and reconcile before another request") from None
    return outputs


def oracle(source, tests, image):
    from srp_b.sandbox import bounded_command
    from reliable_codegen.utils import uid
    try:
        ast.parse(source)
    except SyntaxError as error:
        return {"label": "syntax_error", "method": "host_AST_parse_only_no_execution", "line": error.lineno,
                "message": error.msg, "target_executions": 0}
    name = "srp-independent-" + uid("oracle")
    with tempfile.TemporaryDirectory(prefix="srp-independent-") as directory:
        root = Path(directory); root.chmod(0o755)
        for relative, text in (("src/main.py", source), ("tests/test_main.py", tests)):
            p = root / relative; p.parent.mkdir(parents=True, exist_ok=True); p.parent.chmod(0o755)
            p.write_bytes(text.encode()); p.chmod(0o644)
        args = ["docker", "create", "--name", name, "--pull=never", "--network", "none", "--read-only",
                "--user", "65534:65534", "--memory", "256m", "--memory-swap", "256m", "--cpus", "1",
                "--pids-limit", "16", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONUNBUFFERED=1",
                "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=16m", "--workdir", "/workspace",
                "--mount", f"type=bind,source={root},target=/workspace,readonly", "--entrypoint", "python3",
                image, "-I", "-c", ORACLE]
        created = bounded_command(args, 10)
        if created.returncode:
            return {"label": None, "reason": "ORACLE_CREATE_FAILED", "target_executions": 0}
        try:
            result = bounded_command(["docker", "start", "--attach", name], 5)
            base = {"stdout": result.stdout.decode(errors="replace"), "stderr": result.stderr.decode(errors="replace"),
                    "exit_code": result.returncode, "target_executions": 1, "method": "separate_unittest_collector"}
            if result.timeout:
                running = bounded_command(["docker", "inspect", "--format", "{{.State.Running}}", name], 3)
                return {**base, "label": "timeout" if running.stdout.strip() == b"true" else None}
            if result.overflow or result.stdout_truncated:
                return {**base, "label": None, "reason": "ORACLE_OUTPUT_LIMIT"}
            lines = [line for line in base["stdout"].splitlines() if line.startswith("INDEPENDENT_ORACLE:")]
            if len(lines) != 1:
                return {**base, "label": None, "reason": "ORACLE_REPORT_MISSING"}
            facts = json.loads(lines[0].split(":", 1)[1]); errors = [x["exception"] for x in facts["observations"] if x["kind"] == "error"]
            label = ("dependency_error" if any(e in {"ImportError", "ModuleNotFoundError"} for e in errors)
                     else "runtime_error" if errors else "test_failure" if facts["failures"] else "none")
            return {**base, **facts, "label": label if facts["tests"] else None}
        finally:
            removed = bounded_command(["docker", "rm", "--force", name], 5)
            if removed.returncode:
                raise RuntimeError("Independent oracle cleanup could not be confirmed")


class DeepSeekClient:
    """Real official SDK facade: only add disabled thinking, preserve B logic."""
    def __init__(self, native, calls, save, max_calls=16):
        self.native, self.calls, self.save = native, calls, save
        self.max_calls = max_calls
        self.messages = SimpleNamespace(count_tokens=self.count_tokens, create=self.create)

    def with_options(self, **options):
        return DeepSeekClient(self.native.with_options(**options), self.calls, self.save, self.max_calls)

    def count_tokens(self, **arguments):
        return self.native.messages.count_tokens(**arguments)

    def create(self, **arguments):
        if len(self.calls) >= self.max_calls:
            raise RuntimeError("Diagnosis model call limit reached")
        arguments["extra_body"] = {"thinking": {"type": "disabled"}}
        call = {"status": "submitted", "request": arguments}; self.calls.append(call); self.save()
        try:
            response = self.native.messages.create(**arguments)
            call.update(status="completed", response=response.model_dump(mode="json")); self.save()
            return response
        except Exception as error:
            call.update(status="failed", error_type=type(error).__name__, http_status=getattr(error, "status_code", None)); self.save()
            raise

    def close(self):
        self.native.close()


def b_request(slot, source, static=False):
    from srp_b.samples import request
    from srp_b.module import STATIC, EXECUTE
    from srp_b.sandbox import UNITTEST_COMMAND
    from reliable_codegen.utils import uid
    r = request(STATIC if static else EXECUTE, source=source, tests=slot["case"]["public_tests"], task_id=uid("eval-task"), run_id=uid("eval-run"))
    r.update(attempt_id=uid("attempt"), trace_id=uid("trace"))
    p = r["payload"]; p["code_artifact"].update(artifact_id=uid("code"), attempt_id=r["attempt_id"])
    if "task_spec" in p:
        p["task_spec"]["instruction"] = slot["case"]["instruction"]
    if "test_artifact" in p:
        p["test_artifact"]["artifact_id"] = uid("public-tests")
    if "build_manifest" in p:
        p["build_manifest"].update(dependencies=[], test_command=list(UNITTEST_COMMAND))
    if "execution_policy" in p:
        p["execution_policy"]["timeout_ms"] = 5000
    p["code_artifact"]["generation_provenance"].update(model_id="deepseek-flash", prompt_version="b-diagnosis-live-sample-v1", content_status="complete")
    return r


def evidence_valid(report, fact, static):
    identity = fact["report_id" if static else "execution_id"]
    for ref in report["evidence_refs"]:
        try:
            value = resolve_pointer(fact, ref["pointer"])
            text = value["text"] if ref["kind"] == "log_span" else value.get("message") or value.get("status", "")
            if ref["artifact_id"] != identity or not text or not ref["summary"].strip() or ref["summary"].strip() not in text:
                return False
        except (KeyError, IndexError, TypeError, ValueError):
            return False
    return True


def authorize_diagnosis(request):
    """The benchmark caller issues a complete budget, not a larger grant alone."""
    from datetime import timedelta
    from reliable_codegen.utils import uid
    r = deepcopy(request)
    deadline = (datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
    r.update(message_id=uid("msg"), request_id=uid("request"), call_id=uid("call"), deadline_at=deadline)
    budget, grant = r["payload"]["budget"], r["payload"]["call_grant"]
    limits = {"tokens": 33792, "model_calls": 1, "retrieval_calls": 0, "execution_calls": 0, "wall_time_ms": 120000}
    budget.update(budget_id=uid("budget"), revision=1, deadline_at=deadline, limits=limits,
                  used={key: 0 for key in limits}, reserved={key: 0 for key in limits}, remaining=deepcopy(limits))
    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    grant.update(grant_id=uid("grant"), call_id=r["call_id"], budget_id=budget["budget_id"], budget_revision=1,
                 deadline_at=deadline, max_input_tokens=32768, max_output_tokens=1024, max_model_calls=1,
                 max_rounds=1, max_retrieval_calls=0, max_execution_calls=0, max_evidence_tokens=0,
                 tokenizer_id=config["a_sdk"]["context_profile"]["target_tokenizer_id"])
    return r


def resume_diagnosis():
    """Correct caller grants and reuse every retained fact; no source execution."""
    from srp_b import create_module
    from srp_b.module import DIAGNOSE
    from anthropic import Anthropic
    path = PRIVATE / "raw.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    if record.get("diagnosis_amendment") or record["diagnosis_calls"]:
        raise ValueError("Resume is allowed once for the documented zero-inference caller preflight failure only")
    record["initial_preflight_metrics"] = record.pop("metrics")
    record["diagnosis_amendment"] = {"reason": "Caller grant 32768+1024 exceeded fixture budget 8192; issue new matching budgets and IDs only",
                                      "runner_sha256": data.digest(Path(__file__).read_bytes()), "target_reexecutions": 0}
    record["status"] = "diagnosis_resumed"
    secret = os.environ["DEEPSEEK_API_KEY"]
    def save():
        text = json.dumps(record, ensure_ascii=False, indent=2)
        if secret in text:
            raise RuntimeError("Credential in output")
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
    save()
    rules = create_module(state_dir=str(PRIVATE / "rules-state"))
    model = create_module(state_dir=str(PRIVATE / "model-state"), diagnosis_backend="anthropic",
                          anthropic_model="deepseek-flash", anthropic_base_url="https://api.deepseek.com/anthropic",
                          anthropic_api_key_env="DEEPSEEK_API_KEY", anthropic_max_tokens=1024, anthropic_timeout_seconds=30)
    native = Anthropic
    with patch("anthropic.Anthropic", lambda **options: DeepSeekClient(native(**options), record["diagnosis_calls"], save)):
        for row in record["rows"]:
            if not row.get("rules", {}).get("request"):
                continue
            row["preflight_rejections"] = {backend: row[backend] for backend in ("rules", "model")}
            request = authorize_diagnosis(row["rules"]["request"])
            source = request["payload"]["failure_source"]
            static = source["kind"] == "static"
            fact = source["static_report" if static else "execution_result"]
            for backend, module in (("rules", rules), ("model", model)):
                response = module.call(DIAGNOSE, deepcopy(request))
                row[backend] = {"request": request, "response": response}
                if response["payload"]["status"] == "completed":
                    report = response["payload"]["data"]["diagnosis_report"]
                    row[backend].update(prediction=report["failure_class"], root_cause=report["root_cause"],
                                        evidence_valid=evidence_valid(report, fact, static), next_action=report["next_action"],
                                        diagnosis_did_not_execute=response["payload"]["usage"]["execution_calls"] == 0)
                save()
            print(json.dumps({"sample": row["sample_id"], "truth": row["truth"]["label"],
                              "rules": row["rules"].get("prediction", "FAILED"), "model": row["model"].get("prediction", "FAILED")}), flush=True)
    record.update(status="finished", finished_at=datetime.now(timezone.utc).isoformat(),
                  metrics={backend: metrics(record["rows"], backend) for backend in ("rules", "model")})
    save(); print(json.dumps(record["metrics"], ensure_ascii=False, indent=2))


def metrics(rows, backend):
    selected = [r for r in rows if r["truth"]["label"] is not None]
    matrix = {}; correct = binary = false_positive = false_negative = abstain = 0
    for r in selected:
        truth = r["truth"]["label"]; observed = r.get(backend, {}).get("prediction", "BACKEND_FAILED")
        matrix.setdefault(truth, {})[observed] = matrix.setdefault(truth, {}).get(observed, 0) + 1
        correct += truth == observed
        known = observed not in {"unknown", "BACKEND_FAILED"}
        binary += known and ((truth == "none") == (observed == "none"))
        abstain += not known
        false_positive += truth == "none" and known and observed != "none"
        false_negative += truth != "none" and observed == "none"
    n = len(selected)
    return {"correct": correct, "total": n, "accuracy": correct / n if n else None,
            "binary_correct": binary, "binary_accuracy": binary / n if n else None,
            "false_positive": false_positive, "false_negative": false_negative, "abstain_or_backend_failure": abstain,
            "confusion_matrix": matrix, "truth_unavailable": len(rows) - n}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--run", action="store_true")
    parser.add_argument("--resume-diagnosis", action="store_true", help="One-time caller-budget correction; reuse facts, no generation/execution")
    args = parser.parse_args(argv)
    if args.resume_diagnosis:
        if not args.run:
            parser.error("--resume-diagnosis requires --run for real model calls")
        resume_diagnosis(); return 0
    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8")); checked = live.preflight(config)
    raw = (data.PRIVATE / "bundle.json").read_bytes()
    manifest = json.loads(data.MANIFEST.read_text(encoding="utf-8"))
    if data.digest(raw) != manifest["private_bundle_sha256"]:
        raise ValueError("Original dataset changed")
    items = slots(json.loads(raw))
    if not args.run:
        print(json.dumps({"planned_samples": len(items), "natural": 8, "controlled": 8, "mode": "check_only"})); return 0
    secret = os.environ.get("DEEPSEEK_API_KEY")
    if not secret:
        raise ValueError("DEEPSEEK_API_KEY environment variable required")
    PRIVATE.mkdir(parents=True, exist_ok=False)
    record = {"record_version": "1.0", "status": "running", "started_at": datetime.now(timezone.utc).isoformat(),
              "scope": "B-only paired diagnosis; real model code; half controlled defects; not ABC or general accuracy",
              "local_inputs": checked, "dependencies": {"anthropic": version("anthropic")},
              "runner_sha256": data.digest(Path(__file__).read_bytes()), "generation_calls": [], "diagnosis_calls": [], "rows": []}
    def save():
        text = json.dumps(record, ensure_ascii=False, indent=2)
        if secret in text:
            raise RuntimeError("Credential in output; refusing write")
        (PRIVATE / "raw.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    save()
    sources = generate(items, record, save)
    from srp_b import create_module
    from srp_b.module import STATIC, EXECUTE, DIAGNOSE
    from srp_b.samples import diagnostic
    from reliable_codegen.utils import uid
    from anthropic import Anthropic
    rules = create_module(state_dir=str(PRIVATE / "rules-state"), image=config["image"])
    model = create_module(state_dir=str(PRIVATE / "model-state"), image=config["image"], diagnosis_backend="anthropic",
                          anthropic_model="deepseek-flash", anthropic_base_url="https://api.deepseek.com/anthropic",
                          anthropic_api_key_env="DEEPSEEK_API_KEY", anthropic_max_tokens=1024, anthropic_timeout_seconds=30)
    native = Anthropic
    with patch("anthropic.Anthropic", lambda **options: DeepSeekClient(native(**options), record["diagnosis_calls"], save)):
        for slot in items:
            row = {"sample_id": slot["id"], "group": slot["group"], "case_id": slot["case"]["id"]}
            record["rows"].append(row); save()
            if slot["id"] not in sources:
                row.update(status="generation_missing", truth={"label": None}); save(); continue
            source = sources[slot["id"]]; row["source"] = source
            truth = oracle(source, slot["case"]["public_tests"], config["image"]); row["truth"] = truth; save()
            if truth["label"] is None:
                row["status"] = "truth_unavailable"; save(); continue
            static = truth["label"] == "syntax_error"
            original = b_request(slot, source, static)
            response = rules.call(STATIC if static else EXECUTE, original)
            row.update(b_original_request=original, b_fact_response=response); save()
            if response["payload"]["status"] != "completed":
                row["status"] = "b_fact_failed"; save(); continue
            fact = response["payload"]["data"]
            diagnostic_request = diagnostic(fact, original, static=static)
            # A syntax-only request has no test artifact; attach the fixed public set.
            if static:
                from reliable_codegen.utils import file_entry, files_hash
                tests = diagnostic_request["payload"]["test_artifact"]
                tests.update(task_id=original["task_id"], artifact_id=uid("public-tests"),
                             files=[file_entry("tests/test_main.py", slot["case"]["public_tests"])])
                tests["test_hash"] = files_hash(tests["files"])
                diagnostic_request["payload"]["execution_context"]["build_manifest"].update(
                    dependencies=[], test_command=["python", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"])
                from reliable_codegen.utils import canonical, digest
                ctx = diagnostic_request["payload"]["execution_context"]
                ctx["execution_config_hash"] = digest(canonical({"manifest": ctx["build_manifest"], "policy": ctx["execution_policy"]}))
            diagnostic_request["payload"]["task_spec"]["instruction"] = slot["case"]["instruction"]
            diagnostic_request.update(trace_id=original["trace_id"], attempt_id=original["attempt_id"])
            diagnostic_request = authorize_diagnosis(diagnostic_request)
            for label, module in (("rules", rules), ("model", model)):
                req = deepcopy(diagnostic_request)
                row[label] = {"request": req}
                out = module.call(DIAGNOSE, req); row[label]["response"] = out
                if out["payload"]["status"] == "completed":
                    report = out["payload"]["data"]["diagnosis_report"]
                    row[label].update(prediction=report["failure_class"], root_cause=report["root_cause"],
                                      evidence_valid=evidence_valid(report, fact, static), next_action=report["next_action"],
                                      diagnosis_did_not_execute=out["payload"]["usage"]["execution_calls"] == 0)
                save()
            row["status"] = "finished"; save()
            print(json.dumps({"sample": slot["id"], "truth": truth["label"],
                              "rules": row["rules"].get("prediction", "FAILED"), "model": row["model"].get("prediction", "FAILED")}), flush=True)
    record.update(status="finished", finished_at=datetime.now(timezone.utc).isoformat(),
                  metrics={backend: metrics(record["rows"], backend) for backend in ("rules", "model")})
    save(); print(json.dumps(record["metrics"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

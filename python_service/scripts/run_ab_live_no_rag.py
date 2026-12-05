"""Real A SDK + B Docker + C DeepSeek decide through unchanged O/LocalTransport.

Default invocation only checks inputs. The optional seeded-repair scenario uses
an explicitly marked deterministic initial candidate; generation is NOT real
in that scenario. No retrieval, provider fallback, or automatic retry is added.
"""

from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_abc_integration as common

ROOT = common.ROOT
DEFAULT_CONFIG = ROOT / "docs/integration/config.ab-live.no-rag.example.json"


@contextmanager
def scoped_environment(updates):
    """Restore only our keys; clearing Windows environ loses inherited empty values."""
    original = {key: os.environ.get(key) for key in updates}
    try:
        os.environ.update(updates)
        yield
    finally:
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def preflight(config):
    if set(config) != {"sources", "provider", "runtime", "image", "output_root", "a_sdk"}:
        raise ValueError("Unexpected configuration fields; credentials belong in the environment")
    provider = config["provider"]
    if (set(provider) != {"base_url", "model", "api_key_env", "max_calls", "timeout_seconds"}
            or provider["base_url"] != "https://api.deepseek.com"
            or provider["model"] != "deepseek-flash" or provider["api_key_env"] != "DEEPSEEK_API_KEY"
            or provider["max_calls"] != 1 or not 0 < provider["timeout_seconds"] <= 30):
        raise ValueError("Use the official DeepSeek endpoint and at most one C decision call")
    if config["runtime"]["routing_mode"] != "no_rag" or config["runtime"]["max_repairs"] != 1:
        raise ValueError("This run permits no_rag and one repair only")
    if not config["image"].startswith("sha256:") or set(config["sources"]) != {"A", "B", "C"}:
        raise ValueError("Pin the existing sandbox image and all three sources")
    sources = {}
    for name, entry in config["sources"].items():
        if not {"path", "revision"} <= set(entry) <= {"path", "revision", "patches"}:
            raise ValueError("Source requires path and immutable revision")
        path = (ROOT / entry["path"]).resolve()
        revision = common.git(path, "rev-parse", "--verify", entry["revision"] + "^{commit}")
        changed = set(common.git(path, "diff", "--name-only", revision, "--", *common.RUNTIME_PATHS[name]).splitlines())
        untracked = common.git(path, "ls-files", "--others", "--exclude-standard", "--", *common.RUNTIME_PATHS[name])
        patches = entry.get("patches", {})
        if untracked or changed != set(patches) or (patches and name != "A"):
            raise ValueError(f"{name} runtime differs from the declared base plus explicit A compatibility patch")
        for relative, expected in patches.items():
            target = (path / relative).resolve()
            if not target.is_relative_to(path) or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                raise ValueError("A compatibility patch differs from its declared digest")
        sources[name] = {"path": str(path), "revision": revision, "head": common.git(path, "rev-parse", "HEAD")}
        if patches:
            sources[name]["uncommitted_compatibility_patches"] = deepcopy(patches)
    sdk = config["a_sdk"]
    if set(sdk) != {"model_id", "context_profile", "sdk_overhead_tokens", "tokenizer"}:
        raise ValueError("Unexpected A SDK deployment fields")
    if sdk["model_id"] != provider["model"]:
        raise ValueError("A and C must use the selected DeepSeek model")
    tokenizer = sdk["tokenizer"]
    if set(tokenizer) != {"path", "sha256", "source_url"}:
        raise ValueError("Tokenizer requires local file, digest and public provenance")
    token_path = (ROOT / tokenizer["path"]).resolve()
    if hashlib.sha256(token_path.read_bytes()).hexdigest() != tokenizer["sha256"]:
        raise ValueError("Tokenizer content differs from the pinned asset")
    output = (ROOT / config["output_root"]).resolve()
    if not output.is_relative_to(ROOT / "python_service/.interop"):
        raise ValueError("Run records must stay in the private ignored directory")
    return {"sources": sources, "output_root": str(output),
            "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "dependencies": {name: version(name) for name in
                             ("claude-agent-sdk", "PyYAML", "tokenizers", "openai", "jsonschema", "pydantic")}}


def create_live_a_module(sdk_config):
    """Use A's public factory; tokenizer counts text without importing task code."""
    from tokenizers import Tokenizer
    from reliable_a import create_module

    options = deepcopy(sdk_config)
    tokenizer = Tokenizer.from_file(str((ROOT / options.pop("tokenizer")["path"]).resolve()))
    options["token_counter"] = lambda text: len(tokenizer.encode(text, add_special_tokens=False).ids)
    return create_module(use_sdk=True, sdk_config=options)


def run(config, checked, *, scenario="natural", task_case=None):
    if scenario not in {"natural", "seeded-repair"}:
        raise ValueError("Unknown scenario")
    secret = os.environ.get(config["provider"]["api_key_env"])
    if not secret:
        raise ValueError("Set DEEPSEEK_API_KEY in the environment; never put it in configuration")
    sources = {name: Path(value["path"]) for name, value in checked["sources"].items()}
    sys.path[:0] = [str(sources["C"]), str(sources["A"] / "modules/a"), str(sources["B"] / "python_service")]
    for name, directory in (("reliable_codegen", sources["C"]), ("reliable_a", sources["A"] / "modules/a"),
                            ("srp_b", sources["B"] / "python_service")):
        if not Path(importlib.import_module(name).__file__).resolve().is_relative_to(directory):
            raise RuntimeError("Configured source shadowed by another installation")
    from openai import OpenAI
    from reliable_codegen.orchestrator import Orchestrator, demo_inputs
    from reliable_codegen.transport import build_transport
    from reliable_codegen.utils import canonical, file_entry, files_hash

    root = Path(checked["output_root"]) / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + scenario)
    root.mkdir(parents=True, exist_ok=False)
    if task_case is None:
        inputs = demo_inputs()
        inputs["task_spec"]["constraints"] += ["只交付 src/main.py；使用 Python 标准库；保持固定测试不变。"]
        for key, final in (("public_tests", False), ("final_tests", True)):
            inputs[key]["files"] = [file_entry("tests/test_main.py", common.unittest_review_source(final))]
            inputs[key]["test_hash"] = files_hash(inputs[key]["files"])
    else:
        from scripts.dataset_pilot import build_inputs
        inputs = build_inputs(task_case)
    protected = [inputs["final_tests"]["artifact_id"], inputs["final_tests"]["test_hash"],
                 *[entry["content"] for entry in inputs["final_tests"]["files"]]]
    runtime = {**config["runtime"], "schema_version": "2.0", "transport": "local", "modules": {
        "A": {"factory": "scripts.run_ab_live_no_rag:create_live_a_module", "options": {"sdk_config": config["a_sdk"]}},
        "B": {"factory": "srp_b:create_module", "options": {"state_dir": str(root / "b-state"),
                "image": config["image"], "diagnosis_backend": "rules"}},
        "C": {"factory": "my_c.adapter:create_module", "options": {}},
    }}
    record = {"record_version": "1.0", "status": "prepared", "scenario": scenario,
              "started_at": datetime.now(timezone.utc).isoformat(), "config": config, "runtime": runtime,
              "local_inputs": checked, "model_calls": [], "a_calls": [], "c_calls": [],
              "scope": "Real A SDK/B Docker/C decision; retrieval and assessment prohibited; not full M1",
              "generation_origin": "real A model" if scenario == "natural" else "explicit controlled add-minus seed, not real generation",
              "task_id": inputs["task_spec"]["task_id"], "public_test_hash": inputs["public_tests"]["test_hash"],
              "final_test_hash": inputs["final_tests"]["test_hash"]}
    if task_case is not None:
        record["dataset_case"] = {"id": task_case["id"], "provenance": task_case["provenance"]}
        from scripts import dataset_pilot
        record["dataset_adapter_sha256"] = hashlib.sha256(Path(dataset_pilot.__file__).read_bytes()).hexdigest()
        if scenario == "seeded-repair":
            record["generation_origin"] = "existing upstream defective program, not A generation"

    def save():
        text = json.dumps(record, ensure_ascii=False, indent=2)
        if secret in text:
            raise RuntimeError("Credential detected; refusing record write")
        (root / "integration.json").write_text(text + "\n", encoding="utf-8")

    save()
    previous_cwd = Path.cwd()
    engine = None
    try:
        os.chdir(sources["C"])
        with ExitStack() as stack:
            stack.enter_context(scoped_environment({
                "ANTHROPIC_BASE_URL": "https://api.deepseek.com/anthropic", "ANTHROPIC_API_KEY": secret,
                "ANTHROPIC_AUTH_TOKEN": "", "CLAUDE_CODE_OAUTH_TOKEN": "", "ANTHROPIC_MODEL": config["a_sdk"]["model_id"],
                "CLAUDE_CONFIG_DIR": str(root / "claude-config"), "DASHSCOPE_API_KEY": "runtime-provider-adapter",
            }))
            adapter = common.DeepSeekAdapter(config["provider"], secret, record["model_calls"], protected, save, OpenAI)
            stack.enter_context(patch("my_c.qwen_decision.OpenAI", adapter.factory("decide")))
            transport = build_transport(runtime)
            # Observe public envelopes without rewriting them or accessing A internals.
            original_call = transport.call
            seed = None
            if scenario == "seeded-repair":
                if task_case is None:
                    seed = common.create_a_review_module(root / "seed", native_unittest=True)
                else:
                    from scripts.dataset_pilot import create_seed_module
                    seed = create_seed_module(task_case, root / "seed")
            if seed is not None:
                original_capabilities = transport.capabilities

                def capabilities(service):
                    result = deepcopy(original_capabilities(service))
                    if service == "A":
                        result["extensions"]["mock"] = {"scope": "controlled initial generation only; repair uses real SDK"}
                        result["execution_guarantees"]["mock"] = True
                    return result

                transport.capabilities = capabilities

            def call(service, operation, request):
                if service in {"A", "C"}:
                    body = canonical(request)
                    if secret in body or any(marker in body for marker in protected):
                        raise RuntimeError("Protected data in A/C request; call refused")
                if service == "C" and operation != "/api/v2/retrieval/decide":
                    raise RuntimeError("Retrieval and assessment are outside this no_rag run")
                response = (seed.call(operation, request) if seed is not None and service == "A"
                            and operation.endswith("/generate") else original_call(service, operation, request))
                if service == "A":
                    record["a_calls"].append({"operation": operation, "request": request, "response": response,
                                              "origin": ("upstream_dataset_bug" if task_case is not None else "controlled_seed")
                                              if seed is not None and operation.endswith("/generate") else "real_sdk"})
                    save()
                elif service == "C":
                    record["c_calls"].append({"operation": operation, "request": request, "response": response})
                    save()
                return response

            transport.call = call
            engine = Orchestrator(transport, root / "o-run", **{key: runtime[key] for key in
                                  ("max_repairs", "routing_mode", "deadline_seconds", "budget_limits")})
            record["status"] = "running"
            save()
            # C prints token counts; keep them in the private run, not mixed into CLI JSON.
            with (root / "console.log").open("w", encoding="utf-8") as log, redirect_stdout(log):
                result = engine.run(**inputs)
            details = common.collect_result(engine, inputs, protected)
            historical_checks = details.pop("checks")
            checks = {key: historical_checks[key] for key in
                      ("final_execution_passed", "hidden_tests_absent_from_a_c")}
            forbidden_types = {engine.registry.operation(path)["request_type"] for path in
                               ("/api/v2/retrieval/retrieve", "/api/v2/retrieval/assess")}
            checks.update(accepted_terminal=result["state"] == "accepted",
                          no_module_errors_or_unknown_usage=not result["module_errors"] and not result["unknown_usage_ids"],
                          no_retrieval_or_assessment=not (forbidden_types & set(details["requested_payload_types"])),
                          at_most_one_c_model_call=len(record["model_calls"]) <= 1)
            if scenario == "seeded-repair":
                checks.update({key: historical_checks[key] for key in
                               ("public_failure_then_pass", "diagnosis_did_not_reexecute", "fixed_tests_preserved",
                                "b_failure_reached_c", "b_failure_reached_a_repair")})
                checks["real_c_decision_called"] = len(record["model_calls"]) == 1 and record["model_calls"][0]["status"] == "completed"
                checks["c_no_retrieval_decision"] = bool(record["c_calls"]) and all(
                    x["response"]["payload"]["status"] == "completed" and
                    x["response"]["payload"]["data"]["decision"] == "no_retrieval" for x in record["c_calls"])
                checks["real_a_repair_called"] = any(x["origin"] == "real_sdk" and x["operation"].endswith("/repair") for x in record["a_calls"])
            record.update(details, checks=checks, run_summary=result, status="finished",
                          finished_at=datetime.now(timezone.utc).isoformat())
            record["natural_repair_covered"] = scenario == "natural" and historical_checks["public_failure_then_pass"]
            save()
    except Exception as error:
        record.update(status="failed", error_type=type(error).__name__)
        if engine is not None:
            record["budget_at_failure"] = engine.budget.snapshot()
        save()
        raise RuntimeError(f"Live integration failed ({type(error).__name__}); inspect {root / 'integration.json'}") from None
    finally:
        os.chdir(previous_cwd)
    return record, root / "integration.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--run", action="store_true", help="Call real DeepSeek and execute code only in B Docker")
    parser.add_argument("--scenario", choices=("natural", "seeded-repair"), default="natural")
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    checked = preflight(config)
    if not args.run:
        print(json.dumps({"mode": "check_only", **checked}, ensure_ascii=False, indent=2))
        return 0
    record, path = run(config, checked, scenario=args.scenario)
    print(json.dumps({"record": str(path), "scenario": args.scenario, "state": record["run_summary"]["state"],
                      "checks": record["checks"], "natural_repair_covered": record["natural_repair_covered"],
                      "c_model_requests": len(record["model_calls"]), "budget_used": record["run_summary"]["budget"]["used"]},
                     ensure_ascii=False, indent=2))
    return 0 if all(record["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

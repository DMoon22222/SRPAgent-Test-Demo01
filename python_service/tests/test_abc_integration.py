"""Check the integration adapter without credentials, Docker or network access."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import run_abc_integration as integration


def test_retrieval_live_preflight_rejects_zero_evidence_budget():
    from scripts import run_abc_retrieval_live as retrieval
    config = json.loads(retrieval.DEFAULT_CONFIG.read_text(encoding='utf-8'))
    config['a_sdk']['context_profile']['max_evidence_tokens'] = 0
    with pytest.raises(ValueError, match='nonzero evidence allowance'):
        retrieval.preflight(config)


@pytest.mark.parametrize('field,value', [('model_calls',4),('tokens',150000),('retrieval_calls',1)])
def test_retrieval_live_preflight_rejects_insufficient_ledger_before_calls(field, value):
    from scripts import run_abc_retrieval_live as retrieval
    config = json.loads(retrieval.DEFAULT_CONFIG.read_text(encoding='utf-8'))
    config['runtime']['budget_limits'][field] = value
    with pytest.raises(ValueError, match='retrieval reservation'):
        retrieval.preflight(config)


def test_retrieval_live_c_factory_uses_target_tokenizer_and_public_entry(tmp_path, monkeypatch):
    import sys
    from types import ModuleType
    from scripts import run_abc_retrieval_live as retrieval
    seen = {}
    class Tokenizer:
        @staticmethod
        def from_file(path):
            seen['path'] = path
            return SimpleNamespace(encode=lambda text, add_special_tokens: SimpleNamespace(ids=[1, 2, 3]))
    tokens = ModuleType('tokenizers'); tokens.Tokenizer = Tokenizer
    adapter = ModuleType('my_c.adapter')
    def create_module(**options):
        seen.update(options)
        return 'public-factory-result'
    adapter.create_module = create_module
    monkeypatch.setitem(sys.modules, 'tokenizers', tokens)
    monkeypatch.setitem(sys.modules, 'my_c.adapter', adapter)
    result = retrieval.create_real_c_module({'path': 'public.html'}, str(tmp_path/'index.sqlite'),
                                           {'path': 'tokenizer.json', 'tokenizer_id': 'actual-target'})
    assert result == 'public-factory-result'
    assert seen['retrieval_config']['tokenizer_id'] == 'actual-target'
    assert seen['retrieval_config']['token_counter']('public snippet') == 3
    assert 'public_code' not in seen['retrieval_config'] and 'public_tests' not in seen['retrieval_config']


@pytest.mark.parametrize('filename', ['config.abc-retrieval.live.example.json',
                                      'config.abc-retrieval.expanded.example.json'])
def test_retrieval_live_budgets_fund_every_authorized_round(filename):
    from reliable_codegen.budget import BudgetLedger
    from scripts import run_abc_retrieval_live as retrieval
    config = json.loads((retrieval.DEFAULT_CONFIG.parent/filename).read_text(encoding='utf-8'))
    retrieval.validate_limits(config)
    runtime = config['runtime']
    profile = config['a_sdk']['context_profile']
    ledger = BudgetLedger(runtime['budget_limits'], runtime['deadline_seconds'])
    issued = []

    def settle(operation, *, model=False, retrieval=False):
        call_id = f'round-budget-{len(issued)}'
        grant = ledger.issue(call_id, '/api/v2/'+operation, profile)
        issued.append(grant)
        if operation in {'generate', 'repair'}:
            assert grant['max_model_calls'] == grant['max_rounds'] == 1
        ledger.settle(call_id, {'call_id':call_id, 'usage_id':'usage-'+call_id,
            'aggregation':'leaf', 'children_usage_ids':[],
            'input_tokens':profile['max_input_tokens'] if model else 0,
            'output_tokens':profile['reserved_output_tokens'] if model else 0,
            'model_calls':int(model), 'retrieval_calls':int(retrieval),
            'execution_calls':int(operation == 'execute')})

    settle('generate', model=True)
    settle('execute')
    for _ in range(runtime['max_repairs']):
        settle('diagnose')  # Native B rules reuse existing execution facts.
        settle('decide', model=True)
        settle('retrieve', retrieval=True)  # FTS: no actual model usage.
        settle('assess', model=True)
        settle('repair', model=True)
        settle('execute')
    settle('execute')  # Final acceptance has a separate execution allowance.
    assert ledger.used['model_calls'] == 1 + 3 * runtime['max_repairs']
    assert ledger.used['execution_calls'] == runtime['max_repairs'] + 2
    assert not ledger.pending and not ledger.unknown_usage_ids


@pytest.mark.parametrize('kind', ['provider_calls', 'third_round_tokens', 'context_window'])
def test_retrieval_live_expanded_limits_reject_inconsistent_caps(kind):
    from scripts import run_abc_retrieval_live as retrieval
    config = json.loads(retrieval.DEFAULT_CONFIG.read_text(encoding='utf-8'))
    if kind == 'provider_calls':
        config['provider']['max_calls'] = 2
    elif kind == 'third_round_tokens':
        config['runtime']['budget_limits']['tokens'] = 6 * (131072 + 16384)
    else:
        config['a_sdk']['context_profile']['max_input_tokens'] = 1048576
    with pytest.raises(ValueError):
        retrieval.validate_limits(config)


def test_retrieval_live_checks_all_repair_rounds_and_their_own_evidence():
    from scripts import run_abc_retrieval_live as retrieval
    def repair(evidence_id, cited):
        return {'operation':'/api/v2/repair',
            'request':{'payload':{'repair_context':{'evidence_bundle':{'evidence':[{'evidence_id':evidence_id}]}}}},
            'response':{'payload':{'status':'completed', 'data':{'evidence_ids':cited}}}}
    calls = [repair('e-1', ['e-1']), repair('e-2', ['e-2'])]
    record = {'a_calls':calls, 'calls':[{'operation':'/api/v2/diagnose',
        'response':{'payload':{'status':'completed', 'usage':{'execution_calls':0}}}}]*2}
    details = {'executions':[{'purpose':'feedback', 'test_outcome':x} for x in ['failed','failed','passed']]}
    assert all(retrieval.repair_checks(record, details).values())
    calls[1]['response']['payload']['data']['evidence_ids'] = ['e-1']
    assert not retrieval.repair_checks(record, details)['accepted_evidence_received_and_cited']


def test_recorded_parent_replay_preserves_origin_and_does_not_call_model(tmp_path, monkeypatch):
    import reliable_a
    from scripts import dataset_pilot
    monkeypatch.setattr(reliable_a, 'create_module', lambda **options: options['runner'])
    origin = 'Replay of prior real A failure; real repair only in this run'
    case = {'buggy':'def add(a, b): return a-b\n', 'generation_origin':origin}
    runner = dataset_pilot.create_seed_module(case, tmp_path)
    result = runner('/api/v2/code/generate', {'call_id':'replayed-parent',
        'payload':{'provided_tests':{'files':[{'path':'tests/test_main.py','content':'# fixed tests\n'}]}}})
    assert result.summary == origin and result.finish_reason == 'recorded-parent-replay'
    assert result.model_calls == result.input_tokens == result.output_tokens == 0
    assert (result.sandbox/'src/main.py').read_text(encoding='utf-8') == case['buggy']


def test_scoped_runtime_environment_preserves_inherited_git_configuration(monkeypatch):
    import os
    from scripts.run_ab_live_no_rag import scoped_environment
    monkeypatch.setenv('SRP_SCOPED_EXISTING', 'before')
    monkeypatch.delenv('SRP_SCOPED_NEW', raising=False)
    before = {k: v for k, v in os.environ.items() if k.startswith('GIT_CONFIG_')}
    revision = integration.git(integration.ROOT, 'rev-parse', 'HEAD')
    with pytest.raises(RuntimeError, match='fixture interruption'):
        with scoped_environment({'SRP_SCOPED_EXISTING': 'during', 'SRP_SCOPED_NEW': 'temporary'}):
            assert os.environ['SRP_SCOPED_EXISTING'] == 'during'
            assert os.environ['SRP_SCOPED_NEW'] == 'temporary'
            raise RuntimeError('fixture interruption')
    assert os.environ['SRP_SCOPED_EXISTING'] == 'before' and 'SRP_SCOPED_NEW' not in os.environ
    assert before == {k: v for k, v in os.environ.items() if k.startswith('GIT_CONFIG_')}
    assert integration.git(integration.ROOT, 'rev-parse', 'HEAD') == revision


def test_multitask_rejects_changed_case_before_external_calls(tmp_path, monkeypatch):
    from scripts import run_ab_multitask as batch
    # Keep the offline guard test independent of private datasets and checkouts.
    data_root = tmp_path / 'python_service/.interop'
    old = data_root / 'dataset-pilot-20261205/bundle.json'
    new = data_root / 'b-dataset-batch40-20261205/bundle.json'
    for path in (old, new):
        path.parent.mkdir(parents=True)
    old.write_text(json.dumps({'cases': [{'id': 'Public/unit-case'}]}), encoding='utf-8')
    new.write_text(json.dumps({'cases': [{'id': cid, 'source_sha256': 'fixture'}
                                        for cid in ['HumanEval/103', 'HumanEval/115']]}), encoding='utf-8')
    manifest = {'cases': [{'id': 'Public/unit-case', 'scenario': 'natural', 'case_sha256': '0' * 64}]}
    (tmp_path / 'dataset_manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    monkeypatch.setattr(batch, 'ROOT', tmp_path)
    monkeypatch.setattr(batch, 'PUBLIC', tmp_path)
    with pytest.raises(ValueError, match='Frozen dataset case changed'):
        batch.load_cases()


def test_multitask_observer_preserves_real_sdk_return_and_usage(tmp_path):
    import asyncio
    from scripts import run_ab_multitask as batch
    seen = []
    result = SimpleNamespace(model_calls=1, input_tokens=7, output_tokens=4)

    async def native(*args):
        seen.append(args)
        return 'unchanged native response'

    records = []
    wrapped = batch.observed_query(native, records, tmp_path / 'observation.json', ['hidden-sentinel'])
    assert asyncio.run(wrapped('public prompt', 'work', 'sdk', 'grant', result)) == 'unchanged native response'
    assert seen == [('public prompt', 'work', 'sdk', 'grant', result)]
    assert records[0]['usage'] == {'model_calls': 1, 'input_tokens': 7, 'output_tokens': 4}


def test_multitask_observer_blocks_hidden_prompt_before_model(tmp_path):
    import asyncio
    from scripts import run_ab_multitask as batch
    seen = []

    async def native(*args):
        seen.append(args)

    wrapped = batch.observed_query(native, [], tmp_path / 'observation.json', ['hidden-sentinel'])
    with pytest.raises(RuntimeError, match='Protected test content'):
        asyncio.run(wrapped('contains hidden-sentinel', None, None, None, None))
    assert not seen and not (tmp_path / 'observation.json').exists()


def test_adapter_preserves_prompt_response_and_usage_and_limits_calls():
    calls, client_options, requests = [], [], []
    response = SimpleNamespace(model_dump=lambda: {"model": "deepseek-flash", "usage": {"total_tokens": 17}})

    class Client:
        def __init__(self, **options):
            client_options.append(options)
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, **arguments):
            requests.append(arguments)
            return response

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

    provider = {"model": "deepseek-flash", "base_url": "https://api.deepseek.com", "max_calls": 1, "timeout_seconds": 30}
    adapter = integration.DeepSeekAdapter(provider, "private-test-token", calls, ["hidden-test-body"], lambda: None, Client)
    create = adapter.factory("decide")().chat.completions.create
    prompt = [{"role": "user", "content": "Check numeric addition"}]
    assert create(model="qwen-plus", messages=prompt, max_tokens=123) is response
    assert requests[0]["messages"] == prompt and requests[0]["max_tokens"] == 123
    assert requests[0]["model"] == "deepseek-flash"
    assert client_options[0]["max_retries"] == 0
    assert calls[0]["response"]["usage"]["total_tokens"] == 17
    assert "private-test-token" not in json.dumps(calls)
    with pytest.raises(RuntimeError, match="call limit"):
        create(model="qwen-plus", messages=prompt)
    assert len(requests) == 1


@pytest.mark.parametrize("body", ["hidden-test-body", "private-test-token"])
def test_adapter_blocks_protected_or_credential_content_before_client_creation(body):
    def unexpected_client(**_options):
        raise AssertionError("No client should be created")

    adapter = integration.DeepSeekAdapter({"max_calls": 1}, "private-test-token", [], ["hidden-test-body"], lambda: None, unexpected_client)
    with pytest.raises(RuntimeError, match="Protected data"):
        adapter.factory("assess")().chat.completions.create(messages=[{"content": body}])
    assert adapter.calls == []


def test_adapter_error_does_not_persist_provider_message_or_retry():
    calls, attempts = [], []

    def failing_client(**_options):
        attempts.append(True)
        raise RuntimeError("provider echoed private-test-token")

    provider = {"model": "deepseek-flash", "base_url": "https://api.deepseek.com", "max_calls": 1, "timeout_seconds": 30}
    adapter = integration.DeepSeekAdapter(provider, "private-test-token", calls, [], lambda: None, failing_client)
    with pytest.raises(RuntimeError, match="DEEPSEEK_assess_RuntimeError") as error:
        adapter.factory("assess")().chat.completions.create(messages=[{"content": "public task"}])
    assert len(attempts) == 1 and calls[0]["status"] == "failed"
    assert "private-test-token" not in str(error.value) + json.dumps(calls)


def test_default_cli_only_checks_local_inputs(monkeypatch, capsys):
    monkeypatch.setattr(integration, "preflight", lambda _config: {"local_check": True})

    def unexpected(*_args, **_options):
        raise AssertionError("Check-only must not request credentials or execute a run")

    monkeypatch.setattr(integration.getpass, "getpass", unexpected)
    monkeypatch.setattr(integration, "run", unexpected)
    assert integration.main([]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "check_only"


def test_config_rejects_credential_values_before_inspecting_sources():
    config = json.loads(integration.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    changed = deepcopy(config)
    changed["provider"]["api_key"] = "private-test-token"
    with pytest.raises(ValueError, match="no credential values"):
        integration.preflight(changed)


def test_command_mapping_preserves_producer_response_and_fixed_tests():
    from reliable_codegen.contracts import ContractRegistry

    registry = ContractRegistry()
    response = registry.fixture("/api/v2/code/generate", "response")
    response["payload"]["data"]["build_manifest"]["test_command"] = ["python", "-m", "unittest"]
    before = deepcopy(response)
    mapped = integration.adapt_a_test_command(response)
    registry.validate_response("/api/v2/code/generate", mapped)
    assert response == before
    original = before["payload"]["data"]
    data = mapped["payload"]["data"]
    assert data["test_artifact"] == original["test_artifact"]
    assert data["code_artifact"] == original["code_artifact"]
    assert data["build_manifest"]["manifest_id"] != original["build_manifest"]["manifest_id"]
    assert data["build_manifest"]["test_command"] == ["python", "-m", "pytest", "tests"]
    assert data["extensions"]["b_review"]["original_build_manifest"] == original["build_manifest"]


@pytest.mark.parametrize("command", [["python", "-m", "pytest", "tests"], ["python", "-c", "unsafe"]])
def test_review_mapping_never_broadens_other_commands(command):
    response = {"payload_type": "GenerationHandoff", "payload": {"status": "completed", "data": {
        "build_manifest": {"test_command": command}}}}
    assert integration.adapt_a_test_command(response) is response


def test_a_fixture_exercises_new_envelope_and_preserves_exact_bytes(tmp_path):
    envelope = pytest.importorskip("reliable_a.envelope", reason="Requires the optional A review checkout")
    from reliable_codegen.contracts import ContractRegistry

    request = ContractRegistry().fixture("/api/v2/code/generate", "request")
    native = hasattr(envelope, "next_revision")
    if native:
        from reliable_codegen.utils import file_entry, files_hash
        tests = request["payload"]["provided_tests"]
        tests["files"] = [file_entry("tests/test_main.py", integration.unittest_review_source())]
        tests["test_hash"] = files_hash(tests["files"])
    root = tmp_path / "a"
    module = integration.create_a_review_module(str(root), pytest_compat=not native, native_unittest=native)
    response = module.call("/api/v2/code/generate", request)
    assert response["payload"]["status"] == "completed"
    tests = request["payload"]["provided_tests"]
    assert response["payload"]["data"]["test_artifact"] == tests
    for item in tests["files"]:
        assert (root / request["call_id"] / item["path"]).read_bytes() == item["content"].encode("utf-8")
    saved = json.loads((root / "original-a-responses.jsonl").read_text(encoding="utf-8"))
    from srp_b.sandbox import UNITTEST_COMMAND
    expected = UNITTEST_COMMAND if native else ["python", "-m", "unittest"]
    assert saved["response"]["payload"]["data"]["build_manifest"]["test_command"] == expected
    assert response["payload"]["usage"]["model_calls"] == 0


def test_offline_run_does_not_request_credentials(monkeypatch, capsys):
    config_path = integration.ROOT / "docs/integration/config.abc-a831.offline.example.json"
    monkeypatch.setattr(integration, "preflight", lambda _config: {})

    def unexpected(*_args, **_options):
        raise AssertionError("Offline C must not request credentials")

    def run(config, checked, secret):
        assert config["c_model_mode"] == "offline" and secret is None
        return {"run_summary": {"state": "accepted", "mock": True, "budget": {"used": {}}},
                "checks": {"offline": True}, "actual_model_request_attempts": 0,
                "c_model_mode": "offline simulated judgments"}, "private-result.json"

    monkeypatch.setattr(integration.getpass, "getpass", unexpected)
    monkeypatch.setattr(integration, "run", run)
    assert integration.main(["--config", str(config_path), "--run"]) == 0
    assert json.loads(capsys.readouterr().out)["actual_model_request_attempts"] == 0


def test_live_no_rag_rejects_inline_credentials_and_other_routes():
    from scripts import run_ab_live_no_rag as live

    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    changed = deepcopy(config)
    changed["provider"]["api_key"] = "private-test-token"
    with pytest.raises(ValueError, match="official DeepSeek"):
        live.preflight(changed)
    changed = deepcopy(config)
    changed["runtime"]["routing_mode"] = "always_rag"
    with pytest.raises(ValueError, match="no_rag"):
        live.preflight(changed)


def test_live_check_only_does_not_load_a_or_call_models(monkeypatch, capsys):
    from scripts import run_ab_live_no_rag as live

    monkeypatch.setattr(live, "preflight", lambda _config: {"checked": True})

    def unexpected(*_args, **_kwargs):
        raise AssertionError("Check-only must not run modules")

    monkeypatch.setattr(live, "run", unexpected)
    assert live.main([]) == 0
    assert json.loads(capsys.readouterr().out) == {"mode": "check_only", "checked": True}


def test_live_a_uses_pinned_real_tokenizer_and_public_factory(monkeypatch):
    import sys
    from scripts import run_ab_live_no_rag as live

    observed = {}

    class Tokenizer:
        @staticmethod
        def from_file(path):
            observed["path"] = path
            return Tokenizer()

        def encode(self, text, *, add_special_tokens):
            observed.update(text=text, add_special_tokens=add_special_tokens)
            return SimpleNamespace(ids=[42, 43])

    def create_module(**options):
        observed.update(options)
        return "public-factory-result"

    monkeypatch.setitem(sys.modules, "tokenizers", SimpleNamespace(Tokenizer=Tokenizer))
    monkeypatch.setitem(sys.modules, "reliable_a", SimpleNamespace(create_module=create_module))
    options = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8"))["a_sdk"]
    before = deepcopy(options)
    assert live.create_live_a_module(options) == "public-factory-result"
    assert options == before and observed["use_sdk"] is True
    assert observed["sdk_config"]["token_counter"]("示例") == 2
    assert observed["add_special_tokens"] is False
    assert Path(observed["path"]).is_absolute()


def test_a_manifest_generator_preserves_canonical_utf8_bytes(tmp_path):
    import subprocess
    import sys
    from scripts import run_ab_live_no_rag as live

    config = json.loads(live.DEFAULT_CONFIG.read_text(encoding="utf-8"))
    source = (live.ROOT / config["sources"]["A"]["path"]).resolve()
    script = source / "modules/a/agents/code-gen/.claude/skills/sandbox-manifest-generation/scripts/generate_manifest.py"
    if not script.is_file():
        pytest.skip("Requires the configured external A checkout")
    result = subprocess.run([sys.executable, str(script), "--dir", str(tmp_path),
                             "--workspace", str(tmp_path), "--language", "python"],
                            capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["ok"] is True
    from agents._shared.python_test_command import PYTHON_BUILD_FILES
    for name, expected in PYTHON_BUILD_FILES.items():
        assert (tmp_path / name).read_bytes() == expected.encode("utf-8")


def test_dataset_fixed_tests_do_not_embed_the_reference_solution():
    from scripts import dataset_pilot as data

    case = {"entry": "answer", "instruction": "Return the answer.", "reference": "REFERENCE_SENTINEL",
            "buggy": "BUGGY_SENTINEL", "public_tests": data.test_source("answer", [([], 42)]),
            "final_tests": data.test_source("answer", [([], 43)])}
    inputs = data.build_inputs(case)
    assert "REFERENCE_SENTINEL" not in json.dumps(inputs)
    assert "BUGGY_SENTINEL" not in json.dumps(inputs)
    assert inputs["public_tests"]["test_hash"] != inputs["final_tests"]["test_hash"]
    assert inputs["final_tests"]["kind"] == "final_hidden"
    assert inputs["task_spec"]["instruction"] == case["instruction"]


def test_dataset_assertion_wrapper_keeps_each_expected_value():
    import ast
    from scripts import dataset_pilot as data

    pairs = [([[1, 2]], [1, 2]), (["a'\\\nb"], False)]
    source = data.test_source("answer", pairs)
    tree = ast.parse(source)
    methods = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert len(methods) == len(pairs)
    assert all(isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Call) for n in methods)
    with pytest.raises(ValueError, match="nonempty"):
        data.test_source("answer", [])


def test_dataset_preparation_cannot_overwrite_a_used_split(tmp_path):
    from scripts import dataset_pilot as data

    (tmp_path / "live_index.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="frozen bundle"):
        data.prepare(tmp_path, {})


def test_live_diagnosis_accuracy_keeps_failed_backend_in_denominator():
    from evals.runners.run_live_diagnosis_eval import metrics

    rows = [{"truth": {"label": "none"}, "rules": {"prediction": "none"}},
            {"truth": {"label": "runtime_error"}, "rules": {}},
            {"truth": {"label": "timeout"}, "rules": {"prediction": "unknown"}},
            {"truth": {"label": None}, "rules": {"prediction": "none"}}]
    result = metrics(rows, "rules")
    assert result["correct"] == 1 and result["total"] == 3
    assert result["accuracy"] == 1 / 3
    assert result["truth_unavailable"] == 1
    assert result["abstain_or_backend_failure"] == 2


def test_real_deepseek_diagnosis_facade_preserves_payload_and_usage():
    from evals.runners.run_live_diagnosis_eval import DeepSeekClient

    requests, calls = [], []
    response = SimpleNamespace(model_dump=lambda **kwargs: {"usage": {"input_tokens": 10, "output_tokens": 3}})
    native = SimpleNamespace(messages=SimpleNamespace(
        count_tokens=lambda **kwargs: SimpleNamespace(input_tokens=10),
        create=lambda **kwargs: (requests.append(kwargs), response)[1]))
    native.with_options = lambda **kwargs: native
    native.close = lambda: None
    client = DeepSeekClient(native, calls, lambda: None).with_options(timeout=5)
    messages = [{"role": "user", "content": "Public evidence"}]
    assert client.messages.count_tokens(model="deepseek-flash", messages=messages).input_tokens == 10
    assert client.messages.create(model="deepseek-flash", messages=messages, max_tokens=100) is response
    assert requests[0]["messages"] == messages
    assert requests[0]["max_tokens"] == 100
    assert requests[0]["extra_body"] == {"thinking": {"type": "disabled"}}
    assert calls[0]["response"]["usage"]["output_tokens"] == 3


def test_live_diagnosis_syntax_truth_does_not_execute_source(monkeypatch):
    from evals.runners.run_live_diagnosis_eval import oracle
    import srp_b.sandbox

    def unexpected(*args, **kwargs):
        raise AssertionError("Syntax truth needs no target execution")

    monkeypatch.setattr(srp_b.sandbox, "bounded_command", unexpected)
    result = oracle("def broken()\n    return 1\n", "", "unused-image")
    assert result["label"] == "syntax_error" and result["target_executions"] == 0


def test_live_diagnosis_caller_budget_matches_grant_without_changing_facts():
    from evals.runners.run_live_diagnosis_eval import authorize_diagnosis
    from srp_b.samples import request
    from srp_b.module import BModule, DIAGNOSE
    from reliable_codegen.contracts import ContractRegistry

    old = request(DIAGNOSE)
    new = authorize_diagnosis(old)
    assert new["payload"]["failure_source"] == old["payload"]["failure_source"]
    assert new["payload"]["code_artifact"] == old["payload"]["code_artifact"]
    assert new["call_id"] != old["call_id"]
    assert new["payload"]["call_grant"]["max_execution_calls"] == 0
    assert BModule._authorize(new) > 0
    ContractRegistry().validate_request(DIAGNOSE, new)


def test_batch_quix_adapter_preserves_generator_and_tuple_semantics():
    import ast
    from evals.runners.run_dataset_batch_eval import quix_tests, safe_input

    generator = quix_tests("flatten", [([[1, [2]]], [1, 2])])
    tuples = quix_tests("hanoi", [([1, 1, 3], [[1, 3]])])
    assert "list(flatten(" in generator
    assert "[(1, 3)]" in tuples
    ast.parse(generator); ast.parse(tuples)
    assert safe_input(10 ** 1000) is False
    assert safe_input(float("inf")) is False


def test_diagnosis_model_limit_survives_sdk_with_options():
    from evals.runners.run_live_diagnosis_eval import DeepSeekClient

    native = SimpleNamespace(messages=SimpleNamespace(create=lambda **kwargs: SimpleNamespace(model_dump=lambda **opts: {})))
    native.with_options = lambda **kwargs: native
    calls = []
    client = DeepSeekClient(native, calls, lambda: None, max_calls=1).with_options(timeout=5)
    client.messages.create(model="deepseek-flash")
    with pytest.raises(RuntimeError, match="limit reached"):
        client.messages.create(model="deepseek-flash")
    assert len(calls) == 1


def test_empty_generation_group_never_submits_a_model_request(monkeypatch):
    import openai
    from evals.runners.run_live_diagnosis_eval import generate

    monkeypatch.setenv("DEEPSEEK_API_KEY", "not-a-real-key")
    def unexpected(*args, **kwargs):
        raise AssertionError("Empty selection must not create a client")
    monkeypatch.setattr(openai, "OpenAI", unexpected)
    record = {"generation_calls": []}
    assert generate([], record, lambda: None) == {}
    assert record["generation_calls"] == []


def test_acceptance_reference_literals_keep_tuple_and_list_distinct():
    from scripts.run_abc_batch_acceptance import decode_outputs

    values = decode_outputs("REFERENCE_OUTPUTS:[(1, 2), [1, 2], {'a': 3}]\n", 3)
    assert type(values[0]) is tuple and type(values[1]) is list
    with pytest.raises(ValueError, match="count"):
        decode_outputs("REFERENCE_OUTPUTS:[1]\n", 2)
    with pytest.raises((ValueError, SyntaxError)):
        decode_outputs("REFERENCE_OUTPUTS:__import__('os').getcwd()\n", 1)


@pytest.mark.parametrize("mutation", ["reservation", "unknown", "pending_a", "failed_c"])
def test_acceptance_batch_never_continues_after_unsettled_call(mutation):
    from scripts.run_abc_batch_acceptance import reconciled

    record = {"status": "finished", "run_summary": {"unknown_usage_ids": [], "budget": {"reserved": {"tokens": 0}}},
              "a_sdk_queries": [{"status": "completed"}], "c_model_calls": [{"status": "completed"}]}
    assert reconciled(record)
    if mutation == "reservation":
        record["run_summary"]["budget"]["reserved"]["tokens"] = 1
    elif mutation == "unknown":
        record["run_summary"]["unknown_usage_ids"] = ["usage-unknown"]
    elif mutation == "pending_a":
        record["a_sdk_queries"][0]["status"] = "submitted"
    else:
        record["c_model_calls"][0]["status"] = "failed"
    assert not reconciled(record)


def test_acceptance_timeout_agreement_uses_execution_status():
    from scripts.run_abc_batch_acceptance import execution_agrees

    fact = {"truth": "timeout", "b_call_status": "completed", "b_test_outcome": "unknown", "b_execution_status": "timeout"}
    assert execution_agrees(fact)
    fact["b_execution_status"] = "infrastructure_error"
    assert not execution_agrees(fact)

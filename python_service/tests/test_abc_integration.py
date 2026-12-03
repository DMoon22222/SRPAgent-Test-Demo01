"""Check the integration adapter without credentials, Docker or network access."""

from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from scripts import run_abc_integration as integration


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

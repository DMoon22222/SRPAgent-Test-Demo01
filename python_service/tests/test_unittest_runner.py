"""Policy and report mapping checks; generated tests run only in Docker smoke."""

from copy import deepcopy
import io
import sys
import unittest
from xml.etree import ElementTree as ET

import pytest

from srp_b.samples import request
from srp_b.module import EXECUTE
from srp_b.sandbox import DockerRunner, UNITTEST_COMMAND, parse_cases
from srp_b.unittest_runner import Result


def payload():
    value = request(EXECUTE)["payload"]
    value["build_manifest"]["test_command"] = list(UNITTEST_COMMAND)
    return value


def test_canonical_discovery_is_allowed_without_rewriting_manifest():
    value = payload()
    before = deepcopy(value)
    DockerRunner.validate_policy(value)
    assert value == before


@pytest.mark.parametrize("command", [
    ["python", "-m", "unittest"],
    UNITTEST_COMMAND + ["--locals"],
    ["python", "-m", "unittest", "discover", "-s", "../", "-p", "test_*.py", "-v"],
    ["bash", "run_tests.sh"],
])
def test_unrecognized_command_or_discovery_arguments_are_rejected(command):
    value = payload()
    value["build_manifest"]["test_command"] = command
    with pytest.raises(ValueError):
        DockerRunner.validate_policy(value)


def test_discovery_rejects_tests_outside_authorized_directory():
    value = payload()
    value["test_artifact"]["files"][0]["path"] = "elsewhere/test_main.py"
    with pytest.raises(ValueError, match="UNAUTHORIZED_TEST_TARGET"):
        DockerRunner.validate_policy(value)


def test_execution_driver_metadata_uses_result_extension_without_changing_context(tmp_path):
    from srp_b.module import BModule
    from test_local_v2 import SyntheticRunner

    runner = SyntheticRunner()
    runner.overrides["execution_driver"] = {"framework": "unittest", "collector": "stdlib-junit"}
    module = BModule(state_dir=tmp_path / "state", runner=runner)
    response = module.call(EXECUTE, request(EXECUTE))
    assert response["payload"]["status"] == "completed"
    fact = response["payload"]["data"]
    assert fact["extensions"]["srp_b"]["execution_driver"]["framework"] == "unittest"
    assert "extensions" not in fact["execution_context"]


def test_unittest_result_maps_success_failure_error_skip_and_expected_outcomes():
    result = Result(io.StringIO(), True, 0)
    def case(name):
        return type("Case", (unittest.TestCase,), {name: lambda self: None})(name)
    result.addSuccess(case("test_pass"))
    result.addSkip(case("test_skip"), "reason")
    try:
        raise AssertionError("bad assertion\x00")
    except AssertionError:
        result.addFailure(case("test_fail"), sys.exc_info())
        result.addExpectedFailure(case("test_expected"), sys.exc_info())
    try:
        raise ValueError("bad input")
    except ValueError:
        result.addError(case("test_error"), sys.exc_info())
    result.addUnexpectedSuccess(case("test_unexpected"))
    root = ET.Element("testsuite")
    root.extend(result.cases)
    cases = parse_cases(ET.tostring(root), "public")
    assert [x["status"] for x in cases] == ["passed", "skipped", "failed", "skipped", "error", "failed"]
    assert cases[2]["error_type"] == "AssertionError"
    assert cases[4]["error_type"] == "ValueError"
    assert all(x["oracle_level"] == "public" for x in cases)
    assert "\x00" not in cases[2]["message"]

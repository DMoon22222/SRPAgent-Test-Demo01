"""Trusted unittest reporter, passed as source to Python inside B's Docker only.

This file is never imported to discover or execute tests on the host.
"""

import os
import re
import sys
import unittest
from xml.etree import ElementTree as ET

REPORT = "/workspace/tmp/b-junit.xml"
MAX_REPORT = 2 * 1024 * 1024


def clean(value):
    return re.sub(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]", "", str(value))


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = []
        self.subtest_parents = set()

    def record(self, test, status=None, err=None, message=""):
        if len(self.cases) >= 5000:
            raise RuntimeError("TEST_REPORT_TOO_LARGE")
        identity = test.id()
        classname, _, name = identity.rpartition(".")
        case = ET.Element("testcase", classname=clean(classname), name=clean(name or identity))
        if status:
            detail = ET.SubElement(case, status)
            if err:
                detail.set("type", clean(err[0].__name__))
                detail.text = clean(self._exc_info_to_string(err, test)[:4096])
                tb = err[2]
                while tb and tb.tb_next:
                    tb = tb.tb_next
                if tb:
                    case.set("file", clean(os.path.relpath(tb.tb_frame.f_code.co_filename, "/workspace")))
                    case.set("line", str(max(0, tb.tb_lineno - 1)))
            else:
                detail.set("message", clean(message[:4096]))
        self.cases.append(case)

    def addSuccess(self, test):
        super().addSuccess(test)
        if test.id() not in self.subtest_parents:
            self.record(test)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record(test, "failure", err)

    def addError(self, test, err):
        super().addError(test, err)
        self.record(test, "error", err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record(test, "skipped", message=reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.record(test, "skipped", message="Expected failure: " + str(err[1]))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record(test, "failure", message="Unexpected success of an expected failure")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        self.subtest_parents.add(test.id())
        tag = None if err is None else "failure" if issubclass(err[0], test.failureException) else "error"
        self.record(subtest, tag, err)


def main():
    # -I imports this reporter's standard-library dependencies before target paths.
    sys.path.insert(0, "/workspace")
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
    root = ET.Element("testsuite", tests=str(len(result.cases)))
    root.extend(result.cases)
    report = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if len(report) > MAX_REPORT:
        raise RuntimeError("TEST_REPORT_TOO_LARGE")
    with open(REPORT, "wb") as stream:
        stream.write(report)
    return (0 if result.wasSuccessful() else 1) if result.cases else 5


if __name__ == "__main__":
    raise SystemExit(main())

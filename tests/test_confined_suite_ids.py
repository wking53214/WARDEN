"""A confined suite run names its tests the same way every time, even when a test id holds the temp folder.

A confined run gets a new random scratch folder as TMPDIR on every run. A test parametrised by the temp folder
(`@pytest.mark.parametrize("where", [tempfile.gettempdir()])`) then carries that folder in its id, so two runs of
the same suite name the same test two ways. The Judge pairs tests by id, reads the old id as gone and a new one as
added, and REJECTs a harmless change. Two confined runs of one suite must give equal ids.
"""

import sys

import pytest

from warden import sandbox
from warden.suite import run_suite

needs_limits = pytest.mark.skipif(sandbox.unavailable() is not None, reason="this machine cannot confine a suite")

#: Two tests: one parametrised by the temp folder, one plain.
SUITE = '''import tempfile
import pytest


@pytest.mark.parametrize("where", [tempfile.gettempdir()])
def test_scratch_is_writable(where):
    assert where


def test_plain():
    assert True
'''


def _target(tmp_path):
    target = tmp_path / "proj"
    (target / "tests").mkdir(parents=True)
    (target / "tests" / "test_tmp.py").write_text(SUITE, encoding="utf-8")
    (target / "pyproject.toml").write_text('[project]\nname = "demo"\nversion = "0.0.1"\n', encoding="utf-8")
    return target


@needs_limits
def test_two_confined_runs_give_equal_test_ids(tmp_path):
    target = _target(tmp_path)
    first = run_suite(target, sys.executable, 120, "pytest", confine=True)
    second = run_suite(target, sys.executable, 120, "pytest", confine=True)
    assert first.ran and first.green and first.passed == 2, first.describe()
    assert second.ran and second.green and second.passed == 2, second.describe()
    assert first.test_outcomes is not None and len(first.test_outcomes) == 2
    assert first.test_outcomes == second.test_outcomes


@needs_limits
def test_the_scratch_folder_is_named_in_the_id_not_spelled_out(tmp_path):
    run = run_suite(_target(tmp_path), sys.executable, 120, "pytest", confine=True)
    names = [name for name, _ in run.test_outcomes]
    assert "tests/test_tmp.py::test_scratch_is_writable[<scratch>]" in names, names
    assert not any("warden-suite-scratch" in name for name in names)
    assert "tests/test_tmp.py::test_plain" in names


def test_the_scratch_folder_is_stripped_from_failed_ids_and_skip_messages():
    from warden.suite import _without_scratch
    report = {"failed_ids": ["t.py::t[/tmp/s-1]"], "test_outcomes": (("t.py::t[/tmp/s-1]", "failed"),),
              "skip_reasons": (("t.py::u[/tmp/s-1]", "no /tmp/s-1/x"),), "passed": 0}
    out = _without_scratch(report, "/tmp/s-1")
    assert out["failed_ids"] == ["t.py::t[<scratch>]"]
    assert out["test_outcomes"] == (("t.py::t[<scratch>]", "failed"),)
    assert out["skip_reasons"] == (("t.py::u[<scratch>]", "no <scratch>/x"),)
    assert out["passed"] == 0
    none = _without_scratch({"failed_ids": [], "test_outcomes": None, "skip_reasons": None}, "/tmp/s-1")
    assert none["test_outcomes"] is None and none["skip_reasons"] is None

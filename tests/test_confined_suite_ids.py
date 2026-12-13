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

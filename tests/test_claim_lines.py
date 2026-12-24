"""A1 of the claim-test hardening: Warden records which changed lines the claim test ran."""
import sys
from pathlib import Path

from warden.claimlines import changed_hunks, coverage_record
from warden.guard import Snapshot
from warden.suite import run_claim_test

CODE = "def f(x):\n    if x > 1:\n        return 'big'\n    return 'small'\n"
CHANGED = "def f(x):\n    if x > 1:\n        return 'large'\n    return 'small'\n"


def _target(tmp_path: Path) -> Path:
    (tmp_path / "mod.py").write_text(CODE)
    return tmp_path


def _hunks(tmp_path: Path):
    snap = Snapshot(_target(tmp_path))
    (tmp_path / "mod.py").write_text(CHANGED)
    return changed_hunks(snap.files, tmp_path)


def test_changed_hunks_names_only_the_replaced_line(tmp_path):
    assert _hunks(tmp_path) == {"mod.py": [[3]]}


def test_test_files_and_unchanged_files_are_left_out(tmp_path):
    (tmp_path / "test_x.py").write_text("def test_a():\n    assert 1\n")
    snap = Snapshot(_target(tmp_path))
    (tmp_path / "test_x.py").write_text("def test_a():\n    assert 2\n")
    assert changed_hunks(snap.files, tmp_path) == {}


def _claim(tmp_path: Path, body: str, hunks):
    claim = tmp_path.parent / f"{tmp_path.name}_claim.py"
    claim.write_text(body)
    run = run_claim_test(tmp_path, sys.executable, claim, 120.0, cover_files=list(hunks))
    return run, coverage_record(hunks, run.executed)


def test_a_claim_test_that_runs_the_changed_line_is_counted(tmp_path):
    hunks = _hunks(tmp_path)
    run, rec = _claim(tmp_path, "import mod\ndef test_a():\n    assert mod.f(5) == 'large'\n", hunks)
    assert run.ran and run.passed == 1
    assert rec == {"checked": True, "skipped": 0,
                   "files": [{"file": "mod.py", "hunks": [{"executable": 1, "executed": 1}]}]}


def test_a_claim_test_that_misses_the_changed_line_is_counted_as_missing(tmp_path):
    hunks = _hunks(tmp_path)
    run, rec = _claim(tmp_path, "import mod\ndef test_a():\n    assert mod.f(0) == 'small'\n", hunks)
    assert run.ran and run.passed == 1
    assert rec["files"][0]["hunks"] == [{"executable": 1, "executed": 0}]


def test_no_line_record_says_not_checked():
    assert coverage_record({"a.py": [[1]]}, None)["checked"] is False

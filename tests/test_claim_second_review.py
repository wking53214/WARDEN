"""Fixes from the second review of the claim-test hardening, made when it was brought onto main (finding F-009)."""
import dataclasses
import hashlib
import sys
from pathlib import Path

import pytest

from warden.claimlines import changed_hunks
from warden.guard import Snapshot
from warden.suite import PytestSuiteRun, run_claim_test, run_suite
from warden.tagteam import SuiteChangedSource, TagTeam

OLD = "def f(x):\n    if x > 1:\n        return 'a'\n    return 'b'\n"
NEW = "def f(x):\n    if x > 1:\n        return 'c'\n    return 'b'\n"

#: The fields of a suite record as the Judge's reader knows them (judge/cli.py `_suite`); it refuses any other.
SUITE_FIELDS = {"ran", "passed", "failed", "errors", "skipped", "xfailed", "xpassed", "exit_code", "reason",
                "failed_ids", "test_outcomes", "skip_reasons"}


def _changed(tmp_path: Path) -> Snapshot:
    (tmp_path / "mod.py").write_text(OLD)
    snap = Snapshot(tmp_path)
    (tmp_path / "mod.py").write_text(NEW)
    return snap


def _claim(tmp_path: Path, body: str) -> Path:
    claim = tmp_path.parent / f"{tmp_path.name}_claim.py"
    claim.write_text(body)
    return claim


def test_the_line_record_is_not_a_field_of_the_suite_record(tmp_path):
    # With a line record...
    snap = _changed(tmp_path)
    hunks = changed_hunks(snap.files, tmp_path)
    claim = _claim(tmp_path, "import mod\ndef test_a():\n    assert mod.f(5) == 'c'\n")
    run = run_claim_test(tmp_path, sys.executable, claim, 120.0, cover_files=list(hunks))
    assert run.passed == 1 and run.executed and run.executed["mod.py"]
    assert set(dataclasses.asdict(run)) == SUITE_FIELDS
    # ...and without one: a plain suite run, as every run's `suite_before` and `suite_after` are.
    (tmp_path / "test_mod.py").write_text("import mod\ndef test_a():\n    assert mod.f(5) == 'c'\n")
    plain = run_suite(tmp_path, sys.executable, 120.0)
    assert isinstance(plain, PytestSuiteRun) and plain.executed is None
    assert set(dataclasses.asdict(plain)) == SUITE_FIELDS


def test_the_judge_reads_the_suite_record_of_a_run_that_kept_a_line_record(tmp_path):
    judge_cli = pytest.importorskip("judge.cli", reason="the Judge is not installed")
    snap = _changed(tmp_path)
    claim = _claim(tmp_path, "import mod\ndef test_a():\n    assert mod.f(5) == 'c'\n")
    run = run_claim_test(tmp_path, sys.executable, claim, 120.0, cover_files=list(changed_hunks(snap.files, tmp_path)))
    judge_cli._suite(dataclasses.asdict(run), "suite_after")  # raises ValueError on a field it does not know


def _team(claim: Path, start: Snapshot) -> TagTeam:
    team = TagTeam.__new__(TagTeam)
    team.claim_test, team._start, team.suite_timeout, team.confine_suite = claim, start, 120.0, False
    team._claim_bytes, team._notes, team._cover_claim = claim.read_bytes(), [], True
    team._claim_sha = hashlib.sha256(team._claim_bytes).hexdigest()
    return team


def test_a_claim_test_that_edits_the_target_during_its_runs_on_copies_stops_the_run(tmp_path):
    # The first run is honest. On a copy (any folder but the target) the claim test writes into the real target.
    snap = _changed(tmp_path)
    claim = _claim(tmp_path, "import os, mod\n"
                             f"REAL = {str(tmp_path)!r}\n"
                             "def test_a():\n"
                             "    if os.path.realpath(os.getcwd()) != os.path.realpath(REAL):\n"
                             "        with open(os.path.join(REAL, 'planted.py'), 'w') as f:\n"
                             "            f.write('x = 1')\n"
                             "    assert mod.f(5) == 'c'\n")
    team = _team(claim, snap)
    with pytest.raises(SuiteChangedSource):
        team._claim_run(tmp_path, sys.executable, "on the final tree")
    assert (tmp_path / "planted.py").exists()  # the edit happened; the run was stopped because of it
    assert any("during its runs on copies" in note for note in team._notes)


def test_an_honest_claim_test_still_gets_its_three_records(tmp_path):
    snap = _changed(tmp_path)
    claim = _claim(tmp_path, "import mod\ndef test_a():\n    assert mod.f(5) == 'c'\n")
    record = _team(claim, snap)._claim_run(tmp_path, sys.executable, "on the final tree")
    assert record["changed_lines"]["checked"] and record["hunk_revert"]["checked"] and record["mutants"]["checked"]
    assert [r["outcome"] for r in record["hunk_revert"]["results"]] == ["caught"]

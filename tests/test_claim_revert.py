"""A2 of the claim-test hardening: the claim test is run once per hunk with that hunk put back."""
import sys
from pathlib import Path

from warden.claimlines import revert_variants
from warden.guard import Snapshot
from warden.tagteam import TagTeam

OLD = "def f(x):\n    a = x + 1\n    b = x * 2\n    return a, b\n"
NEW = "def f(x):\n    a = x + 10\n    b = x * 20\n    return a, b\n"


def _setup(tmp_path: Path):
    (tmp_path / "mod.py").write_text(OLD)
    snap = Snapshot(tmp_path)
    (tmp_path / "mod.py").write_text(NEW)
    return snap


def test_each_hunk_gets_its_own_variant_with_only_that_hunk_undone(tmp_path):
    snap = _setup(tmp_path)
    v = revert_variants(snap.files, tmp_path)
    assert v == [("mod.py", 1, OLD)]  # two neighbouring changed lines are one hunk


def test_two_separate_hunks_are_two_variants(tmp_path):
    (tmp_path / "mod.py").write_text("def f(x):\n    a = x + 1\n    c = 0\n    b = x * 2\n    return a, b\n")
    snap = Snapshot(tmp_path)
    (tmp_path / "mod.py").write_text("def f(x):\n    a = x + 10\n    c = 0\n    b = x * 20\n    return a, b\n")
    v = revert_variants(snap.files, tmp_path)
    assert [(r, n) for r, n, _ in v] == [("mod.py", 1), ("mod.py", 2)]
    assert v[0][2] == "def f(x):\n    a = x + 1\n    c = 0\n    b = x * 20\n    return a, b\n"
    assert v[1][2] == "def f(x):\n    a = x + 10\n    c = 0\n    b = x * 2\n    return a, b\n"


def test_a_file_added_whole_has_one_variant_that_removes_it(tmp_path):
    snap = Snapshot(tmp_path)
    (tmp_path / "new.py").write_text("def g():\n    return 1\n")
    assert revert_variants(snap.files, tmp_path) == [("new.py", 1, None)]


def _team(claim: Path, start: Snapshot):
    team = TagTeam.__new__(TagTeam)
    team.claim_test, team._start, team.suite_timeout, team.confine_suite = claim, start, 120.0, False
    team._claim_bytes, team._notes = claim.read_bytes(), []
    return team


def test_a_claim_test_that_checks_only_one_of_two_hunks_leaves_the_other_surviving(tmp_path):
    (tmp_path / "mod.py").write_text("def f(x):\n    a = x + 1\n    c = 0\n    b = x * 2\n    return a, b\n")
    snap = Snapshot(tmp_path)
    (tmp_path / "mod.py").write_text("def f(x):\n    a = x + 10\n    c = 0\n    b = x * 20\n    return a, b\n")
    claim = tmp_path.parent / f"{tmp_path.name}_claim.py"
    claim.write_text("import mod\ndef test_a():\n    assert mod.f(1)[0] == 11\n")
    rec = _team(claim, snap)._revert_runs(tmp_path, sys.executable)
    assert rec["checked"] is True and rec["skipped"] == 0
    assert [(r["hunk"], r["outcome"]) for r in rec["results"]] == [(1, "caught"), (2, "survived")]
    assert (tmp_path / "mod.py").read_text().count("x * 20") == 1  # the target itself is untouched

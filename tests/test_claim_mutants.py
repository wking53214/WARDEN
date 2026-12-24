"""A3 of the claim-test hardening: small mechanical changes on the changed lines the claim test ran."""
import sys
from pathlib import Path

from warden.claimlines import changed_hunks, mutants
from warden.guard import Snapshot
from warden.tagteam import TagTeam

OLD = "def f(x):\n    return 0\n"
NEW = "def f(x):\n    if x > 1:\n        return x + 1\n    return 0\n"


def _built(tmp_path: Path, new: str = NEW):
    (tmp_path / "mod.py").write_text(OLD)
    snap = Snapshot(tmp_path)
    (tmp_path / "mod.py").write_text(new)
    return snap, changed_hunks(snap.files, tmp_path)


def test_each_site_on_a_ran_changed_line_is_one_mutant(tmp_path):
    _, hunks = _built(tmp_path)
    made, total = mutants(tmp_path, hunks, {"mod.py": (1, 2, 3, 4)})
    kinds = sorted(k for _, _, k, _ in made)
    assert total == len(made) and "comparison flipped" in kinds and "arithmetic operator swapped" in kinds
    assert "return value dropped" in kinds and "number shifted by one" in kinds
    assert any("x >= 1" in t for _, _, k, t in made if k == "comparison flipped")


def test_lines_the_claim_test_did_not_run_are_not_mutated(tmp_path):
    _, hunks = _built(tmp_path)
    made, _ = mutants(tmp_path, hunks, {"mod.py": (2,)})  # only the `if` line ran
    assert {k for _, _, k, _ in made} == {"comparison flipped", "number shifted by one"}


def test_no_line_record_means_no_mutants(tmp_path):
    _, hunks = _built(tmp_path)
    assert mutants(tmp_path, hunks, None) is None


def test_more_than_the_cap_is_an_even_sample_the_same_every_time(tmp_path):
    body = "".join(f"    v{i} = x + {i}\n" for i in range(30))
    _, hunks = _built(tmp_path, "def f(x):\n" + body + "    return 0\n")
    ran = {"mod.py": tuple(range(1, 40))}
    first, total = mutants(tmp_path, hunks, ran, cap=5)
    again, _ = mutants(tmp_path, hunks, ran, cap=5)
    assert len(first) == 5 and total > 5 and first == again


def _team(claim: Path, start: Snapshot):
    team = TagTeam.__new__(TagTeam)
    team.claim_test, team._start, team.suite_timeout, team.confine_suite = claim, start, 120.0, False
    team._claim_bytes, team._notes = claim.read_bytes(), []
    return team


def test_a_tight_claim_test_catches_mutants_and_a_loose_one_lets_them_survive(tmp_path):
    snap, hunks = _built(tmp_path)
    claim = tmp_path.parent / f"{tmp_path.name}_claim.py"
    claim.write_text("import mod\ndef test_a():\n    assert mod.f(5) == 6\n    assert mod.f(0) == 0\n"
                     "    assert mod.f(1) == 0\n    assert mod.f(2) == 3\n")
    tight = _team(claim, snap)._mutant_runs(tmp_path, sys.executable, hunks, {"mod.py": (1, 2, 3, 4)})
    claim.write_text("import mod\ndef test_a():\n    assert mod.f(5) is not None\n    assert mod.f(0) == 0\n")
    loose = _team(claim, snap)._mutant_runs(tmp_path, sys.executable, hunks, {"mod.py": (1, 2, 3, 4)})
    count = lambda rec, word: sum(r["outcome"] == word for r in rec["results"])  # noqa: E731
    assert tight["checked"] and count(tight, "survived") == 0 and count(tight, "caught") >= 3
    assert count(loose, "survived") >= 1
    assert (tmp_path / "mod.py").read_text() == NEW  # the target itself is untouched

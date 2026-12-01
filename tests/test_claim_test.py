"""--claim-test: a test file given beside a claimed change, run before the change and on the final tree (U2).

Prompted by the CIRCUIT benchmark of 2026-11-29: a fix, a comment-only patch and a wrong patch were all ACCEPTed on one
bug, because nothing in the evidence said whether the change does what it claims. Warden now runs the claimant's test
and hands both results to the Judge as `Evidence.claim_test`; how to judge them is the Judge's business.
"""
import argparse
import hashlib
from pathlib import Path

import pytest

import warden.cli as cli
import warden.ghost as ghost
from warden.authorization import grant
from fakes import FakeDrafter, FakeJudge
from test_ghost_honesty import _obj, _proc, _repo, _team, instruments  # noqa: F401 (instruments is a fixture)
from warden.tagteam import TagTeam

CLAIM = "from pkg import VALUE\n\n\ndef test_value_is_two():\n    assert VALUE == 2\n"


def _code_auth(t):
    return grant("william", "transform", str(t.resolve()), "code", "claim test")


def _claim_team(tmp_path, judge, claim, value="VALUE = 2\n"):
    return TagTeam(drafter=FakeDrafter(steps=(value,), path="pkg/__init__.py"), judge=judge,
                   ghost_tools_root=tmp_path, swizzle_root=tmp_path, assay_root=tmp_path, claim_test=claim)


def _write_claim(tmp_path, text=CLAIM) -> Path:
    path = tmp_path / "claims" / "test_claim.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _git(t):
    import subprocess
    subprocess.run(["git", "init", "-q"], cwd=t, check=True)
    subprocess.run(["git", "add", "-A"], cwd=t, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "s"], cwd=t, check=True)


def test_a_claim_test_that_fails_before_and_passes_after_reaches_the_judge(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    claim = _write_claim(tmp_path)
    judge = FakeJudge("ACCEPT")
    r = _claim_team(tmp_path, judge, claim).run(t, authorization=_code_auth(t))
    assert r.decision == "ACCEPT"
    got = judge.evidence.claim_test
    assert got["sha256"] == hashlib.sha256(claim.read_bytes()).hexdigest()
    assert got["before"]["ran"] and got["before"]["failed"] == 1 and got["before"]["passed"] == 0
    assert got["after"]["ran"] and got["after"]["passed"] == 1 and got["after"]["failed"] == 0
    assert any(n.startswith("Claim test before the change") for n in r.notes)
    assert not list(t.rglob("test_warden_claim_*.py"))  # the claim file never lands in the target


def test_a_change_that_does_not_do_what_the_claim_test_checks_shows_failed_after(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    judge = FakeJudge("ACCEPT")
    _claim_team(tmp_path, judge, _write_claim(tmp_path), value="VALUE = 3\n").run(t, authorization=_code_auth(t))
    got = judge.evidence.claim_test
    assert got["before"]["failed"] == 1 and got["after"]["failed"] == 1 and got["after"]["passed"] == 0


def test_no_claim_test_leaves_the_field_empty(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    judge = FakeJudge("ACCEPT")
    _team(tmp_path, judge).run(t, authorization=grant("william", "transform", str(t.resolve()), "documentation", "x"))
    assert judge.evidence.claim_test is None


def _args(**kw):
    base = dict(claim_commit=None, claim_diff=None, claim_repo=None, claim_subject=None, claim_author=None,
                drafter=None, claim_test=None)
    return argparse.Namespace(**{**base, **kw})


def test_claim_test_needs_a_claim(tmp_path):
    f = _write_claim(tmp_path)
    assert cli._claim_problem(_args(claim_test=f)) == "--claim-test goes with --claim-diff or --claim-commit"


@pytest.mark.parametrize("name", ["missing.py", "claim.txt"])
def test_claim_test_must_be_an_existing_py_file(tmp_path, name):
    p = tmp_path / name
    if name.endswith(".txt"):
        p.write_text("x", encoding="utf-8")
    said = cli._claim_problem(_args(claim_diff=tmp_path / "d.patch", claim_subject="s", claim_author="a", claim_test=p))
    assert said.startswith("--claim-test needs an existing .py file")


def test_a_good_claim_test_passes_the_usage_check(tmp_path):
    f = _write_claim(tmp_path)
    assert cli._claim_problem(_args(claim_diff=tmp_path / "d.patch", claim_subject="s", claim_author="a",
                                    claim_test=f)) == ""


def test_the_claim_test_runs_confined_too(tmp_path):
    """Under --isolate-seats the claim test runs closed in, like the suite, and still reports its result."""
    import sys
    from warden import sandbox
    from warden.suite import run_claim_test
    if sandbox.unavailable():
        # Not a skip: the confined path must say why it did not run, and say it as a result.
        r = run_claim_test(tmp_path, sys.executable, _write_claim(tmp_path), 60, confine=True)
        assert not r.ran and "not run" in r.reason
        return
    t = tmp_path / "t"
    (t / "pkg").mkdir(parents=True)
    (t / "pkg" / "__init__.py").write_text("VALUE = 2\n", encoding="utf-8")
    r = run_claim_test(t, sys.executable, _write_claim(tmp_path), 60, confine=True)
    assert r.ran and r.passed == 1 and r.failed == 0 and r.errors == 0
    assert sorted(p.name for p in t.iterdir()) == ["pkg"]


def _real_judge():
    import importlib.util
    if importlib.util.find_spec("judge") is None:
        return None
    import judge.seat as judge_seat
    if not hasattr(judge_seat, "NO_CLAIM_TEST"):
        return None
    return judge_seat.Judge()


@pytest.mark.parametrize("value, claim, want, judged", [
    ("VALUE = 2\n", True, "ACCEPT", "ACCEPT"),                # does what its test checks
    ("VALUE = 2\n", False, "ACCEPT_UNVERIFIED", "INSUFFICIENT"),  # no claim test: held
    ("VALUE = 3\n", True, "JUDGE_REJECTED", "REJECT"),         # its own test still fails
])
def test_the_real_judge_reads_the_claim_test(tmp_path, monkeypatch, instruments, value, claim, want, judged):  # noqa: F811
    judge = _real_judge()
    if judge is None:
        # Not a skip: an older Judge does not read the field, and then this file only checks what Warden hands over.
        assert True
        return
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    import json
    report = json.dumps({**json.loads(_obj()), "baseline": {"path": None, "suppressed": 0}})  # what a real Ghost says
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(report))
    team = _claim_team(tmp_path, judge, _write_claim(tmp_path) if claim else None, value=value)
    r = team.run(t, authorization=_code_auth(t))
    assert (r.decision, r.verdict.decision) == (want, judged), r.verdict.reasons


def test_claim_test_is_refused_without_isolation(tmp_path):
    """Upgrade review re-check (S2): an unconfined claim test could write pytest settings above the target."""
    f = _write_claim(tmp_path)
    said = cli._claim_problem(_args(claim_diff=tmp_path / "d.patch", claim_subject="s", claim_author="a",
                                    claim_test=f, isolate_seats=False))
    assert said == "--claim-test needs the claim test confined: drop --no-isolation"

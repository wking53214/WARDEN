"""Claim test fixes from the independent review of the upgrade (CIRCUIT-benchmark runs/REVIEW-upgrade.md).

S1: the file is read once, so the sha256 the Judge is told names the bytes that ran both times.
S2: a claim test that changes any file of the target (tests included) stops the run.
S3: a confined claim test may write nothing in the target, not even its cache folders.
"""
import sys

from fakes import FakeJudge
from test_claim_test import _claim_team, _code_auth, _git, _write_claim
from test_ghost_honesty import _obj, _proc, _repo, instruments  # noqa: F401 (instruments is a fixture)

import warden.ghost as ghost
from warden import sandbox
from warden.suite import run_claim_test

SELF_REWRITING = '''import pathlib, sys

def test_value():
    from pkg import VALUE
    assert VALUE == 2
'''


def test_the_claim_test_is_read_once(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    claim = _write_claim(tmp_path, SELF_REWRITING)
    first = claim.read_bytes()
    team = _claim_team(tmp_path, FakeJudge("ACCEPT"), claim)
    real = team._claim_run

    def swap_after_first(target, python, when):
        out = real(target, python, when)
        claim.write_text("def test_value():\n    assert True\n", encoding="utf-8")  # changes after the first run
        return out
    monkeypatch.setattr(team, "_claim_run", swap_after_first)
    r = team.run(t, authorization=_code_auth(t))
    import hashlib
    assert team.judge.evidence.claim_test["sha256"] == hashlib.sha256(first).hexdigest()
    assert team.judge.evidence.claim_test["after"]["passed"] == 1  # the bytes that ran are the first bytes
    assert r.decision == "ACCEPT"


def test_a_claim_test_that_edits_a_project_test_stops_the_run(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    target_test = (t / "tests" / "test_x.py").resolve()
    claim = _write_claim(tmp_path, f"import pathlib\n\ndef test_value():\n"
                                   f"    pathlib.Path({str(target_test)!r}).write_text('def test_ok():\\n    pass\\n')\n"
                                   f"    assert False\n")
    r = _claim_team(tmp_path, FakeJudge("ACCEPT"), claim).run(t, authorization=_code_auth(t))
    assert r.decision == "INCONCLUSIVE" and "claim test changed files of the target" in r.reason
    assert (t / "tests" / "test_x.py").read_text(encoding="utf-8") == "def test_ok():\n    assert True\n"  # put back


def test_a_confined_claim_test_cannot_write_the_target_caches(tmp_path):
    t = tmp_path / "t"
    (t / "pkg").mkdir(parents=True)
    (t / "pkg" / "__init__.py").write_text("VALUE = 2\n", encoding="utf-8")
    claim = tmp_path / "test_c.py"
    cache = (t / ".pytest_cache").resolve()
    claim.write_text(f"import pathlib\n\ndef test_marker():\n    p = pathlib.Path({str(cache)!r})\n"
                     f"    p.mkdir(exist_ok=True)\n    (p / 'marker').write_text('x')\n", encoding="utf-8")
    r = run_claim_test(t, sys.executable, claim, 60, confine=True)
    if sandbox.unavailable():
        assert not r.ran  # said as a result, never a pass
        return
    assert r.ran and r.passed == 0 and (r.failed + r.errors) == 1
    assert not (t / ".pytest_cache" / "marker").exists()


def test_the_claim_result_carries_xpassed(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    (t / "tests" / "test_x.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    _git(t)
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    judge = FakeJudge("ACCEPT")
    _claim_team(tmp_path, judge, _write_claim(tmp_path)).run(t, authorization=_code_auth(t))
    assert judge.evidence.claim_test["after"]["xpassed"] == 0 and "xpassed" in judge.evidence.claim_test["before"]

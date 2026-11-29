"""The run record names the Ghost checks that were declined, once per run (CIRCUIT benchmark, 2026-11-29).

Declined checks (switched off by Warden, or opt-in and not requested) never reach `unmeasured`, by design. Before this
note an ACCEPT read as if Ghost had looked at everything; the benchmark's independent review found that the ACCEPT
records it read had seven declined Ghost checks that the outcome did not mention. The decision is unchanged.
"""
from test_ghost_honesty import _auth, _obj, _proc, _repo, _team, instruments  # noqa: F401 (instruments is a fixture)

import warden.ghost as ghost
from fakes import FakeJudge

PREFIX = "Ghost declined these of its own checks"


def test_an_accept_record_names_the_declined_checks_once(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj()))
    r = _team(tmp_path, FakeJudge("ACCEPT")).run(t, authorization=_auth(t))
    assert r.decision == "ACCEPT"
    said = [n for n in r.notes if n.startswith(PREFIX)]
    assert len(said) == 1
    for check in r.ghost_scan["declined"]:
        assert check in said[0]
    assert "not counted as unmeasured" in said[0]


def test_no_declined_checks_no_note(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    monkeypatch.setattr(ghost, "run_instrument", lambda *a, **kw: _proc(_obj(rows=[])))
    r = _team(tmp_path, FakeJudge("ACCEPT")).run(t, authorization=_auth(t))
    assert r.ghost_scan["declined"] == []
    assert not [n for n in r.notes if n.startswith(PREFIX)]

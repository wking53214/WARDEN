"""--ghost-external: packages the operator declares third-party, passed to Ghost as --external (U5).

From the CIRCUIT benchmark of 2026-11-29: Ghost's boundary gap (a guarded import of a package the repository does not
ship) held every change on real libraries. Ghost 1.11.0 lets the caller declare such packages third-party; Warden passes
the operator's list through and names it in the run's notes. Nothing is declared unless the operator says so.
"""
import argparse

import pytest

import warden.cli as cli
import warden.ghost as ghost
from fakes import FakeJudge
from test_ghost_honesty import _auth, _obj, _proc, _repo, instruments  # noqa: F401 (instruments is a fixture)
from warden.tagteam import TagTeam


def _capture(monkeypatch):
    seen = []

    def fake(cmd, *a, **kw):
        seen.append(list(cmd))
        return _proc(_obj())
    monkeypatch.setattr(ghost, "run_instrument", fake)
    return seen


def _team(tmp_path, **kw):
    from fakes import FakeDrafter
    return TagTeam(drafter=FakeDrafter(steps=("new\n",)), judge=FakeJudge("ACCEPT"), ghost_tools_root=tmp_path,
                   swizzle_root=tmp_path, assay_root=tmp_path, **kw)


def test_declared_packages_reach_ghost_and_the_notes(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    seen = _capture(monkeypatch)
    r = _team(tmp_path, ghost_external=("pandas", "keras")).run(t, authorization=_auth(t))
    scans = [c for c in seen if "ghost_buster.cli" in c]
    assert scans and all(c[c.index("--external") + 1] == "pandas" for c in scans)
    assert all(c.count("--external") == 2 and "keras" in c for c in scans)
    assert any("third-party" in n and "pandas, keras" in n for n in r.notes)


def test_nothing_is_declared_by_default(tmp_path, monkeypatch, instruments):  # noqa: F811
    t = _repo(tmp_path / "t")
    seen = _capture(monkeypatch)
    r = _team(tmp_path).run(t, authorization=_auth(t))
    assert all("--external" not in c for c in seen)
    assert not any("third-party" in n for n in r.notes)


def _args(**kw):
    base = dict(claim_commit=None, claim_diff=None, claim_repo=None, claim_subject=None, claim_author=None,
                drafter=None, claim_test=None, ghost_external=[])
    return argparse.Namespace(**{**base, **kw})


@pytest.mark.parametrize("name", ["pandas.core", "-rf", "a b", ""])
def test_only_a_top_level_name_is_taken(name):
    assert cli._claim_problem(_args(ghost_external=[name])).startswith("--ghost-external takes a top-level package")


def test_a_plain_name_passes_the_check():
    assert cli._claim_problem(_args(ghost_external=["pandas", "_x1"])) == ""

"""--approve-skips: skipped tests a named person approved in advance (the owner's ruling of 2027-01-02).

The approval is read from a file outside the target before anything runs, handed to the Judge as
Evidence.approved_skips (CNS 5.1.0), and its test files are passed to Ghost as --declared-skip. Nothing is approved
unless the operator says so.
"""
import dataclasses
import hashlib

import pytest

import warden.approved_skips as approved
import warden.cli as cli
from fakes import FakeDrafter, FakeJudge
from test_ghost_external import _capture
from test_ghost_honesty import _auth, _repo, instruments  # noqa: F401 (instruments is a fixture)
from warden.roles import Evidence
from warden.tagteam import TagTeam

HAS_FIELD = "approved_skips" in {f.name for f in dataclasses.fields(Evidence)}
IDS = ("tests/test_a.py::test_one", "tests/test_a.py::TestB::test_two[x y]", "tests/test_c.py [collect]")


TEXT = "# why: no service here\n\n" + "\n".join(IDS) + "\n"


def _file(tmp_path, text=TEXT):
    f = tmp_path / "approved.txt"
    f.write_text(text, encoding="utf-8")
    return f


def _target(tmp_path):
    (tmp_path / "t").mkdir()
    return tmp_path / "t"


def test_the_file_is_read_whole_with_who_approved_it(tmp_path):
    f = _file(tmp_path)
    got = approved.read(f, _target(tmp_path), " William ")
    assert got == {"by": "William", "tests": IDS, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}


def test_a_file_inside_the_target_is_refused(tmp_path):
    t = _target(tmp_path)
    (t / "approved.txt").write_text(IDS[0], encoding="utf-8")
    with pytest.raises(approved.ApprovalError, match="inside the target"):
        approved.read(t / "approved.txt", t, "William")


def test_a_link_from_outside_to_a_file_inside_the_target_is_refused(tmp_path):
    t = _target(tmp_path)
    (t / "approved.txt").write_text(IDS[0], encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(t / "approved.txt")
    with pytest.raises(approved.ApprovalError, match="inside the target"):
        approved.read(tmp_path / "link.txt", t, "William")


@pytest.mark.parametrize("text", ["", "# only a comment\n\n"])
def test_a_file_that_names_no_test_is_refused(tmp_path, text):
    with pytest.raises(approved.ApprovalError, match="names no test"):
        approved.read(_file(tmp_path, text), _target(tmp_path), "William")


def test_an_approval_needs_a_person_and_a_file(tmp_path):
    t = _target(tmp_path)
    with pytest.raises(approved.ApprovalError, match="--authorize"):
        approved.read(_file(tmp_path), t, "  ")
    with pytest.raises(approved.ApprovalError, match="existing file"):
        approved.read(tmp_path / "none.txt", t, "William")


def test_the_test_files_are_taken_from_the_ids():
    assert approved.files(IDS) == ("tests/test_a.py", "tests/test_c.py")
    assert approved.files(("src/lib.rs::t",)) == ()


def _run(tmp_path, monkeypatch, **kw):
    t = _repo(tmp_path / "t")
    seen = _capture(monkeypatch)
    judge = FakeJudge("ACCEPT")
    team = TagTeam(drafter=FakeDrafter(steps=("new\n",)), judge=judge, ghost_tools_root=tmp_path,
                   swizzle_root=tmp_path, assay_root=tmp_path, **kw)
    told = []
    decide = judge.decide
    judge.decide = lambda evidence: (told.append(evidence), decide(evidence))[1]
    result = team.run(t, authorization=_auth(t))
    return result, [c for c in seen if "ghost_buster.cli" in c], told


def test_an_approval_reaches_the_judge_ghost_and_the_notes(tmp_path, monkeypatch, instruments):  # noqa: F811
    skips = {"by": "William", "tests": IDS, "sha256": "ab" * 32}
    result, scans, told = _run(tmp_path, monkeypatch, approved_skips=skips)
    assert scans and all(c.count("--declared-skip") == 2 and "tests/test_a.py" in c for c in scans)
    assert any("William approved 3 skipped test(s)" in n for n in result.notes)
    assert told
    if HAS_FIELD:
        assert told[-1].approved_skips == skips
    else:
        assert any("has no Evidence.approved_skips field" in n for n in result.notes)


def test_nothing_is_approved_by_default(tmp_path, monkeypatch, instruments):  # noqa: F811
    result, scans, told = _run(tmp_path, monkeypatch)
    assert scans and all("--declared-skip" not in c for c in scans)
    assert told and getattr(told[-1], "approved_skips", None) is None
    assert not any("approved" in n and "skipped" in n for n in result.notes)


def _command(target, *more):
    return ["tagteam", str(target), "--authorize", "William", "--reason", "r", *more]


def test_the_command_hands_the_file_to_the_run(tmp_path, monkeypatch, capsys):
    t = _repo(tmp_path / "t")
    f = _file(tmp_path)
    seen = {}

    class Stop(Exception):
        pass

    def fake_team(**kw):
        seen.update(kw)
        raise Stop

    monkeypatch.setattr(cli, "TagTeam", fake_team)
    cli.main(_command(t, "--approve-skips", str(f)))  # main turns the stop into its own error result
    assert seen["approved_skips"] == {"by": "William", "tests": IDS, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}


def test_the_command_refuses_an_approval_file_inside_the_target(tmp_path, capsys):
    t = _repo(tmp_path / "t")
    (t / "approved.txt").write_text(IDS[0], encoding="utf-8")
    assert cli.main(_command(t, "--approve-skips", str(t / "approved.txt"))) == 2
    out = capsys.readouterr().out
    assert "USAGE_ERROR" in out and "inside the target" in out


def test_the_command_refuses_an_approval_with_nobody_named(tmp_path, capsys):
    t = _repo(tmp_path / "t")
    assert cli.main(["tagteam", str(t), "--approve-skips", str(_file(tmp_path))]) == 2
    assert "--authorize" in capsys.readouterr().out


def test_a_file_on_its_own_line_is_passed_to_ghost_but_names_no_test(tmp_path, monkeypatch, instruments):  # noqa: F811
    skips = {"by": "William", "tests": ("tests/test_cli.py",), "sha256": "ab" * 32}
    assert approved.files(skips["tests"]) == ("tests/test_cli.py",)
    _, scans, _ = _run(tmp_path, monkeypatch, approved_skips=skips)
    assert scans and all(c[c.index("--declared-skip") + 1] == "tests/test_cli.py" for c in scans)

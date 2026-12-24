"""Fixes from the independent review of the claim-test hardening (CIRCUIT-benchmark runs/REVIEW-claim-hardening.md)."""
import sys
from pathlib import Path

from warden.claimlines import changed_hunks, coverage_record, mutants, revert_variants
from warden.guard import Snapshot
from warden.suite import run_claim_test
from warden.tagteam import TagTeam

OLD = "def f(x):\n    if x > 1:\n        return 'a'\n    return 'b'\n"
NEW = "def f(x):\n    if x > 1:\n        return 'c'\n    return 'b'\n"


def _changed(tmp_path: Path, old: bytes | str = OLD, new: bytes | str = NEW, name: str = "mod.py"):
    def put(data):
        (tmp_path / name).write_bytes(data if isinstance(data, bytes) else data.encode())
    put(old)
    snap = Snapshot(tmp_path)
    put(new)
    return snap


def _claim(tmp_path: Path, body: str) -> Path:
    claim = tmp_path.parent / f"{tmp_path.name}_claim.py"
    claim.write_text(body)
    return claim


def _team(claim: Path, start: Snapshot):
    team = TagTeam.__new__(TagTeam)
    team.claim_test, team._start, team.suite_timeout, team.confine_suite = claim, start, 120.0, False
    team._claim_bytes, team._notes = claim.read_bytes(), []
    return team


def test_h1_a_claim_test_cannot_switch_the_tracer_off_through_the_environment(tmp_path):
    snap = _changed(tmp_path)
    hunks = changed_hunks(snap.files, tmp_path)
    claim = _claim(tmp_path, "import os, mod\ndef test_a():\n    os.environ.pop('WARDEN_COVER_REPORT', None)\n"
                             "    os.environ.pop('WARDEN_COVER_FILES', None)\n    assert mod.f(5) == 'c'\n")
    run = run_claim_test(tmp_path, sys.executable, claim, 120.0, cover_files=list(hunks))
    assert run.passed == 1 and run.executed and run.executed["mod.py"]


def test_h1_a_missing_line_record_is_unreadable_not_just_unchecked():
    rec = coverage_record({"a.py": [[1]]}, None)
    assert rec["checked"] is False and rec["unreadable"] is True


def test_h5_files_in_a_skipped_folder_are_not_changes(tmp_path):
    snap = _changed(tmp_path)
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "dep.py").write_text("x = 1\n")
    assert set(changed_hunks(snap.files, tmp_path)) == {"mod.py"}
    assert [r for r, _, _ in revert_variants(snap.files, tmp_path)] == ["mod.py"]


def test_m1_docstring_only_edits_are_not_changed_lines(tmp_path):
    snap = _changed(tmp_path, "def f(x):\n    return x\n", '"""A module."""\n\n\ndef f(x):\n    """Doc."""\n    return x\n')
    assert changed_hunks(snap.files, tmp_path) == {}


def test_m1_dropping_a_print_or_log_call_is_not_a_wrong_variant(tmp_path):
    snap = _changed(tmp_path, "def f(x):\n    return x\n",
                    "def f(x):\n    print('hi')\n    logger.info('ok')\n    return x\n")
    hunks = changed_hunks(snap.files, tmp_path)
    made, _ = mutants(tmp_path, hunks, {"mod.py": (1, 2, 3, 4)})
    assert "statement dropped" not in {k for _, _, k, _ in made}


def test_m4_line_numbers_match_the_compiler_with_a_form_feed(tmp_path):
    old = "# a\x0c b\ndef f(x):\n    return 1\n"
    new = "# a\x0c b\ndef f(x):\n    return 2\n"
    snap = _changed(tmp_path, old, new)
    assert changed_hunks(snap.files, tmp_path) == {"mod.py": [[3]]}


def test_m4_crlf_files_and_a_bom_are_read(tmp_path):
    old = b"\xef\xbb\xbfdef f(x):\r\n    return 1\r\n"
    new = b"\xef\xbb\xbfdef f(x):\r\n    return 2\r\n"
    snap = _changed(tmp_path, old, new)
    assert changed_hunks(snap.files, tmp_path) == {"mod.py": [[2]]}


def test_m4_a_file_that_cannot_be_read_is_named_in_the_record(tmp_path):
    snap = _changed(tmp_path, b"# coding: latin-1\nx = 1\n", b"# coding: latin-1\nx = 2\n")
    skipped: list[str] = []
    assert changed_hunks(snap.files, tmp_path, skipped) == {}
    assert skipped == ["mod.py"]
    assert coverage_record({"a.py": [[1]]}, {"a.py": (1,)}, skipped)["skipped"] == 1


def test_h4_a_src_layout_is_on_the_path_without_an_install(tmp_path):
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "__init__.py").write_text("def f():\n    return 1\n")
    claim = _claim(tmp_path, "import pkg\ndef test_a():\n    assert pkg.f() == 1\n")
    run = run_claim_test(tmp_path, sys.executable, claim, 120.0)
    assert run.ran and run.passed == 1 and not run.errors


def test_h4_an_error_with_nothing_failed_is_unknown_not_caught(tmp_path):
    snap = _changed(tmp_path)
    claim = _claim(tmp_path, "import not_a_module_anywhere\ndef test_a():\n    pass\n")
    assert _team(claim, snap)._revert_one(tmp_path, sys.executable, "mod.py", OLD) == "unknown"


def test_h2_the_copy_has_the_targets_folder_name_and_a_neutral_parent(tmp_path):
    snap = _changed(tmp_path)
    claim = _claim(tmp_path, "import os, mod\ndef test_a():\n    here = os.getcwd()\n"
                             f"    assert os.path.basename(here) == {tmp_path.name!r}\n"
                             "    assert 'warden' not in here\n    assert mod.f(5) in ('a', 'c')\n")
    assert _team(claim, snap)._revert_one(tmp_path, sys.executable, "mod.py", OLD) == "survived"

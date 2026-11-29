"""The claim test keeps the target's pytest `pythonpath` setting (held-out re-test, 2026-11-29).

Run from a private folder with empty settings, a claim test could not import the code of a project that keeps it under
src/ and says `pythonpath = src`: it errored before and after every change, and the Judge read that as the change not
working. Now the target's `pythonpath` entries (from the first settings file pytest would use, folders inside the target
only) go into the claim test's own settings; nothing else of the target's settings applies.
"""
import sys

import pytest

from warden.suite import run_claim_test, target_pythonpath

CLAIM = "from pkg import VALUE\n\n\ndef test_value():\n    assert VALUE == 2\n"


def _src_project(root, config_name, config_text):
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "src" / "pkg" / "__init__.py").write_text("VALUE = 2\n", encoding="utf-8")
    (root / config_name).write_text(config_text, encoding="utf-8")
    return root


@pytest.mark.parametrize("name, text", [
    ("pytest.ini", "[pytest]\npythonpath = src\n"),
    ("pyproject.toml", '[tool.pytest.ini_options]\npythonpath = ["src"]\n'),
    ("setup.cfg", "[tool:pytest]\npythonpath = src\n"),
    ("tox.ini", "[pytest]\npythonpath = src\n"),
])
def test_a_src_layout_claim_test_imports_the_code(tmp_path, name, text):
    t = _src_project(tmp_path / "t", name, text)
    claim = tmp_path / "test_claim.py"
    claim.write_text(CLAIM, encoding="utf-8")
    assert target_pythonpath(t) == [str((t / "src").resolve())]
    r = run_claim_test(t, sys.executable, claim, 60)
    assert r.ran and r.passed == 1 and r.errors == 0, r.reason


def test_the_first_settings_file_pytest_would_use_wins(tmp_path):
    t = _src_project(tmp_path / "t", "pytest.ini", "[pytest]\n")
    (t / "setup.cfg").write_text("[tool:pytest]\npythonpath = src\n", encoding="utf-8")
    assert target_pythonpath(t) == []  # pytest.ini is the settings file, and it names no pythonpath


@pytest.mark.parametrize("entry", ["..", "/", "missing", "../elsewhere"])
def test_an_entry_outside_the_target_or_missing_is_left_out(tmp_path, entry):
    (tmp_path / "elsewhere").mkdir()
    t = _src_project(tmp_path / "t", "pytest.ini", f"[pytest]\npythonpath = {entry}\n")
    assert target_pythonpath(t) == []


def test_unreadable_settings_give_nothing(tmp_path):
    t = _src_project(tmp_path / "t", "pyproject.toml", "this is [not toml\n")
    assert target_pythonpath(t) == []

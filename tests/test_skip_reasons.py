"""The pytest runner gives pytest's own message for each skipped test (U3; the Judge reads it from 0.25.0).

From the CIRCUIT benchmark of 2026-11-29: skips caused by a missing optional package held every change on tqdm. With
each skip's message the Judge can tell `pytest.importorskip` for a missing package from any other skip.
"""
import sys

from warden.suite import run_suite


def test_each_skip_carries_its_message(tmp_path):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_opt.py").write_text('import pytest\npytest.importorskip("no_such_mod_x")\n\ndef test_a():\n    pass\n',
                                       encoding="utf-8")
    (tests / "test_other.py").write_text('import pytest\n\n@pytest.mark.skip(reason="slow")\ndef test_b():\n    pass\n\n'
                                         '@pytest.mark.xfail(reason="known")\ndef test_x():\n    assert False\n\n'
                                         "def test_c():\n    pass\n", encoding="utf-8")
    r = run_suite(tmp_path, sys.executable, 120)
    assert r.ran and r.passed == 1 and r.skipped == 2 and r.xfailed == 1
    got = dict(r.skip_reasons)
    assert set(got) == {"tests/test_opt.py [collect]", "tests/test_other.py::test_b"}
    assert "could not import 'no_such_mod_x'" in got["tests/test_opt.py [collect]"]
    assert got["tests/test_other.py::test_b"] == "Skipped: slow"
    skipped = {t for t, w in r.test_outcomes if w == "skipped"}
    assert skipped == set(got)  # the same ids as the outcomes; an xfail is not a skip

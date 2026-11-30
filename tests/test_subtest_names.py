"""Each unittest subTest gets its own name in `test_outcomes` (held-out re-test, 2026-11-29).

pytest reports every subtest under its parent's id, and Warden's plugin gives no names at all once an id repeats, so on
projects with subtests the Judge could not compare the tests by name (and the 0.24.0 doctest exception never applied).
A subtest is now named `<parent id> [subtest <message and parameters>]`, with a running number only when a label repeats.
"""
import sys

from warden.suite import run_suite

SRC = '''import unittest


class T(unittest.TestCase):
    def test_a(self):
        for i in range(3):
            with self.subTest(i=i):
                self.assertTrue(i >= 0)

    def test_b(self):
        with self.subTest("named"):
            self.assertEqual(1, 2)

    def test_c(self):
        for _ in range(2):
            with self.subTest("same"):
                pass
'''


def test_subtests_are_named_and_agree_with_the_counts(tmp_path):
    (tmp_path / "test_s.py").write_text(SRC, encoding="utf-8")
    r = run_suite(tmp_path, sys.executable, 120)
    got = dict(r.test_outcomes)
    assert got["test_s.py::T::test_a [subtest i=0]"] == "passed"
    assert got["test_s.py::T::test_a [subtest i=2]"] == "passed"
    assert got["test_s.py::T::test_b [subtest named]"] == "failed"
    assert got["test_s.py::T::test_c [subtest same]"] == "passed"
    assert got["test_s.py::T::test_c [subtest same #2]"] == "passed"
    assert sum(w == "passed" for w in got.values()) == r.passed
    assert sum(w == "failed" for w in got.values()) == r.failed == 1


def test_the_same_suite_gets_the_same_names_twice(tmp_path):
    (tmp_path / "test_s.py").write_text(SRC, encoding="utf-8")
    assert run_suite(tmp_path, sys.executable, 120).test_outcomes == run_suite(tmp_path, sys.executable, 120).test_outcomes


def test_a_parameter_whose_repr_holds_an_address_gets_the_same_name_every_run(tmp_path):
    """From the held-out re-run: a subtest parameter that is a function had its memory address in the name, so the
    same subtest looked removed and re-added between the starting and final runs."""
    (tmp_path / "test_f.py").write_text(
        "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_f(self):\n"
        "        for f in (lambda: 1, lambda: 2):\n            with self.subTest(factory=f):\n"
        "                self.assertTrue(f())\n", encoding="utf-8")
    first = run_suite(tmp_path, sys.executable, 120).test_outcomes
    second = run_suite(tmp_path, sys.executable, 120).test_outcomes
    assert first == second
    names = [t for t, _ in first if "[subtest" in t]
    assert len(names) == 2 and all("0x?" in n for n in names) and sum(n.endswith(" #2]") for n in names) == 1

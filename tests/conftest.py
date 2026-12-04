"""Run policy for this suite: with WARDEN_FAIL_ON_SKIP=1, a skipped test fails the run.

A skip is a check that did not run. A few tests skip when something they exercise is absent (the real Judge, an
ASSAY checkout for the live registry read, `cargo`); on a developer's machine that is a convenience, but in CI it
would let a broken integration go unseen. CI sets WARDEN_FAIL_ON_SKIP=1 and installs what those tests need, so
any skip there turns the run red and says which test and why. Without the variable nothing changes.
"""

from __future__ import annotations

import os

import pytest

_skipped: list[tuple[str, str]] = []


def _enforced() -> bool:
    return os.environ.get("WARDEN_FAIL_ON_SKIP") == "1"


def _note_skip(report) -> None:
    if report.skipped and not hasattr(report, "wasxfail"):
        longrepr = report.longrepr
        reason = longrepr[2] if isinstance(longrepr, tuple) and len(longrepr) == 3 else str(longrepr)
        _skipped.append((report.nodeid, reason.removeprefix("Skipped: ")))


def pytest_runtest_logreport(report):
    _note_skip(report)


def pytest_collectreport(report):
    """A module-level `pytest.importorskip` skips at collection, not at run time."""
    _note_skip(report)


def pytest_terminal_summary(terminalreporter):
    if _enforced() and _skipped:
        terminalreporter.section("skipped tests fail this run (WARDEN_FAIL_ON_SKIP=1)", sep="!", red=True)
        for nodeid, reason in _skipped:
            terminalreporter.write_line(f"{nodeid}: {reason}")


def pytest_sessionfinish(session, exitstatus):
    if _enforced() and _skipped and exitstatus in (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED):
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True)
def _isolation_off_unless_a_test_is_about_it(request, monkeypatch):
    """`warden tagteam` isolates seats and the suite by default (cli.ISOLATE_BY_DEFAULT). Most tests are about
    something else and run seats written inline in the test, so they run with it off. A test that is about the
    default or about isolation says so with the `isolation_default` marker and gets the shipped value."""
    if request.node.get_closest_marker("isolation_default") is None:
        from warden import cli

        monkeypatch.setattr(cli, "ISOLATE_BY_DEFAULT", False)


@pytest.fixture
def confirmed_on_terminal(monkeypatch):
    """Stands in for a person who typed the challenge on a real terminal. Only tests may do this; the real
    `warden.approval.confirm_on_terminal` reads /dev/tty and answers "" when nobody is there."""
    import warden.approval as approval
    monkeypatch.setattr(approval, "confirm_on_terminal", lambda *a, **kw: approval.TERMINAL)


@pytest.fixture
def signed_by_person(monkeypatch):
    """Stands in for a person who signed this exact run with a key on the approver list. Only tests may do this;
    `tests/test_signed_approval.py` runs the real signature check end to end, with real keys."""
    from warden import cli
    from warden.authorization import SIGNATURE
    monkeypatch.setattr(cli, "_verification", lambda *a, **kw: {"verified_by": SIGNATURE, "approver_key": "SHA256:test"})

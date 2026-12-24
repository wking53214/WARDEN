"""Rule 7, the behavior-preservation gate: the target's own suite, before and after.

Elegant.md, Rule 7: "No beautification or fix commit merges without a green
automated suite." Until 2026-10-07 the tag team re-inspected with Ghost Tools
and attacked with the documentation-honesty oracle, and never ran the
target's tests. A transformation could therefore be ACCEPTED while breaking
the code it was beautifying. This module is the missing gate.

THE GATE

  before   the suite must run, collect at least one test, and be green.
           A suite that cannot protect behavior cannot license a change:
           "If the suite cannot protect invariants, add tests before
           changing behavior."
  after    no new failures or errors, and at least as many passes as before.

Anything else and the change is put back. The counts go into the notes so the
record says what was measured, not only the verdict.

WHAT IT RUNS

`python -m pytest -q -p no:cacheprovider` in the target's own directory, with
the target's own configuration. For a Rust project (a Cargo.toml and no Python
test setup) it runs `cargo test` instead; see `_run_cargo`. It only runs after
a human has authorized a write, because running a repository's tests runs that
repository's code.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import platform
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Optional, Sequence
from urllib.parse import urlsplit
from urllib.request import url2pathname
from cns.suite import SuiteRun  # the shared row: cns 2.0.0

from . import sandbox
from .isolation import suite_env
from .textio import clip

logger = logging.getLogger("warden.suite")

#: pytest's exit code when it collected nothing.
_NO_TESTS = 5

DEFAULT_TIMEOUT = 900.0

#: The pytest plugin Warden loads into the target's run. It counts every test outcome as pytest
#: reports it and writes them, with pytest's own exit status, to a file only Warden reads. Text
#: that the target's code prints is never read.
_PLUGIN_SOURCE = '''
import json, os

_COUNTS = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "xfailed": 0, "xpassed": 0}
_STATE = {"collected": 0}
_FAILED = []  # the ids of the first tests that failed or errored, so the record can name them
_OUTCOMES = {}  # every test id and its outcome, so the Judge can compare the tests by name, not only by count
_NAMES = {"ok": True}  # False once an id is reported twice or there are too many: then no names are given at all
_MAX_NAMED = 100000
import re
_ADDRESS = re.compile(r" at 0x[0-9a-fA-F]+")
_SUBTESTS = {}  # how many subtest reports each (test id, label) has had, so each subtest gets its own stable name


def _subtest_id(report):
    """A unittest subTest (or pytest-subtests) report shares its parent's id; give it its own: the parent's id, the
    subtest's message and parameters, and a running number only when the same label repeats."""
    ctx = getattr(report, "context", None)
    if ctx is None or not hasattr(ctx, "kwargs"):
        return report.nodeid
    msg = getattr(ctx, "msg", None)
    params = ", ".join(f"{k}={v}" for k, v in sorted((getattr(ctx, "kwargs", None) or {}).items()))
    label = " ".join(x for x in (str(msg) if msg is not None else "", params) if x)
    # An object's default repr carries its memory address (`<function f at 0x7f...>`), which differs on every run;
    # without this the same subtest gets a new name each run and reads as a test removed and another added.
    label = _ADDRESS.sub(" at 0x?", label)
    key = (str(report.nodeid), label)
    _SUBTESTS[key] = _SUBTESTS.get(key, 0) + 1
    seen = _SUBTESTS[key]
    return f"{report.nodeid} [subtest {label}{'' if seen == 1 else f' #{seen}'}]"


_SKIPS = {}  # every skipped test id (as named in _OUTCOMES) and pytest's own skip message, so the Judge can tell why


def _skip(nodeid, report):
    longrepr = getattr(report, "longrepr", None)
    text = longrepr[2] if isinstance(longrepr, tuple) and len(longrepr) == 3 else str(longrepr or "")
    _SKIPS[str(nodeid)] = " ".join(str(text).split())[:200]


def _name(nodeid, outcome):
    if not _NAMES["ok"]:
        return
    key = str(nodeid)
    if key in _OUTCOMES or len(_OUTCOMES) >= _MAX_NAMED:
        _NAMES["ok"] = False
        _OUTCOMES.clear()
        return
    _OUTCOMES[key] = outcome


def _note_failed(report):
    if len(_FAILED) < 10:
        _FAILED.append(str(report.nodeid))


def pytest_collection_finish(session):
    _STATE["collected"] = len(session.items)


def pytest_collectreport(report):
    if report.failed:
        _COUNTS["errors"] += 1
        _name(report.nodeid + " [collect]", "error")
    elif report.skipped:
        _COUNTS["skipped"] += 1
        _name(report.nodeid + " [collect]", "skipped")
        _skip(report.nodeid + " [collect]", report)


def pytest_runtest_logreport(report):
    wasxfail = hasattr(report, "wasxfail")
    if report.when == "call":
        tid = _subtest_id(report)
        if report.passed:
            word = "xpassed" if wasxfail else "passed"
            _COUNTS[word] += 1
            _name(tid, word)
        elif report.failed:
            _COUNTS["failed"] += 1
            _note_failed(report)
            _name(tid, "failed")
        elif report.skipped:
            word = "xfailed" if wasxfail else "skipped"
            _COUNTS[word] += 1
            _name(tid, word)
            if not wasxfail:
                _skip(tid, report)
    elif report.when == "setup":
        if report.failed:
            _COUNTS["errors"] += 1
            _note_failed(report)
            _name(report.nodeid, "error")
        elif report.skipped:
            _COUNTS["skipped"] += 1
            _name(report.nodeid, "skipped")
            _skip(report.nodeid, report)
    elif report.when == "teardown" and report.failed:
        _COUNTS["errors"] += 1
        _note_failed(report)
        _name(report.nodeid + " [teardown]", "error")


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("WARDEN_SUITE_REPORT")
    if not path:
        return
    body = {"nonce": os.environ.get("WARDEN_SUITE_NONCE"), "exitstatus": int(exitstatus),
            "collected": _STATE["collected"], "failed_ids": _FAILED, **_COUNTS,
            "test_outcomes": sorted(_OUTCOMES.items()) if _NAMES["ok"] else None,
            "skip_reasons": sorted(_SKIPS.items()) if _NAMES["ok"] else None}
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(body, handle)
    os.replace(tmp, path)
'''


#: A second plugin, loaded only for a claim test run that is asked which lines of named files it ran (A1, the claim
#: test must run the changed lines). It watches line events of the named files only and writes them to its own file.
_COVER_SOURCE = '''
import json, os, sys, threading

_FILES = {}
_HIT = {}
_CAP = 200000
# Everything the plugin needs is read once, when it is imported and before any test code runs, and the variables are
# removed from the environment, so a claim test cannot switch the tracer off by changing them (review H1).
_REPORT = os.environ.pop("WARDEN_COVER_REPORT", None)
_NONCE = os.environ.get("WARDEN_SUITE_NONCE")
_ROOT = os.environ.pop("WARDEN_COVER_ROOT", None)
_WANTED = os.environ.pop("WARDEN_COVER_FILES", None)


def _local(frame, event, arg):
    if event == "line":
        lines = _HIT.get(frame.f_code.co_filename)
        if lines is not None and len(lines) < _CAP:
            lines.add(frame.f_lineno)
    return _local


def _trace(frame, event, arg):
    name = frame.f_code.co_filename
    if name in _FILES:
        _HIT.setdefault(name, set())
        _HIT[name].add(frame.f_lineno)
        return _local
    return None


def _start():
    try:
        wanted = json.loads(_WANTED or "[]")
    except ValueError:
        wanted = []
    for rel in wanted:
        real = os.path.realpath(os.path.join(_ROOT, rel))
        _FILES[real] = rel
        _FILES[os.path.join(_ROOT, rel)] = rel
    if _FILES:
        sys.settrace(_trace)
        threading.settrace(_trace)


_start()


def pytest_sessionfinish(session, exitstatus):
    sys.settrace(None)
    path = _REPORT
    if not path:
        return
    out = {}
    for name, lines in _HIT.items():
        out.setdefault(_FILES[name], set()).update(lines)
    body = {"nonce": _NONCE,
            "executed": {rel: sorted(lines) for rel, lines in sorted(out.items())}}
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(body, handle)
    os.replace(tmp, path)
'''




#: The command `_run_pytest` runs, as the environment key names it. Change it together with that argv.
PYTEST_COMMAND = "python -m pytest -q -p no:cacheprovider -p <warden count plugin>"

_PROBE = ("import sys\n"
          "try:\n"
          "    import pytest\n"
          "    found = pytest.__version__\n"
          "except Exception:\n"
          "    found = ''\n"
          "print(sys.implementation.name + ' ' + sys.version.split()[0] + '|' + found)\n")
_PROBED: dict = {}


def suite_environment(python: str, runner: str) -> Optional[dict]:
    """What makes one measurement of a suite comparable with another: the Python and pytest versions of the
    interpreter that runs the suite, Warden's version, the platform, the runner and the command. None when any of it
    cannot be told (an interpreter that does not answer, no pytest in it, a runner other than pytest): a result with
    no environment key is never matched, so it is never reused. The interpreter is asked from an empty folder, with the
    environment the suite is given, so the target's own files cannot answer for it."""
    if runner != "pytest":
        return None
    if python not in _PROBED:
        found: Optional[tuple[str, str]] = None
        try:
            with tempfile.TemporaryDirectory(prefix="warden-env-") as neutral:
                done = subprocess.run([python, "-c", _PROBE], cwd=neutral, capture_output=True, text=True, input="",
                                      timeout=60, env=suite_env())
            interpreter, _, pytest_version = done.stdout.strip().partition("|")
            if done.returncode == 0 and interpreter.strip() and pytest_version.strip():
                found = (interpreter.strip(), pytest_version.strip())
        except (OSError, subprocess.SubprocessError):
            found = None
        _PROBED[python] = found
    seen = _PROBED[python]
    if seen is None:
        return None
    from . import __version__
    return {"python_version": seen[0], "pytest_version": seen[1], "warden_version": __version__,
            "platform": f"{sys.platform}-{platform.machine()}", "suite_runner": runner, "suite_command": PYTEST_COMMAND}


def _kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        try:
            proc.kill()
        except OSError:
            pass


def _read_report(path: Path, nonce: str) -> Optional[dict]:
    """The plugin's file, or None if it is missing, too big, or not what the plugin writes."""
    try:
        if path.stat().st_size > REPORT_LIMIT:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("nonce") != nonce:
        return None
    keys = ("exitstatus", "collected", "passed", "failed", "errors", "skipped", "xfailed", "xpassed")
    if not all(isinstance(data.get(k), int) and not isinstance(data.get(k), bool) and data[k] >= 0 for k in keys):
        return None
    ids = data.get("failed_ids", [])
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        ids = []  # an older or garbled plugin file: the counts still stand, the names are simply not known
    data["failed_ids"] = [_plain(i) for i in ids[:MAX_FAILED_IDS]]
    named = data.get("test_outcomes")
    if not (isinstance(named, list) and all(isinstance(e, list) and len(e) == 2 and all(isinstance(x, str) for x in e)
                                            for e in named)):
        named = None  # not given (an older plugin, a repeated id, too many tests) or garbled: the counts still stand
    data["test_outcomes"] = None if named is None else tuple((e[0], e[1]) for e in named)
    why = data.get("skip_reasons")
    if not (isinstance(why, list) and all(isinstance(e, list) and len(e) == 2 and all(isinstance(x, str) for x in e)
                                          for e in why)):
        why = None  # an older plugin or garbled: the skips are still counted, their reasons are simply not known
    data["skip_reasons"] = None if why is None else tuple((e[0], _plain(e[1], 200)) for e in why)
    return data


#: The plugin's file is not read past this size. Test names make it grow with the suite (about 100 bytes a test).
REPORT_LIMIT = 16_000_000


#: At most this many failing test ids are kept from one suite run.
MAX_FAILED_IDS = 10


def _plain(text: str, limit: int = 160) -> str:
    """One line of printable text, capped: a test id is data from the target, never markup."""
    return clip(" ".join("".join(ch if ch.isprintable() else " " for ch in text).split()), limit)


@dataclass(frozen=True)
class PytestSuiteRun(SuiteRun):
    """A SuiteRun measured by pytest, with the ids of the tests that failed or errored (the first ten), so a
    record that says the suite went red can say which tests."""

    failed_ids: tuple[str, ...] = ()
    #: Every test's id and its outcome (passed, failed, error, skipped, xfailed, xpassed), so the Judge can compare the
    #: tests by name and see one removed and another added. None: not known (a repeated id, or over 100,000 tests).
    #: A setup failure is the test's own id; a teardown or collection failure gets " [teardown]" or " [collect]".
    test_outcomes: Optional[tuple[tuple[str, str], ...]] = None
    #: Every skipped test's id (as in `test_outcomes`) and pytest's own skip message, cut to 200 characters, so the
    #: Judge can tell a skip for a missing optional package from any other. None: not known.
    skip_reasons: Optional[tuple[tuple[str, str], ...]] = None
    #: Only when asked (`cover_files`): for each named file (relative to the target), the line numbers the run executed.
    #: None: not asked, or the cover plugin's file could not be read.
    #: Not a dataclass field, on purpose: `dataclasses.asdict` of a run is what goes into the evidence, the claim row
    #: and the run record, and the Judge refuses a suite record that has a field it does not know. `_run_pytest` sets it
    #: on the one run that was asked for it; `dataclasses.replace` and `asdict` do not carry it.
    executed: ClassVar[Optional[dict]] = None

    def describe(self) -> str:
        text = super().describe()
        return text + (f"; failed: {', '.join(self.failed_ids)}" if self.failed_ids else "")


RUNNERS = ("auto", "pytest", "cargo")

#: Files whose presence at the top of the target mean its tests are Python's.
_PYTHON_TEST_MARKERS = ("pytest.ini", ".pytest.ini", "conftest.py", "tox.ini", "setup.cfg", "setup.py",
                        "pyproject.toml")


def detect_runner(target: Path) -> str:
    """`cargo` for a Rust project with no Python test setup, otherwise `pytest`.

    Python wins whenever both are present, so no project that ran before changes how it runs. A
    mixed project that wants Cargo says so with `--suite-runner cargo`.
    """
    root = Path(target)
    if not (root / "Cargo.toml").is_file():
        return "pytest"
    if any((root / name).is_file() for name in _PYTHON_TEST_MARKERS):
        return "pytest"
    for _here, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {".git", "target", ".venv", "venv", "node_modules"}]
        if any(f.startswith("test_") and f.endswith(".py") or f.endswith("_test.py") for f in files):
            return "pytest"
    return "cargo"


#: Cache folders inside the target that a confined suite may write to. They are the ones the tree watch already
#: treats as pure caches (never watched), so a suite filling them changes nothing Warden compares.
CACHE_DIRS = (".pytest_cache", ".ruff_cache", ".mypy_cache")

#: What a confined suite is told when it went red and its output shows a refused write.
_REFUSED_WRITE_HINT = ("the suite's output shows a refused write; a confined suite may write only to a scratch "
                       "folder (TMPDIR) and " + ", ".join(CACHE_DIRS) + " inside the target")

#: What a confined suite is told when the refusal in its output is a read of a package installed in editable mode
#: from a folder outside the target (P4-18): a read that was denied, not a refused write.
_EDITABLE_READ_HINT = ("the suite's output shows a refused read, not a refused write: the confined suite could not "
                       "read {source}, the source of a package installed in editable mode (pip install -e) from "
                       "outside the target, and a confined suite may not read it; install that package normally "
                       "(not editable) or run with --no-isolation")

_BOOT = "import sys; sys.path.insert(0, {root!r}); from warden import sandbox; sandbox.exec_main()"


def _python_reads(python: str, env: dict) -> list[str]:
    """Folders the suite's interpreter and its packages live in: the interpreter's own prefix, the one a virtual
    environment was made from, the user's site folder and every folder on the suite's PYTHONPATH."""
    found: list[str] = []
    exe = shutil.which(python, path=env.get("PATH")) or python
    for path in (exe, os.path.realpath(exe)):
        found.append(os.path.dirname(os.path.dirname(path)))
    cfg = Path(os.path.dirname(os.path.dirname(exe))) / "pyvenv.cfg"
    try:
        for line in cfg.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "home" and value.strip():
                found.append(os.path.dirname(value.strip()))
    except OSError:
        pass
    user_site = Path.home() / ".local" / "lib"
    if user_site.is_dir():
        found.append(str(user_site))
    found += [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
    return [p for p in found if p and os.path.isdir(p)]


def run_suite(target: Path, python: str, timeout: float = DEFAULT_TIMEOUT, runner: str = "auto",
              confine: bool = False) -> SuiteRun:
    """Run the target's own tests with the right runner and return what it reported.

    `runner` is `auto` (see `detect_runner`), `pytest` or `cargo`. With `confine` the suite runs closed in by the
    operating system (see `warden.sandbox`): no network, and writes only to a scratch folder and `CACHE_DIRS`
    inside the target. Where that cannot be given, or for Cargo, the suite is not run and the reason says so.
    """
    if runner not in RUNNERS:
        return SuiteRun(ran=False, reason=f"unknown suite runner {runner!r}")
    chosen = detect_runner(target) if runner == "auto" else runner
    logger.info("suite: running the target's own tests with %s (timeout %gs%s)", chosen, timeout,
                ", confined" if confine else "")
    started = time.monotonic()
    if chosen == "cargo":
        if confine:
            return SuiteRun(ran=False, reason="the suite was not run: confining a Cargo suite is not built yet, "
                                              "so --isolate-seats cannot be used on a Rust target")
        run = _run_cargo(Path(target), timeout)
    else:
        run = _run_pytest(target, python, timeout, confine=confine)
    logger.info("suite: %s in %.1fs: %s", "ran" if run.ran else "did not run", time.monotonic() - started,
                run.describe())
    return run


#: Where pytest looks for its settings, in its own order of precedence, and the section it reads in each.
_PYTEST_CONFIGS = (("pytest.ini", "pytest"), (".pytest.ini", "pytest"), ("pyproject.toml", None),
                   ("tox.ini", "pytest"), ("setup.cfg", "tool:pytest"))


def target_pythonpath(target: Path) -> list[str]:
    """The target's pytest `pythonpath` setting as absolute folders inside the target, from the first settings file
    pytest itself would use. Anything unreadable, outside the target, missing or holding whitespace is left out: the
    claim test then imports as it would without it, which shows up as a claim test that did not run, never as a pass."""
    import configparser
    import tomllib
    root = Path(target).resolve()
    raw: object = None
    for name, section in _PYTEST_CONFIGS:
        path = root / name
        if not path.is_file():
            continue
        try:
            if section is None:
                data = tomllib.loads(path.read_text(encoding="utf-8"))
                tool = data.get("tool", {}).get("pytest", {})
                if not isinstance(tool, dict):
                    continue
                opts = tool.get("ini_options", tool)
                if not isinstance(opts, dict) or ("ini_options" not in tool and not tool):
                    continue
                raw = opts.get("pythonpath")
            else:
                parser = configparser.ConfigParser(interpolation=None)
                parser.read_string(path.read_text(encoding="utf-8"))
                if not parser.has_section(section):
                    continue
                raw = parser.get(section, "pythonpath", fallback=None)
        except (OSError, ValueError, configparser.Error, UnicodeDecodeError):
            return []
        break
    entries = raw.split() if isinstance(raw, str) else (list(raw) if isinstance(raw, list) else [])
    out: list[str] = []
    for entry in entries:
        if not isinstance(entry, str) or not entry.strip():
            continue
        real = (root / entry).resolve()
        if real.is_dir() and real.is_relative_to(root) and not any(ch.isspace() for ch in str(real)):
            out.append(str(real))
    return out


def run_claim_test(target: Path, python: str, claim_file: Path, timeout: float = DEFAULT_TIMEOUT,
                   confine: bool = False, data: Optional[bytes] = None,
                   cover_files: Optional[Sequence[str]] = None) -> SuiteRun:
    """Run one claim test file against the target, the way the target's suite is run, and return what pytest reported.

    The file is the claimant's, given beside the change, never part of it (a changed test file is held by the Judge).
    It is copied into a private folder outside the target, so the target's tree is not touched and its own pytest
    settings and conftest files do not apply; the target is the working directory, so its packages import as they do
    for its own suite. The count comes from Warden's plugin and pytest's exit status, as for the suite.
    """
    with tempfile.TemporaryDirectory(prefix="warden-claim-") as folder:
        copy = Path(folder) / f"test_warden_claim_{secrets.token_hex(4)}.py"
        copy.write_bytes(data if data is not None else Path(claim_file).read_bytes())
        # An empty settings file of its own pins pytest's root to this folder, so pytest neither reads the target's
        # settings nor looks in the folders above (which a confined run may not read).
        ini = Path(folder) / "pytest.ini"
        paths = target_pythonpath(target)
        # A src layout is put on the path too (a project installed in editable mode reaches its own src, which a copy of
        # the tree, or a confined run, could not read otherwise: review H4).
        src = (Path(target) / "src").resolve()
        if src.is_dir() and not any(ch.isspace() for ch in str(src)) and str(src) not in paths:
            paths = [*paths, str(src)]
        # The target's own `pythonpath` setting (a src layout, say) is kept, as absolute folders inside the target,
        # so the claim test imports the code the way the target's suite does; no other target setting applies.
        ini.write_text("[pytest]\n" + (f"pythonpath = {' '.join(paths)}\n" if paths else ""), encoding="utf-8")
        logger.info("claim test: running %s against %s", claim_file, target)
        # The folder is Warden's own and outside the target; pytest may write beside the copied file (bytecode of the
        # rewritten test), so a confined run may write there too. Nothing in the target becomes writable.
        return _run_pytest(target, python, timeout, confine=confine,
                           paths=("-c", str(ini), "--rootdir", folder, str(copy)),
                           extra_read=(folder,), extra_write=(folder,), target_writes=False,
                           cover_files=cover_files)


def _run_pytest(target: Path, python: str, timeout: float = DEFAULT_TIMEOUT, confine: bool = False,
                paths: Sequence[str] = (), extra_read: Sequence[str] = (),
                extra_write: Sequence[str] = (), target_writes: bool = True,
                cover_files: Optional[Sequence[str]] = None) -> SuiteRun:
    """Run the target's tests and read pytest's own result, never its printed text.

    The result is pytest's exit status plus a count file written by a plugin Warden loads (see
    `_PLUGIN_SOURCE`). Text the suite prints, at the end or at exit, is ignored, so a line reading
    "5 passed" cannot make a failing run look green and a harmless "2 failed uploads" cannot make a
    green one look red. Green needs exit status 0, at least one passing test, and no failed or
    errored test in the count file.

    Bytecode goes to a fresh directory per run. Python trusts a cached .pyc
    whose source has the same size and the same mtime second, so an edit
    made within a second of the "before" run (VALUE = 1 -> VALUE = 2) was
    invisible to the "after" run and a breaking change passed the gate.
    Measured on this module's own test, 2 failures in 3 runs, before this.
    """
    nonce = secrets.token_hex(16)
    with tempfile.TemporaryDirectory(prefix="warden-suite-") as private:
        private_dir = Path(private)
        plugin = f"_warden_suite_report_{secrets.token_hex(6)}"
        (private_dir / f"{plugin}.py").write_text(_PLUGIN_SOURCE, encoding="utf-8")
        report_path = private_dir / "report.json"
        pyc = private_dir / "pyc"
        pyc.mkdir()
        env = dict(suite_env(), PYTHONPYCACHEPREFIX=str(pyc), WARDEN_SUITE_REPORT=str(report_path),
                   WARDEN_SUITE_NONCE=nonce)
        # The plugin's folder goes last, after everything the target set: its name is random, so nothing can shadow it.
        env["PYTHONPATH"] = os.pathsep.join([p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
                                            + [str(private_dir)])
        argv = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", plugin]
        cover_path = private_dir / "cover.json"
        if cover_files:
            cover_plugin = f"_warden_cover_{secrets.token_hex(6)}"
            (private_dir / f"{cover_plugin}.py").write_text(_COVER_SOURCE, encoding="utf-8")
            env.update(WARDEN_COVER_ROOT=str(Path(target).resolve()), WARDEN_COVER_REPORT=str(cover_path),
                       WARDEN_COVER_FILES=json.dumps(list(cover_files)))
            argv += ["-p", cover_plugin]
        argv += list(paths)  # empty for the target's own suite; one claim test file for `run_claim_test`
        scratch: Optional[str] = None
        made: list[Path] = []
        if confine:
            why = sandbox.unavailable()
            exe = shutil.which(python, path=env.get("PATH"))
            if why or exe is None:
                return SuiteRun(ran=False, reason="the suite was not run: " + (
                    f"{why}; Warden will not run a suite unconfined in this mode" if why
                    else f"the interpreter {python!r} was not found"))
            scratch = tempfile.mkdtemp(prefix="warden-suite-scratch-")
            env["TMPDIR"] = scratch
            for name in (CACHE_DIRS if target_writes else ()):  # a rule can only name a folder that exists
                folder = Path(target) / name
                if not folder.exists():
                    folder.mkdir()
                    made.append(folder)
            import warden
            request = {"argv": [exe, *argv[1:]], "env": env, "scratch": scratch,
                       "read": [str(target), str(private_dir), *extra_read, *_python_reads(python, env)],
                       # The claim test may write nothing in the target, not even its cache folders (upgrade review
                       # S3: a marker left there carried state from the run before the change to the run after it).
                       "write": [str(private_dir), *extra_write,
                                 *((str(Path(target) / n) for n in CACHE_DIRS) if target_writes else ())]}
            argv = [sys.executable, "-I", "-c", _BOOT.format(root=str(Path(warden.__file__).resolve().parents[1])),
                    json.dumps(request)]
        try:
            try:
                proc = subprocess.Popen(
                    argv, cwd=str(target), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                    text=True, errors="replace", env=env, start_new_session=True)
            except OSError as exc:
                return SuiteRun(ran=False, reason=f"pytest could not run: {exc}")
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                _kill_group(proc)
                proc.communicate()
                return SuiteRun(ran=False, reason=f"pytest could not run: timed out after {timeout:g} seconds")
            except BaseException:
                _kill_group(proc)
                raise
            finally:
                _kill_group(proc)  # anything the suite left running
        finally:
            if scratch:
                shutil.rmtree(scratch, ignore_errors=True)
            for folder in made:  # put back the folders made for the rules, unless the suite filled them
                with contextlib.suppress(OSError):
                    folder.rmdir()
        code = proc.returncode
        report = _read_report(report_path, nonce)
        if report is not None and scratch:
            report = _without_scratch(report, scratch)
        executed = _read_cover(cover_path, nonce) if cover_files else None
    if code == _NO_TESTS:
        return SuiteRun(ran=False, reason="pytest collected no tests", exit_code=code)
    if report is None:
        last = (stderr.strip().splitlines() or stdout.strip().splitlines() or [f"exit {code}"])[-1]
        return SuiteRun(ran=False, exit_code=code,
                        reason=f"pytest left no result file (exit {code}): {clip(last, 160)}")
    reason = ""
    if report["exitstatus"] != code:
        reason = f"pytest's report said exit {report['exitstatus']} but the process exited {code}"
    elif code != 0 and not (report["failed"] or report["errors"]):
        reason = "the exit status says the run failed but no test is reported as failing"
    elif code == 0 and (report["failed"] or report["errors"]):
        reason = "the exit status says the run passed but the report lists failures"
    red = bool(report["failed"] or report["errors"])
    if confine and not reason and code != 0 and red and _refused_write(stdout, stderr):
        source = _refused_editable_read(stdout, stderr, python, env, Path(target))
        reason = _EDITABLE_READ_HINT.format(source=source) if source else _REFUSED_WRITE_HINT
    run = PytestSuiteRun(ran=True, passed=report["passed"], failed=report["failed"], errors=report["errors"],
                         skipped=report["skipped"], xfailed=report["xfailed"], xpassed=report["xpassed"],
                         exit_code=code, reason=reason, failed_ids=tuple(report["failed_ids"]),
                         test_outcomes=report["test_outcomes"], skip_reasons=report["skip_reasons"])
    if executed is not None:
        object.__setattr__(run, "executed", executed)  # not a field: see `PytestSuiteRun.executed`
    return run


def _read_cover(path: Path, nonce: str) -> Optional[dict]:
    """The lines of each named file the run executed, from the cover plugin's file; None if it is missing, too big or
    not what the plugin writes (then nothing is known about coverage, and the record says so)."""
    try:
        if path.stat().st_size > REPORT_LIMIT:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    got = data.get("executed") if isinstance(data, dict) and data.get("nonce") == nonce else None
    if not isinstance(got, dict) or not all(isinstance(k, str) and isinstance(v, list)
                                            and all(isinstance(n, int) and not isinstance(n, bool) for n in v)
                                            for k, v in got.items()):
        return None
    return {k: tuple(v) for k, v in got.items()}


#: What stands in a test id for the scratch folder of a confined run.
SCRATCH_PLACEHOLDER = "<scratch>"


def _without_scratch(report: dict, scratch: str) -> dict:
    """The report with the confined run's scratch folder named `<scratch>` in every test id.

    A confined run gets a new random TMPDIR each time, so a test parametrised by the temp folder would be named
    differently on every run and the Judge, which pairs tests by id, would read the old id as gone. Only the ids
    (and the skip messages beside them) are rewritten; the counts and outcomes are untouched.
    """
    places = sorted({scratch, os.path.realpath(scratch)}, key=len, reverse=True)

    def strip(text: str) -> str:
        for place in places:
            text = text.replace(place, SCRATCH_PLACEHOLDER)
        return text

    out = dict(report)
    out["failed_ids"] = [strip(i) for i in report["failed_ids"]]
    if report["test_outcomes"] is not None:
        out["test_outcomes"] = tuple((strip(name), outcome) for name, outcome in report["test_outcomes"])
    if report["skip_reasons"] is not None:
        out["skip_reasons"] = tuple((strip(name), strip(why)) for name, why in report["skip_reasons"])
    return out


def _refused_write(stdout: str, stderr: str) -> bool:
    """Whether a red suite's own output shows the operating system refusing it a write or a socket."""
    text = stdout + "\n" + stderr
    return any(sign in text for sign in ("PermissionError", "Permission denied", "Read-only file system",
                                         "Operation not permitted"))


def _editable_sources(python: str, env: dict) -> list[str]:
    """The source folders of the packages installed in editable mode into the suite's interpreter: the `url` of each
    `direct_url.json` that says `editable`, in the site folders below the places `_python_reads` names."""
    found: list[str] = []
    for base in _python_reads(python, env):
        for pattern in ("lib/python*/site-packages/*.dist-info/direct_url.json",
                        "python*/site-packages/*.dist-info/direct_url.json", "*.dist-info/direct_url.json"):
            for path in Path(base).glob(pattern):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                info = data.get("dir_info") if isinstance(data, dict) else None
                url = str(data.get("url", "")) if isinstance(info, dict) and info.get("editable") is True else ""
                if url.startswith("file://"):
                    found.append(url2pathname(urlsplit(url).path))
    return found


def _refused_editable_read(stdout: str, stderr: str, python: str, env: dict, target: Path) -> Optional[str]:
    """The editable source folder outside the target that a red confined suite's output names in a refusal, or None.
    Only the words of the reason depend on this; whether the suite is red does not."""
    text = stdout + "\n" + stderr
    if "Permission denied" not in text and "PermissionError" not in text:
        return None
    for source in _editable_sources(python, env):
        for form in dict.fromkeys((source, os.path.realpath(source))):
            if Path(form).is_relative_to(target.resolve()) or Path(form).is_relative_to(target):
                break
            if f"'{form}{os.sep}" in text or f"'{form}'" in text:
                return form
    return None


@dataclass(frozen=True)
class CargoSuiteRun(SuiteRun):
    """A SuiteRun measured by Cargo. It differs only in what it calls the runner when it describes itself."""

    def describe(self) -> str:
        text = super().describe()
        return text.replace("; pytest exited", "; cargo exited", 1)


#: What `cargo test` is asked to do. `--locked` keeps Cargo.lock as it is, so a build never rewrites a
#: file in the target. Unit tests, integration tests and examples are built; documentation tests are
#: not run, because their results cannot be read in the form below.
_CARGO_ARGS = ("test", "--locked", "--workspace", "--no-fail-fast", "--lib", "--bins", "--tests", "--examples",
               "--", "-Z", "unstable-options", "--format", "json", "--test-threads=1")


def _run_cargo(target: Path, timeout: float = DEFAULT_TIMEOUT) -> SuiteRun:
    """Run `cargo test` and read the test harness's own structured result, never its printed text.

    The harness prints one JSON line per suite with its pass, fail and ignore counts. Those lines
    are read, and Cargo's exit status must agree with them. A suite that prints text, or one test
    that fails, cannot be hidden by what the tests say: a failing test makes Cargo exit non-zero
    whatever was printed.

    Two things differ from the pytest runner, and the record should be honest about both:

      * The JSON output is a nightly feature of the test harness, so `RUSTC_BOOTSTRAP=1` is set for
        this run only. Cargo has no stable machine-readable test result.
      * There is no private file to carry a one-time code, as pytest has. A test that writes forged
        JSON straight to the process's output could inflate the pass count. It cannot turn a failing
        run green, because the exit status and the failure count must both be clean for that.

    Build output goes to a fresh temporary folder per run, so nothing stale from an earlier run can
    pass for a fresh build and nothing is left in the target's own tree.
    """
    with tempfile.TemporaryDirectory(prefix="warden-cargo-") as private:
        env = dict(suite_env(), RUSTC_BOOTSTRAP="1", CARGO_TARGET_DIR=str(Path(private) / "target"),
                   CARGO_TERM_COLOR="never", CARGO_INCREMENTAL="0")
        try:
            proc = subprocess.Popen(
                ["cargo", *_CARGO_ARGS], cwd=str(target), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL, text=True, errors="replace", env=env, start_new_session=True)
        except OSError as exc:
            return SuiteRun(ran=False, reason=f"cargo could not run: {exc}")
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            proc.communicate()
            return SuiteRun(ran=False, reason=f"cargo could not run: timed out after {timeout:g} seconds")
        except BaseException:
            _kill_group(proc)
            raise
        finally:
            _kill_group(proc)
        code = proc.returncode
    passed = failed = ignored = suites = 0
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "suite" or event.get("event") not in ("ok", "failed"):
            continue
        counts = [n for n in (event.get(k) for k in ("passed", "failed", "ignored"))
                  if isinstance(n, int) and not isinstance(n, bool) and n >= 0]
        if len(counts) != 3:
            continue
        suites += 1
        passed, failed, ignored = passed + counts[0], failed + counts[1], ignored + counts[2]
    build_errors = stderr.count("error: could not compile")
    last = (stderr.strip().splitlines() or [f"exit {code}"])[-1]
    last = clip(last, 160)
    if suites == 0:
        return SuiteRun(ran=False, exit_code=code, reason=f"cargo reported no test results (exit {code}): {last}")
    if passed + failed == 0 and code == 0:
        return SuiteRun(ran=False, exit_code=code, reason="cargo ran no tests")
    reason = ""
    if code != 0 and not failed and not build_errors:
        reason = "the exit status says the run failed but no test is reported as failing"
    elif code != 0 and not failed:
        reason = "a test target did not build"
    elif code == 0 and failed:
        reason = "the exit status says the run passed but the report lists failures"
    return CargoSuiteRun(ran=True, passed=passed, failed=failed, errors=build_errors, skipped=ignored,
                         exit_code=code, reason=reason)


def preserved(before: SuiteRun, after: SuiteRun) -> Optional[str]:
    """None if behavior is preserved by Rule 7's standard, else why not."""
    if not after.ran:
        return f"the suite did not run after the change ({after.reason})"
    if after.exit_code not in (None, 0):
        return f"the suite did not exit cleanly after the change ({after.describe()})"
    if after.failed or after.errors:
        return f"the change introduced failures ({after.describe()})"
    if after.passed < before.passed:
        return f"fewer tests pass after the change ({before.passed} -> {after.passed})"
    return None

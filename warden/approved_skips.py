"""Skipped tests a person approved in advance (`--approve-skips FILE`).

The file is the operator's, outside the target, one test id per line (blank lines and lines starting with `#` are
ignored). It is read once, before anything runs, so nothing the change or its tests do can alter what was approved.
Warden hands it to the Judge as `Evidence.approved_skips` and tells Ghost which test files' skips are accounted for.
A line may also be a test file on its own (`tests/test_cli.py`). That approves no test, so the Judge still holds any
skip not named by id; it tells Ghost that a skip marker in that file, one that skipped nothing here, is accounted for.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping, Sequence

#: A list of test ids has no reason to be larger than this.
_LIMIT = 1 << 20


class ApprovalError(ValueError):
    """The file cannot be used as an approval; the message says why."""


def read(file: Path, target: Path, by: str) -> Mapping[str, Any]:
    """The approval in `file`, given by `by`: {"by", "tests", "sha256"}. Raises ApprovalError."""
    if not by.strip():
        raise ApprovalError("--approve-skips needs --authorize, the name of the person approving")
    path = Path(file).expanduser()
    if not path.is_file():
        raise ApprovalError(f"--approve-skips needs an existing file; {str(file)!r} is not one")
    if path.resolve().is_relative_to(Path(target).resolve()):
        raise ApprovalError("--approve-skips names a file inside the target, so the change being judged could write "
                            "its own approval; name a file outside it")
    with path.open("rb") as handle:
        data = handle.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise ApprovalError(f"--approve-skips file is larger than {_LIMIT} bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ApprovalError("--approve-skips file is not UTF-8 text") from None
    lines = (line.strip() for line in text.splitlines())
    tests = tuple(dict.fromkeys(line for line in lines if line and not line.startswith("#")))
    if not tests:
        raise ApprovalError("--approve-skips file names no test")
    return {"by": by.strip(), "tests": tests, "sha256": hashlib.sha256(data).hexdigest()}


def files(tests: Sequence[str]) -> tuple[str, ...]:
    """The test files named by the approved ids, for Ghost's `--declared-skip`. An id is `path::test`, or
    `path [collect]` for a file skipped whole."""
    found = {t.split("::", 1)[0].split(" [", 1)[0] for t in tests}
    return tuple(sorted(f for f in found if f.endswith(".py")))

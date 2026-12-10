"""An optional MAC on the run record, so a reader that holds the key can tell a record Warden wrote from a forged one.

WHAT IS SIGNED
    The whole run record: every top-level field except `record_mac` itself, as canonical JSON. Canonical means
    `json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)` encoded as UTF-8. The MAC is
    HMAC-SHA256 of those bytes under the key, written out in full as `hmac-sha256:` and 64 lower-case hex digits.
    It is the record's `record_mac` field. WATCHER_MCU implements the same rule on the reading side.

WHERE THE KEY COMES FROM
    A file, or an environment variable, that the caller names (`--record-key-file FILE`, `--record-key-env NAME`).
    The key is never taken from the command line text, never written to the record, a log or a message, and there
    is no default key: without one, no MAC is written and the record is byte for byte what it always was.

WHAT IT DOES NOT DO
    It is a shared-key MAC: whoever holds the key can make a valid record, so the key belongs to the person who
    runs Warden and the person who verifies, and to nobody else. A reader without the key learns nothing from it.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any, Mapping, Optional

#: The record field that holds the MAC. It is left out of what is signed.
FIELD = "record_mac"
#: What every MAC value starts with. A different algorithm would use a different prefix.
PREFIX = "hmac-sha256:"


class RecordKeyError(ValueError):
    """The key could not be had. The message names the file or variable, never a key."""


def read_key(file: Optional[Path] = None, env: Optional[str] = None) -> bytes:
    """The key from a file (surrounding whitespace removed) or from the environment variable named `env`.

    Exactly one source is given. A missing, unreadable, empty or non-text source raises `RecordKeyError`."""
    if (file is None) == (env is None):
        raise RecordKeyError("give the key by exactly one of a key file or an environment variable name")
    if file is not None:
        try:
            raw = Path(file).expanduser().read_bytes()
        except FileNotFoundError:
            raise RecordKeyError(f"the key file {str(file)!r} does not exist") from None
        except OSError as err:
            raise RecordKeyError(f"the key file {str(file)!r} cannot be read ({type(err).__name__})") from None
        where = f"the key file {str(file)!r}"
    else:
        value = os.environ.get(str(env))
        if value is None:
            raise RecordKeyError(f"the environment variable {env!r} is not set")
        raw = value.encode("utf-8", "surrogateescape")
        where = f"the environment variable {env!r}"
    key = raw.strip()
    if not key:
        raise RecordKeyError(f"{where} is empty, so there is no key")
    return key


def canonical(record: Mapping[str, Any]) -> bytes:
    """The bytes that are signed: the record without its `record_mac`, as canonical JSON."""
    body = {k: v for k, v in record.items() if k != FIELD}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def compute(record: Mapping[str, Any], key: bytes) -> str:
    """The MAC of `record` under `key`: `hmac-sha256:` and the full 64 hex digits."""
    if not key:
        raise RecordKeyError("an empty key is not a key")
    return PREFIX + hmac.new(key, canonical(record), hashlib.sha256).hexdigest()


def attach(record: dict[str, Any], key: bytes) -> dict[str, Any]:
    """`record` with its `record_mac` set (replacing one that was there)."""
    record[FIELD] = compute(record, key)
    return record


def matches(record: Mapping[str, Any], key: bytes) -> bool:
    """Whether the record's `record_mac` is the MAC of the rest of it under `key`, compared in constant time."""
    given = record.get(FIELD)
    return isinstance(given, str) and hmac.compare_digest(given.encode("utf-8"), compute(record, key).encode("utf-8"))

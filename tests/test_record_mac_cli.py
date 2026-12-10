"""`warden tagteam --record-key-file/--record-key-env`: the MAC is written only when a key is given."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_cli_integration import rig  # noqa: E402,F401  (the real-CLI rig)

from warden import record_mac  # noqa: E402

KEY = "unit-test-key-0123456789abcdef"


def _keyfile(rig, text=KEY):
    path = rig.tmp / "record.key"
    path.write_text(text, encoding="utf-8")
    return path


def test_without_a_key_the_record_has_no_mac_field(rig):
    code, payload, _ = rig.run()
    assert code == 3 and record_mac.FIELD not in payload


def test_a_key_file_adds_a_mac_that_checks_and_nothing_else_changes(rig):
    plain_code, plain, _ = rig.run()
    code, signed, err = rig.run("--record-key-file", str(_keyfile(rig)))
    assert code == plain_code == 3 and KEY not in err
    assert set(signed) == set(plain) | {record_mac.FIELD}
    assert record_mac.matches(signed, KEY.encode()) and not record_mac.matches(signed, b"another key")
    assert signed[record_mac.FIELD].startswith("hmac-sha256:") and len(signed[record_mac.FIELD]) == 12 + 64


def test_a_key_from_the_environment(rig):
    code, signed, _ = rig.run("--record-key-env", "WARDEN_TEST_KEY", env={"WARDEN_TEST_KEY": KEY})
    assert code == 3 and record_mac.matches(signed, KEY.encode())


def test_a_changed_field_no_longer_matches(rig):
    _, signed, _ = rig.run("--record-key-file", str(_keyfile(rig)))
    assert not record_mac.matches({**signed, "decision": "ACCEPT"}, KEY.encode())


@pytest.mark.parametrize("content", ["", " \n"])
def test_an_empty_key_file_stops_before_anything_runs(rig, content):
    code, payload, err = rig.run("--record-key-file", str(_keyfile(rig, content)))
    assert code == 2 and payload["decision"] == "USAGE_ERROR" and "Nothing was run" in payload["reason"]
    assert "is empty" in payload["reason"] and "Traceback" not in err and (rig.target / "NOTE.md").read_text() == "old note\n"


def test_a_missing_key_file_and_an_unset_variable_stop_before_anything_runs(rig):
    code, payload, _ = rig.run("--record-key-file", str(rig.tmp / "absent"))
    assert code == 2 and "does not exist" in payload["reason"] and "Nothing was run" in payload["reason"]
    code, payload, _ = rig.run("--record-key-env", "WARDEN_TEST_KEY_UNSET")
    assert code == 2 and "is not set" in payload["reason"]


def test_two_key_sources_are_refused(rig):
    code, payload, _ = rig.run("--record-key-file", str(_keyfile(rig)), "--record-key-env", "X", env={"X": KEY})
    assert code == 2 and "exactly one" in payload["reason"]

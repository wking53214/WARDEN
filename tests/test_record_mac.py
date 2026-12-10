"""The optional MAC on the run record: what is signed, how the key is read, and that tampering is seen."""
from __future__ import annotations

import hashlib
import hmac
import json

import pytest

from warden import record_mac

RECORD = {"schema": "cns.run/1", "decision": "ACCEPT", "reason": "ok é", "converged": True, "notes": ["a", "b"],
          "contract": "1", "finished": True, "put_back": False}
#: A test vector, shared with WATCHER_MCU's tests: a fixed key (not a secret, never used for a real run) and the MAC
#: of RECORD under it. If one side changes how the record is canonicalized, this value stops matching.
VECTOR_KEY = bytes(range(32))
VECTOR_MAC = "hmac-sha256:7eb67a44b784cd38789a8faab5e324ad8874a97c18fd8e443878a8a20408f05a"


def test_the_canonical_form_is_sorted_compact_ascii_json_without_the_mac_field():
    record = {"b": 1, "a": "é", record_mac.FIELD: "hmac-sha256:" + "0" * 64}
    assert record_mac.canonical(record) == b'{"a":"\\u00e9","b":1}'


def test_the_mac_is_the_full_hmac_sha256_of_the_canonical_bytes():
    key = b"k" * 32
    expected = hmac.new(key, json.dumps(RECORD, sort_keys=True, separators=(",", ":")).encode(), hashlib.sha256)
    mac = record_mac.compute(RECORD, key)
    assert mac == "hmac-sha256:" + expected.hexdigest() and len(mac) == len("hmac-sha256:") + 64


def test_the_shared_test_vector():
    assert record_mac.compute(RECORD, VECTOR_KEY) == VECTOR_MAC


def test_attach_then_matches_and_the_mac_field_does_not_change_the_mac():
    key = b"k" * 32
    signed = record_mac.attach(dict(RECORD), key)
    assert record_mac.matches(signed, key)
    assert record_mac.compute(signed, key) == signed[record_mac.FIELD]


def test_a_changed_field_a_changed_mac_and_another_key_all_fail():
    key = b"k" * 32
    signed = record_mac.attach(dict(RECORD), key)
    assert not record_mac.matches({**signed, "decision": "REJECT"}, key)
    assert not record_mac.matches({**signed, record_mac.FIELD: "hmac-sha256:" + "0" * 64}, key)
    assert not record_mac.matches(signed, b"j" * 32)
    assert not record_mac.matches({**signed, record_mac.FIELD: 7}, key)
    assert not record_mac.matches(dict(RECORD), key)  # no MAC at all


def test_a_key_file_is_read_and_its_whitespace_trimmed(tmp_path):
    path = tmp_path / "key"
    path.write_bytes(b"  secret-key-material \n")
    assert record_mac.read_key(file=path) == b"secret-key-material"


def test_a_key_from_the_environment(monkeypatch):
    monkeypatch.setenv("WARDEN_TEST_RECORD_KEY", "from-env")
    assert record_mac.read_key(env="WARDEN_TEST_RECORD_KEY") == b"from-env"


@pytest.mark.parametrize("content", [b"", b" \n\t\n"])
def test_an_empty_key_file_is_refused_without_naming_a_key(tmp_path, content):
    path = tmp_path / "key"
    path.write_bytes(content)
    with pytest.raises(record_mac.RecordKeyError, match="is empty"):
        record_mac.read_key(file=path)


def test_a_missing_key_file_and_an_unset_or_empty_variable_are_refused(tmp_path, monkeypatch):
    with pytest.raises(record_mac.RecordKeyError, match="does not exist"):
        record_mac.read_key(file=tmp_path / "absent")
    with pytest.raises(record_mac.RecordKeyError, match="cannot be read"):
        record_mac.read_key(file=tmp_path)
    monkeypatch.delenv("WARDEN_TEST_RECORD_KEY", raising=False)
    with pytest.raises(record_mac.RecordKeyError, match="is not set"):
        record_mac.read_key(env="WARDEN_TEST_RECORD_KEY")
    monkeypatch.setenv("WARDEN_TEST_RECORD_KEY", "  ")
    with pytest.raises(record_mac.RecordKeyError, match="is empty"):
        record_mac.read_key(env="WARDEN_TEST_RECORD_KEY")


def test_exactly_one_key_source_is_required(tmp_path):
    with pytest.raises(record_mac.RecordKeyError):
        record_mac.read_key()
    with pytest.raises(record_mac.RecordKeyError):
        record_mac.read_key(file=tmp_path / "k", env="X")


def test_an_empty_key_never_makes_a_mac():
    with pytest.raises(record_mac.RecordKeyError):
        record_mac.compute(RECORD, b"")

"""`warden tagteam --sign-evidence`: a real SIGNET signs what the Judge is given, or the run approves nothing.

Each test starts its own SIGNET with fresh keys and runs the real command. They need the `signed` extra, which CI installs
(a skip fails CI, see conftest.py)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("signet", reason="needs the signed extra")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_cli_integration import SEATS, _note, rig  # noqa: E402,F401  (the real-CLI rig)

from signet.keys import generate  # noqa: E402
from signet.registry import load_registry  # noqa: E402
from signet.verify import verifier  # noqa: E402

from warden import evidence_sign, record_mac, sandbox  # noqa: E402

LABEL = "warden-evidence-signature/1\n"

SPY = '''

class Marking(Judge):
    """Writes a file when it is asked, so a test can see that it was not."""
    def decide(self, evidence):
        raise SystemExit("the Judge was asked")


class Reaching:
    """A Judge that tries to have SIGNET sign something of its own."""
    requires_contract = "1"
    def decide(self, evidence):
        from signet.client import signer
        try:
            signer(os.environ.get("X", evidence.target + "/../../s"), "warden-evidence")(b"warden-evidence-signature/1\\n{}")
        except BaseException as exc:
            return Verdict("INSUFFICIENT", ("refused: " + type(exc).__name__,), "judge")
        return Verdict("ACCEPT", ("signed",), "judge")
'''


class Signet:
    """A SIGNET serving one purpose to this account, and its registry. The folder is short: a socket path is limited."""

    def __init__(self, purpose=evidence_sign.PURPOSE, label=LABEL, uids=None) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="sg"))
        keys = self.root / "keys"
        keys.mkdir(mode=0o700)
        self.root_hex = generate(keys, "root-1")
        for name in ("log-1", "warden-1"):
            generate(keys, name)
        self.socket, self.config = self.root / "s", self.root / "c.json"
        self.log = self.root / "log"
        self.config.write_text(json.dumps({
            "schema": "signet-config/1", "socket": str(self.socket), "keys_dir": str(keys), "log": str(self.log),
            "registry_key_id": "root-1", "log_key_id": "log-1",
            "purposes": {purpose: {"key_id": "warden-1", "label": label, "allowed_uids": uids or [os.getuid()]}}}))
        self.proc = subprocess.Popen([sys.executable, "-m", "signet", "serve", "--config", str(self.config)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        line = self.proc.stderr.readline()
        assert "signet: serving" in line, line + self.proc.stderr.read()

    def verify(self, data: bytes, signature: bytes) -> bool:
        out = self.root / "registry.json"
        out.unlink(missing_ok=True)
        done = subprocess.run([sys.executable, "-m", "signet", "registry", "--config", str(self.config), "--out", str(out)],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return verifier(load_registry(out.read_text(), self.root_hex), evidence_sign.PURPOSE)(data, signature)

    def close(self) -> None:
        self.proc.send_signal(signal.SIGKILL)
        self.proc.communicate()
        shutil.rmtree(self.root)


@pytest.fixture
def signet():
    s = Signet()
    yield s
    s.close()


def _signed_bytes(evidence: object, binding: dict) -> bytes:
    """The bytes JUDGE checks, spelled out here on purpose and not built with Warden's own helper."""
    digest = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return (f'{LABEL}{{"binding":{{"change":"{binding["change"]}","run":"{binding["run"]}"}},'
            f'"evidence_sha256":"{digest}"}}').encode()


def _run(rig, *extra, **kw):
    (rig.seats / "it_seats.py").write_text(SEATS + SPY, encoding="utf-8")
    return rig.run(*extra, default_isolation=True, **kw)


def _checks(signet, payload) -> bool:
    got = payload[evidence_sign.FIELD]
    return signet.verify(_signed_bytes(payload["evidence"], got["binding"]), bytes.fromhex(got["signature"]))


def test_the_record_carries_a_signature_that_checks_for_its_evidence_run_and_change(rig, signet):
    code, payload, err = _run(rig, "--sign-evidence", str(signet.socket), "--signet-uid", str(os.getuid()))
    assert code == 3 and payload["verdict"]["decision"] == "ACCEPT", err
    got = payload[evidence_sign.FIELD]
    assert set(got) == {"binding", "signature"} and set(got["binding"]) == {"run", "change"}
    claim = payload["claim"]
    assert got["binding"]["change"] == f'{claim["base_tree_digest"]}..{claim["held_tree_digest"]}'
    assert claim["base_tree_digest"] != claim["held_tree_digest"]
    assert _checks(signet, payload)


@pytest.mark.parametrize("edit", [
    lambda p: p["evidence"]["suite_after"].update(passed=99),
    lambda p: p[evidence_sign.FIELD]["binding"].update(run="run-other"),
    lambda p: p[evidence_sign.FIELD]["binding"].update(change="aa..bb"),
])
def test_an_edit_to_the_evidence_or_the_binding_no_longer_checks(rig, signet, edit):
    _, payload, _ = _run(rig, "--sign-evidence", str(signet.socket))
    assert _checks(signet, payload)
    edit(payload)
    assert not _checks(signet, payload)


def test_two_runs_of_the_same_change_carry_different_run_names(rig, signet):
    first = _run(rig, "--sign-evidence", str(signet.socket))[1][evidence_sign.FIELD]["binding"]
    second = _run(rig, "--sign-evidence", str(signet.socket))[1][evidence_sign.FIELD]["binding"]
    assert first["change"] == second["change"] and first["run"] != second["run"]


def test_without_the_option_the_record_has_no_such_field(rig):
    code, payload, _ = _run(rig)
    assert code == 3 and evidence_sign.FIELD not in payload


def test_the_record_mac_covers_the_signature(rig, signet):
    key = rig.tmp / "record.key"
    key.write_text("unit-test-key-0123456789abcdef", encoding="utf-8")
    _, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), "--record-key-file", str(key))
    assert record_mac.matches(payload, key.read_bytes())
    payload[evidence_sign.FIELD]["signature"] = "00"
    assert not record_mac.matches(payload, key.read_bytes())


def _stopped_unsigned(rig, code, payload, *words):
    assert code == 4 and payload["decision"] == "ERROR" and payload["verdict"] is None, payload["reason"]
    assert payload[evidence_sign.FIELD] is None
    for word in ("not signed", "The Judge was not asked", *words):
        assert word in payload["reason"], payload["reason"]
    assert _note(rig) == "old note\n"


def test_a_signet_that_stopped_ends_the_run_before_the_judge_is_asked_and_puts_the_tree_back(rig):
    s = Signet()
    try:
        s.proc.send_signal(signal.SIGKILL)
        s.proc.wait()
        assert s.socket.exists()
        code, payload, _ = _run(rig, "--sign-evidence", str(s.socket), judge="it_seats:Marking")
        _stopped_unsigned(rig, code, payload, "did not answer")
    finally:
        s.close()


@pytest.mark.parametrize("kw", [dict(purpose="another-purpose"), dict(uids=[os.getuid() + 12345])])
def test_a_signet_that_refuses_ends_the_run(rig, kw):
    s = Signet(**kw)
    try:
        code, payload, _ = _run(rig, "--sign-evidence", str(s.socket), judge="it_seats:Marking")
        _stopped_unsigned(rig, code, payload, "SIGNET did not sign")
    finally:
        s.close()


def test_a_program_of_another_account_at_the_socket_is_sent_nothing(rig, signet):
    code, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), "--signet-uid", str(os.getuid() + 1))
    _stopped_unsigned(rig, code, payload, "nothing was sent")


def test_a_confined_judge_cannot_ask_signet_for_a_signature(rig, signet):
    code, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), judge="it_seats:Reaching",
                            env={"X": str(signet.socket)})
    assert payload["verdict"]["decision"] == "INSUFFICIENT" and code == 3, payload["verdict"]
    assert signet.log.read_text().count('"warden-evidence"') == 1  # Warden's own request and no other


@pytest.mark.parametrize("extra,kw,words", [
    (("--no-isolation",), {}, "--no-isolation"),
    ((), {"judge": None}, "no Judge is seated"),
])
def test_what_signing_needs_is_checked_before_anything_runs(rig, signet, extra, kw, words):
    code, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), *extra, **kw)
    assert code == 2 and payload["decision"] == "USAGE_ERROR"
    assert words in payload["reason"] and "Nothing was run" in payload["reason"]


def test_a_missing_socket_a_plain_file_and_a_lone_uid_stop_before_anything_runs(rig):
    plain = rig.tmp / "plain"
    plain.write_text("", encoding="utf-8")
    for extra, words in ((("--sign-evidence", str(rig.tmp / "absent")), "cannot be reached"),
                         (("--sign-evidence", str(plain)), "is not a socket"),
                         (("--signet-uid", "5"), "goes with --sign-evidence")):
        code, payload, _ = _run(rig, *extra)
        assert code == 2 and words in payload["reason"] and "Nothing was run" in payload["reason"]


def test_without_signet_installed_the_reason_says_what_to_install(monkeypatch, tmp_path):
    for name in ("signet.client", "signet.strict"):
        monkeypatch.setitem(sys.modules, name, None)
    with pytest.raises(evidence_sign.EvidenceNotSigned, match=r"warden\[signed\]"):
        evidence_sign.open_signer(tmp_path / "s")


def test_evidence_signet_cannot_carry_is_refused_and_not_guessed_at():
    folder = Path(tempfile.mkdtemp(prefix="sg"))
    listener = socket.socket(socket.AF_UNIX)
    try:
        listener.bind(str(folder / "s"))
        sign = evidence_sign.open_signer(folder / "s")
        for bad in ({"x": 1.5}, {"x": 2 ** 60}, {"x": "\ud800"}, {"x": object()}):
            with pytest.raises(evidence_sign.EvidenceNotSigned, match="cannot be written"):
                sign(bad, "run-1", "a..b")
    finally:
        listener.close()
        shutil.rmtree(folder)


def test_the_sandbox_is_available_here_so_the_confinement_tests_mean_something():
    assert sandbox.unavailable() is None

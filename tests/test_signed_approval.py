"""Signed approvals: only a person holding an approver's key can make a run `human_operator`.

These tests use real SSH keys and the real `ssh-keygen`. They hold the line the terminal challenge could not: an
agent that can type into a terminal, read files and name anyone still can not approve its own change without the
approver's key, cannot reuse an approval for anything else, and cannot quietly add its own key to the list.
"""

import json
import os
import subprocess
from argparse import Namespace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from warden import cli as cli_module
from warden import signed_approval as sa
from warden.authorization import SIGNATURE, Unauthorized, grant
from warden.cli import main

from test_horsemen_circuit import cli, measured  # noqa: F401  (fixtures)

RUN = {"operation": "transform", "subject": "/work/repo", "scope": "code", "reason": "fix the README",
       "revision": "a" * 40}


def _key(folder: Path, name: str, passphrase: str = "") -> Path:
    key = folder / name
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", passphrase, "-C", name, "-f", str(key)], check=True)
    return key


def _sign(key: Path, file: Path, namespace: str = sa.NAMESPACE) -> Path:
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-n", namespace, "-f", str(key), str(file)], check=True,
                   capture_output=True)
    return file.with_name(file.name + ".sig")


@pytest.fixture
def setup(tmp_path, monkeypatch):
    keys = tmp_path / "keys"
    keys.mkdir()
    signers = tmp_path / "config" / "allowed_signers"
    monkeypatch.setenv("WARDEN_ALLOWED_SIGNERS", str(signers))
    william = _key(keys, "william")
    sa.init_list("william", (keys / "william.pub").read_text(encoding="utf-8"))
    return Namespace(tmp=tmp_path, keys=keys, signers=signers, william=william)


def _request(setup, name="req.txt", approver="william", minutes=30, now=None, **over):
    fields = dict(RUN, **over)
    path = setup.tmp / name
    path.write_text(sa.make_request(approver=approver, minutes=minutes, now=now, **fields), encoding="utf-8")
    return path


def _check(setup, path, approver="william", **over):
    return sa.check(path, approver=approver, **dict(RUN, **over))


def test_a_signature_by_the_listed_key_makes_the_grant_human(setup):
    req = _request(setup)
    _sign(setup.william, req)
    answer = _check(setup, req)
    assert answer.ok and answer.key.startswith("SHA256:")
    auth = grant("william", "transform", RUN["subject"], "code", RUN["reason"], verified_by=SIGNATURE,
                 approver_key=answer.key)
    assert auth.authority == "human_operator" and auth.approver_key == answer.key


def test_a_signed_approval_is_used_once(setup):
    req = _request(setup)
    _sign(setup.william, req)
    assert _check(setup, req).ok
    second = _check(setup, req)
    assert not second.ok and "already used" in second.why


@pytest.mark.parametrize("field,value", [("operation", "audit"), ("subject", "/work/other"), ("scope", "documentation"),
                                         ("reason", "something else"), ("revision", "b" * 40)])
def test_an_approval_for_anything_else_does_not_hold(setup, field, value):
    req = _request(setup)
    _sign(setup.william, req)
    answer = _check(setup, req, **{field: value})
    assert not answer.ok and field in answer.why


def test_an_approval_signed_for_another_name_does_not_hold(setup):
    req = _request(setup)
    _sign(setup.william, req)
    assert not _check(setup, req, approver="alan").ok


def test_the_agents_own_key_is_not_on_the_list(setup):
    agent = _key(setup.keys, "agent")
    req = _request(setup)
    _sign(agent, req)
    answer = _check(setup, req)
    assert not answer.ok and "does not check" in answer.why


def test_an_edited_request_does_not_hold(setup):
    req = _request(setup)
    _sign(setup.william, req)
    req.write_text(req.read_text(encoding="utf-8").replace("fix the README", "delete everything"), encoding="utf-8")
    assert not _check(setup, req, reason="delete everything").ok


def test_an_expired_or_overlong_approval_does_not_hold(setup):
    old = datetime.now(timezone.utc) - timedelta(hours=2)
    req = _request(setup, now=old, minutes=30)
    _sign(setup.william, req)
    answer = _check(setup, req)
    assert not answer.ok and "expired" in answer.why
    with pytest.raises(sa.ApprovalError):
        sa.make_request(approver="william", minutes=sa.MAX_MINUTES + 1, **RUN)


def test_no_signature_file_does_not_hold(setup):
    req = _request(setup)
    assert not _check(setup, req).ok


def test_a_locked_key_can_not_sign_without_its_passphrase(setup):
    locked = _key(setup.keys, "locked", passphrase="only-the-person-knows-this")
    req = _request(setup)
    env = {k: v for k, v in os.environ.items() if k not in {"SSH_ASKPASS", "DISPLAY", "SSH_AUTH_SOCK"}}
    env["SSH_ASKPASS_REQUIRE"] = "never"
    done = subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-n", sa.NAMESPACE, "-f", str(locked), str(req)],
                          stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=30,
                          start_new_session=True)   # no controlling terminal: nobody to type the passphrase
    assert done.returncode != 0 and not req.with_name(req.name + ".sig").exists()


def test_a_hand_edited_list_is_not_trusted(setup):
    agent = _key(setup.keys, "agent")
    with open(setup.signers, "a", encoding="utf-8") as fh:
        fh.write("agent " + " ".join((setup.keys / "agent.pub").read_text(encoding="utf-8").split()[:2]) + "\n")
    req = _request(setup, approver="agent")
    _sign(agent, req)
    answer = _check(setup, req, approver="agent")
    assert not answer.ok and "changed outside" in answer.why


def _new_list(setup, *names):
    path = setup.tmp / "new_signers"
    lines = [f"{n} " + " ".join((setup.keys / f"{n}.pub").read_text(encoding="utf-8").split()[:2]) for n in names]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_a_new_list_signed_by_a_listed_key_is_accepted(setup):
    _key(setup.keys, "backup")
    new = _new_list(setup, "william", "backup")
    assert sa.update_list(new, _sign(setup.william, new, sa.LIST_NAMESPACE)) == ["william", "backup"]
    assert sa.list_problem(setup.signers) == ""


def test_a_new_list_signed_only_by_a_newcomer_is_refused(setup):
    agent = _key(setup.keys, "agent")
    new = _new_list(setup, "william", "agent")
    with pytest.raises(sa.ApprovalError):
        sa.update_list(new, _sign(agent, new, sa.LIST_NAMESPACE))
    assert "agent" not in setup.signers.read_text(encoding="utf-8")


def test_an_approval_signature_can_not_change_the_list(setup):
    _key(setup.keys, "backup")
    new = _new_list(setup, "william", "backup")
    with pytest.raises(sa.ApprovalError):
        sa.update_list(new, _sign(setup.william, new, sa.NAMESPACE))    # signed for the wrong purpose


def test_the_first_list_is_written_once(setup):
    with pytest.raises(sa.ApprovalError):
        sa.init_list("agent", (setup.keys / "william.pub").read_text(encoding="utf-8"))


def test_without_ssh_keygen_nothing_is_approved(setup, monkeypatch):
    req = _request(setup)
    _sign(setup.william, req)
    monkeypatch.setattr(sa.shutil, "which", lambda name: None)
    answer = _check(setup, req)
    assert not answer.ok and "ssh-keygen" in answer.why


def test_a_signed_approval_that_does_not_hold_refuses_the_grant(setup, tmp_path):
    req = _request(setup)          # never signed
    args = Namespace(approval=req, authorize="william", reason=RUN["reason"])
    with pytest.raises(Unauthorized, match="signed approval does not hold"):
        cli_module._verification(args, "transform", RUN["subject"], "code", tmp_path)


def test_the_command_line_end_to_end_a_real_signature_reaches_approved(cli, monkeypatch, capsys):  # noqa: F811
    keys = cli.tmp / "keys"
    keys.mkdir()
    william = _key(keys, "william")
    monkeypatch.setenv("WARDEN_ALLOWED_SIGNERS", str(cli.tmp / "signers" / "allowed_signers"))
    assert main(["approvers", "init", str(keys / "william.pub"), "--name", "william"]) == 0
    req = cli.tmp / "approval.txt"
    assert main(["approval-request", "tagteam", str(cli.target), "--authorize", "william", "--reason",
                 "cli receipt", "--out", str(req)]) == 0
    _sign(william, req)
    capsys.readouterr()
    out = cli.tmp / "receipt.json"
    code, payload, _ = cli("--receipt", str(out), "--approval", str(req))
    receipt = json.loads(out.read_text(encoding="utf-8"))
    assert code == 0 and payload["decision"] == "ACCEPT"
    assert receipt["authority_source"] == "human_operator" and receipt["final_verdict"] == "APPROVED"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(keys / "william.pub")], capture_output=True, text=True,
                                 check=True).stdout.split()[1]
    assert fingerprint in receipt["authority_provenance"]        # the receipt names the key that signed


def test_the_command_line_refuses_a_run_whose_approval_was_for_another_reason(cli, monkeypatch, capsys):  # noqa: F811
    keys = cli.tmp / "keys"
    keys.mkdir()
    william = _key(keys, "william")
    monkeypatch.setenv("WARDEN_ALLOWED_SIGNERS", str(cli.tmp / "signers" / "allowed_signers"))
    assert main(["approvers", "init", str(keys / "william.pub"), "--name", "william"]) == 0
    req = cli.tmp / "approval.txt"
    assert main(["approval-request", "tagteam", str(cli.target), "--authorize", "william", "--reason",
                 "a different reason", "--out", str(req)]) == 0
    _sign(william, req)
    capsys.readouterr()
    code, payload, _ = cli("--approval", str(req))
    assert code == 5 and payload["decision"] == "REFUSED" and "reason" in payload["reason"]
    assert (cli.target / "NOTE.md").read_text(encoding="utf-8") == "old\n"

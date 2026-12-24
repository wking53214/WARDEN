"""The Judge checks the signature before it decides: real SIGNET, real JUDGE, real loop, and what an attacker would try.

The runs through the command have both seats confined and leave the instruments out, so their best verdict is INSUFFICIENT.
The runs through `TagTeam` stand the instruments in (as in test_real_judge_loop.py), so an ACCEPT and a REJECT are reached.
Needs the `signed` extra and the pinned Judge; CI installs both, and a skip fails CI."""
from __future__ import annotations

import argparse
import dataclasses
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("signet", reason="needs the signed extra")
SignedJudge = pytest.importorskip("judge.signed_seat", reason="needs the pinned Judge").SignedJudge

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakes import FakeDrafter  # noqa: E402
from test_cli_integration import _note, rig  # noqa: E402,F401  (the real-CLI rig)
from test_evidence_sign import Signet, _run, signet  # noqa: E402,F401
from test_real_judge_loop import DEAD, _auth, _found, _repo, measured  # noqa: E402,F401
from test_stack_option import _stack  # noqa: E402

import warden.tagteam as tagteam  # noqa: E402
from warden import cli, evidence_sign  # noqa: E402

STRICT = evidence_sign.SIGNED_JUDGE


def _registry(s: Signet) -> Path:
    s.verify(b"", b"")  # writes the registry file
    return s.root / "registry.json"


def _options(s: Signet) -> tuple[str, ...]:
    return ("--sign-evidence", str(s.socket), "--evidence-registry", str(_registry(s)), "--evidence-root-key", s.root_hex)


# -- through the command, both seats confined ---------------------------------------------------------

def test_a_confined_judge_checks_the_signature_and_then_decides_as_the_ordinary_judge(rig, signet):
    code, checked, err = _run(rig, *_options(signet), judge=STRICT)
    _, plain, _ = _run(rig, judge="judge.seat:Judge")
    assert checked["verdict"] == plain["verdict"] and code == 3, err
    assert not any("cannot be trusted" in r for r in checked["verdict"]["reasons"])
    assert checked["versions"]["seats"]["judge"]["spec"] == STRICT and checked["versions"]["seats"]["judge"]["isolated"]


def test_that_judge_approves_nothing_when_the_run_did_not_ask_for_signing(rig):
    code, payload, _ = _run(rig, judge=STRICT)
    assert code == 3 and payload["verdict"]["decision"] == "INSUFFICIENT"
    assert "not signed" in payload["verdict"]["reasons"][0]


def test_signing_without_the_judge_being_told_whom_to_trust_approves_nothing_either(rig, signet):
    _, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), judge=STRICT)
    assert payload["verdict"]["decision"] == "INSUFFICIENT" and "not signed" in payload["verdict"]["reasons"][0]


def test_a_judge_that_cannot_check_is_refused_before_anything_runs(rig, signet):
    code, payload, _ = _run(rig, *_options(signet), judge="judge.seat:Judge")
    assert code != 0 and payload["decision"] == "SEAT_NOT_LOADED"
    assert "decide_signed" in payload["reason"] and STRICT in payload["reason"]
    assert _note(rig) == "old note\n"


def test_what_the_judge_is_to_trust_is_checked_before_anything_runs(rig, signet):
    registry, other = _registry(signet), Signet()
    try:
        elsewhere = _registry(other)
        sign, root = ("--sign-evidence", str(signet.socket)), ("--evidence-root-key", signet.root_hex)
        plain = rig.tmp / "plain"
        plain.write_text("{}", encoding="utf-8")
        for extra, words in (
            ((*sign, "--evidence-registry", str(registry)), "go together"),
            ((*sign, *root), "go together"),
            (("--evidence-registry", str(registry), *root), "goes with --sign-evidence"),
            ((*sign, "--evidence-registry-min-version", "2"), "goes with --evidence-registry"),
            ((*_options(signet), "--evidence-registry-min-version", "0"), "at least 1"),
            ((*_options(signet), "--evidence-registry-min-version", "99"), "cannot be trusted"),
            ((*sign, "--evidence-registry", str(rig.tmp / "absent"), *root), "is not a file"),
            ((*sign, "--evidence-registry", str(plain), *root), "cannot be trusted"),
            ((*sign, "--evidence-registry", str(elsewhere), *root), "cannot be trusted"),
            ((*sign, "--evidence-registry", str(registry), "--evidence-root-key", signet.root_hex.upper() + "A"), "64"),
        ):
            code, payload, _ = _run(rig, *extra, judge=STRICT)
            assert code == 2 and payload["decision"] == "USAGE_ERROR", (extra, payload["reason"])
            assert words in payload["reason"] and "Nothing was run" in payload["reason"], (extra, payload["reason"])
    finally:
        other.close()


def test_a_registry_without_the_purpose_is_refused_before_anything_runs(rig, signet):
    other = Signet(purpose="another-purpose")
    try:
        out = other.root / "registry.json"
        subprocess.run([sys.executable, "-m", "signet", "registry", "--config", str(other.config), "--out", str(out)],
                       check=True, capture_output=True)
        code, payload, _ = _run(rig, "--sign-evidence", str(signet.socket), "--evidence-registry", str(out),
                                "--evidence-root-key", other.root_hex, judge=STRICT)
        assert code == 2 and "does not list the purpose" in payload["reason"]
    finally:
        other.close()


def test_a_stack_folder_seats_the_judge_that_insists_only_when_the_judge_is_to_check(tmp_path):
    stack = _stack(tmp_path / "stack")
    for registry, wanted in ((None, "judge.seat:Judge"), (Path("r"), STRICT)):
        args = argparse.Namespace(path=tmp_path, stack=stack, evidence_registry=registry, stack_manifest=None, cns=None,
                                  drafter=None, judge=None, finisher=None, ghost_root=None, swizzle_root=None,
                                  assay_root=None)
        _, problem = cli._resolve_stack(args)
        assert not problem and args.judge == wanted


# -- through the loop, instruments stood in -----------------------------------------------------------

def _team(s: Signet, sign=None, judge=None):
    trust = evidence_sign.read_trust(_registry(s), s.root_hex, 1)
    return tagteam.TagTeam(drafter=FakeDrafter(steps=("one\n",)), judge=judge or SignedJudge(), assay_floor=3,
                           ghost_tools_root=Path("."), swizzle_root=Path("."), assay_root=Path("."),
                           evidence_signer=sign or evidence_sign.open_signer(s.socket), evidence_trust=trust)


def _go(root: Path, team):
    return team.run(root, authorization=_auth(root, "documentation"), findings=_found((DEAD,)))


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "p"
    root.mkdir()
    return _repo(root)


def test_a_signed_run_can_be_accepted(project, measured, signet):
    result = _go(project, _team(signet))
    assert result.decision == "ACCEPT" and result.verdict.decision == "ACCEPT", result.reason
    assert (project / "NOTE.md").read_text(encoding="utf-8") == "one\n"


def test_signed_evidence_of_harm_is_rejected_and_the_tree_put_back(project, measured, signet, monkeypatch):
    monkeypatch.setattr(tagteam, "governor_attacks",
                        lambda **kw: ({"scenario": "a", "severity": "high", "status": "violated"},))
    result = _go(project, _team(signet))
    assert result.verdict.decision == "REJECT" and result.decision == "JUDGE_REJECTED", result.reason
    assert (project / "NOTE.md").read_text(encoding="utf-8") == "old\n"


def _unapproved(result, words):
    assert result.decision != "ACCEPT" and result.verdict.decision == "INSUFFICIENT", result.reason
    assert "cannot be trusted" in result.verdict.reasons[0] and words in result.verdict.reasons[0], result.verdict


def test_an_attack_with_no_signature_is_refused(project, measured, signet):
    _unapproved(_go(project, _team(signet, sign=lambda evidence, run, change: {})), "not signed")


def test_an_attack_that_changes_the_evidence_after_signing_is_refused(project, measured, signet):
    class InBetween(SignedJudge):
        def decide_signed(self, package, *rest):
            package["evidence"]["suite_after"]["passed"] += 1
            return super().decide_signed(package, *rest)

    _unapproved(_go(project, _team(signet, judge=InBetween())), "changed after it was signed")


@pytest.mark.parametrize("which", ["run", "change"])
def test_an_attack_that_shows_an_old_signature_again_is_refused(project, measured, signet, which):
    """The signer answers with a genuine signature over this very evidence, made for another run or change."""
    real = evidence_sign.open_signer(signet.socket)

    def old(evidence, run, change):
        return real(evidence, "run-old" if which == "run" else run, "aa..bb" if which == "change" else change)

    _unapproved(_go(project, _team(signet, sign=old)), f"signed for another {which}")


def test_an_attack_signed_by_another_signet_is_refused(project, measured, signet):
    other = Signet()
    try:
        _unapproved(_go(project, _team(signet, sign=evidence_sign.open_signer(other.socket))), "changed after it was signed")
    finally:
        other.close()


def test_the_judge_is_handed_the_evidence_the_record_prints_and_never_the_plain_call(project, measured, signet):
    seen = []

    class Watching(SignedJudge):
        def decide(self, evidence):
            raise AssertionError("the plain call was used")

        def decide_signed(self, package, *rest):
            seen.append((package, rest))
            return super().decide_signed(package, *rest)

    result = _go(project, _team(signet, judge=Watching()))
    (package, rest), = seen
    assert package["evidence"] == json.loads(json.dumps(dataclasses.asdict(result.evidence)))
    assert {k: package[k] for k in ("binding", "signature")} == result.evidence_signature
    assert package["binding"] == {"run": rest[3], "change": rest[4]}


def test_trust_without_a_signer_or_a_judge_that_checks_cannot_be_built(signet):
    from judge.seat import Judge
    trust = evidence_sign.read_trust(_registry(signet), signet.root_hex, 1)
    for given in (dict(judge=SignedJudge()), dict(judge=Judge(), evidence_signer=lambda *a: {})):
        with pytest.raises(ValueError, match="evidence_trust"):
            tagteam.TagTeam(drafter=None, evidence_trust=trust, **given)

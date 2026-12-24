"""Optional: have SIGNET sign the evidence Warden hands the Judge, naming the run and the change it is for.

WHAT IS SIGNED
    The label `warden-evidence-signature/1` and a newline, then the canonical JSON of
    `{"binding": {"change": ..., "run": ...}, "evidence_sha256": ...}`. The digest is the SHA-256 of the evidence's
    own canonical JSON (`signet.strict.canonical`: sorted keys, no spaces, ASCII), as the run record prints it. The
    digest is signed and not the evidence because SIGNET takes at most 1 MiB in one message. JUDGE's
    `judge/signed.py` implements the same rule on the reading side.

WHAT THE BINDING SAYS
    `run` is a random name made for this run. `change` is `BASE..FINAL`: Warden's digests of the tree before the run and
    of the tree the Judge is asked about, the same digests the claim row carries. So an honest signature made for one
    change does not fit another.

WHO CHECKS IT
    With `--evidence-registry` and `--evidence-root-key`, the Judge in the loop: it is handed the signed package and
    not the plain evidence, through a method only a Judge that insists on signatures has (`decide_signed`). The loop
    tells it the run and the change, not the signer, so a signer that answers with an old signature is caught.
    Without those options the signature is only recorded, and `judge decide` can check it afterwards.

WHEN IT CANNOT SIGN
    The run ends as ERROR before the Judge is asked, and the tree is put back. Evidence is never handed on unsigned once
    signing was asked for.

WHAT IT DOES NOT DO
    It holds no key: SIGNET does, and decides from the account asking whether to sign. Any program of that account that
    can reach SIGNET's socket can ask too, so a signature says that account asked, not that Warden did. Seats and a
    Python suite cannot reach the socket while they are confined, which is why signing is refused with `--no-isolation`.
    It does not say the evidence is true.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

#: SIGNET's purpose for evidence, and the label every byte string signed for it starts with.
PURPOSE = "warden-evidence"
LABEL = b"warden-evidence-signature/1\n"
#: The run record field that holds the binding and the signature. Present only when signing was asked for.
FIELD = "evidence_signature"

#: What the loop calls with (evidence, run, change): the binding and the signature, or `EvidenceNotSigned`.
Signer = Callable[[Mapping[str, Any], str, str], dict[str, Any]]
#: The method of a Judge that decides on signed evidence only, and the Judge a `--stack` folder seats for it.
JUDGE_METHOD = "decide_signed"
SIGNED_JUDGE = "judge.signed_seat:SignedJudge"


@dataclass(frozen=True)
class Trust:
    """What the Judge checks the signature against: SIGNET's key registry, as text, the root key that must have signed
    it, and the lowest registry version to accept. The person who starts the run gives all three."""

    registry_text: str
    root_key: str
    min_version: int = 1


class EvidenceNotSigned(RuntimeError):
    """The evidence could not be signed. The message says why and never holds evidence."""


def new_run() -> str:
    """A name no other run has."""
    return "run-" + secrets.token_hex(16)


def printed(evidence: Mapping[str, Any]) -> Any:
    """The evidence exactly as the run record's `evidence` reads back: what is signed, and what the Judge is handed."""
    return json.loads(json.dumps(evidence))


def read_trust(registry: Path, root_key: str, min_version: int) -> Trust:
    """`Trust` from the registry file at `registry`. Raises `EvidenceNotSigned` when the Judge could never accept a
    signature with it, so a long run does not start only to end undecided. The Judge checks it all again itself."""
    try:
        from signet.registry import RegistryError, load_registry
    except ImportError:
        raise EvidenceNotSigned("SIGNET is not installed (install warden[signed])") from None
    path = Path(registry).expanduser()
    try:
        if not path.is_file():
            raise EvidenceNotSigned(f"the key registry {str(path)!r} is not a file")
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise EvidenceNotSigned(f"the key registry {str(path)!r} cannot be read ({type(err).__name__})") from None
    if not re.fullmatch(r"[0-9a-f]{64}", root_key):
        raise EvidenceNotSigned("the root key must be 64 lower-case hexadecimal characters")
    if min_version < 1:
        raise EvidenceNotSigned("the lowest accepted registry version must be at least 1")
    try:
        purposes = load_registry(text, root_key, min_version=min_version).purposes
    except RegistryError as err:
        raise EvidenceNotSigned(f"the key registry cannot be trusted: {err}") from None
    if purposes.get(PURPOSE) != LABEL:
        raise EvidenceNotSigned(f"the key registry does not list the purpose {PURPOSE!r} with Warden's label")
    return Trust(text, root_key, min_version)


def open_signer(socket_path: Path, uid: Optional[int] = None) -> Signer:
    """A signer for one run, backed by the SIGNET listening at `socket_path` (run by the account `uid`, when given).

    Raises `EvidenceNotSigned` when it is already clear that nothing could be signed. SIGNET itself is not asked here:
    every request it gets is written to its log."""
    try:
        from signet.client import SignetError, signer
        from signet.strict import FormatError, canonical
    except ImportError:
        raise EvidenceNotSigned("SIGNET is not installed (install warden[signed])") from None
    path = Path(socket_path).expanduser()
    try:
        is_socket = stat.S_ISSOCK(path.stat().st_mode)
    except OSError as err:
        raise EvidenceNotSigned(f"SIGNET's socket {str(path)!r} cannot be reached ({type(err).__name__})") from None
    if not is_socket:
        raise EvidenceNotSigned(f"{str(path)!r} is not a socket")
    if uid is not None and uid < 0:
        raise EvidenceNotSigned("the account number given for SIGNET is not one")
    ask = signer(path, PURPOSE, expected_uid=uid)

    def sign(evidence: Mapping[str, Any], run: str, change: str) -> dict[str, Any]:
        binding = {"run": run, "change": change}
        try:
            digest = hashlib.sha256(canonical(printed(evidence))).hexdigest()
            signature = ask(LABEL + canonical({"binding": binding, "evidence_sha256": digest}))
        except SignetError as err:
            raise EvidenceNotSigned(f"SIGNET did not sign: {err}") from None
        except (FormatError, TypeError, ValueError) as err:
            raise EvidenceNotSigned(f"it cannot be written in the form SIGNET signs ({type(err).__name__})") from None
        return {"binding": binding, "signature": signature.hex()}

    return sign

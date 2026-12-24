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
import secrets
import stat
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

#: SIGNET's purpose for evidence, and the label every byte string signed for it starts with.
PURPOSE = "warden-evidence"
LABEL = b"warden-evidence-signature/1\n"
#: The run record field that holds the binding and the signature. Present only when signing was asked for.
FIELD = "evidence_signature"

#: What the loop calls with (evidence, change): the binding and the signature, or `EvidenceNotSigned`.
Signer = Callable[[Mapping[str, Any], str], dict[str, Any]]


class EvidenceNotSigned(RuntimeError):
    """The evidence could not be signed. The message says why and never holds evidence."""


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
    run = "run-" + secrets.token_hex(16)

    def sign(evidence: Mapping[str, Any], change: str) -> dict[str, Any]:
        binding = {"run": run, "change": change}
        try:
            printed = json.loads(json.dumps(evidence))  # exactly what the record's `evidence` reads back as
            digest = hashlib.sha256(canonical(printed)).hexdigest()
            signature = ask(LABEL + canonical({"binding": binding, "evidence_sha256": digest}))
        except SignetError as err:
            raise EvidenceNotSigned(f"SIGNET did not sign: {err}") from None
        except (FormatError, TypeError, ValueError) as err:
            raise EvidenceNotSigned(f"it cannot be written in the form SIGNET signs ({type(err).__name__})") from None
        return {"binding": binding, "signature": signature.hex()}

    return sign

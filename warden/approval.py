"""Checking that a person, not a process, approved a change.

Until this module a grant carried only a name. Anything that could type `--authorize "Claude Code agent"`
(or any other name that is not on Warden's short list of seats) produced a receipt reading
`authority_source: human_operator`. The name was never checked, and the receipt said it was.

What changed: a grant is `human_operator` only when `confirm_on_terminal` returned "terminal", that is, when
somebody answered a fresh, random challenge on the controlling terminal. Anything else is an
`unverified_claim`, the receipt says so, and a run with an unverified approver can not reach APPROVED.

What this does NOT do: it is not a signature. A process that owns a pseudo-terminal can answer the challenge, so
since signed approvals (`warden.signed_approval`) a terminal answer is recorded as "terminal" but no longer makes a
grant `human_operator`: only a signature does. The challenge is still asked when no signed approval is given.
"""

from __future__ import annotations

import os
import secrets
from typing import Optional


#: What `Authorization.verified_by` holds after a person answered on the terminal.
TERMINAL = "terminal"


def confirm_on_terminal(actor: str, operation: str, subject: str, reason: str,
                        tty_path: str = "/dev/tty", _ask=None) -> str:
    """"terminal" if a person typed the challenge shown on the controlling terminal, else "".

    The challenge is read from the terminal device itself, never from stdin, so a pipe, a here-document or
    a script's stdin cannot answer it. With no controlling terminal (CI, a service, most agent shells) the
    result is "": the approval stays an unverified claim. `tty_path` and `_ask` exist for tests.
    """
    code = secrets.token_hex(3)
    prompt = (f"\nWarden: approve this change?\n  approver  : {actor}\n  operation : {operation}\n"
              f"  subject   : {subject}\n  reason    : {reason}\n"
              f"Type  approve {code}  to confirm, anything else refuses: ")
    try:
        answer = _ask(prompt) if _ask is not None else _read_tty(prompt, tty_path)
    except OSError:
        return ""
    if answer is None:
        return ""
    return TERMINAL if answer.strip() == f"approve {code}" else ""


def _read_tty(prompt: str, tty_path: str) -> Optional[str]:
    fd = os.open(tty_path, os.O_RDWR | os.O_NOCTTY)
    try:
        if not os.isatty(fd):
            return None
        os.write(fd, prompt.encode("utf-8", "replace"))
        line = b""
        while not line.endswith(b"\n") and len(line) < 256:
            chunk = os.read(fd, 1)
            if not chunk:
                break
            line += chunk
        return line.decode("utf-8", "replace")
    finally:
        os.close(fd)


def describe(actor: str, verified_by: str, key: str = "") -> str:
    """Words for a receipt or a log: who approved and how well that is known."""
    if verified_by == "signature":
        return f"approved by {actor}, signed with key {key or 'unknown'}"
    if verified_by == TERMINAL:
        return (f"name given as {actor!r}, confirmed on a terminal; NOT verified (a terminal answer is not a "
                "signature)")
    return f"name given as {actor!r}; NOT verified (no signed approval)"


#: Warden's decision, as the verdict a receipt carries. Only a plain ACCEPT is approved.
FINAL_VERDICTS = {"ACCEPT": "APPROVED"}


def provenance(authorization) -> str:
    """The `authority_provenance` of a grant: `describe` over its approver, so it names the approver's key fingerprint
    when the approval was signed. The receipt and the record's claim row both take it from here."""
    return describe(authorization.actor, authorization.verified_by, authorization.approver_key)


def final_verdict(decision: str, authorization) -> str:
    """The `final_verdict` a run's decision becomes under `authorization`. An unverified approver can not carry a change
    to APPROVED. The receipt and the record's claim row both take it from here, so the two can not drift apart."""
    verdict = FINAL_VERDICTS.get(decision, decision)
    if verdict == "APPROVED" and authorization.authority != "human_operator":
        verdict = "REQUIRES_HUMAN_REVIEW"
    return verdict

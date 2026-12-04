"""Signed approvals: proving that a person, not a process, approved a change.

THE PROBLEM
    `warden.approval` asks for a fresh code on the terminal. That stops "type any name", but a program that owns a
    pseudo-terminal can read the code and answer it, so an agent driving a shell can still approve its own change.

WHAT THIS DOES
    A person approves by signing a short request with their own SSH key (`ssh-keygen -Y sign`). The request names
    the approver, the operation, the subject, the scope, the reason, the git revision of the folder, and an expiry
    time. Warden rebuilds every field from the run it is about to make, refuses a request that differs in any of
    them, then has `ssh-keygen -Y verify` check the signature against Warden's list of approvers. Only then does the
    grant say `human_operator`. A signature is used once.

    The key is what makes this hold. Kept in a file locked with a passphrase only the person knows (or on a
    hardware key that needs a touch), it cannot be used by a program that does not have the passphrase, even one
    that can read every file and drive every terminal the person owns.

THE APPROVER LIST
    `allowed_signers` (the standard SSH format: one `name key` line per approver) lives at
    `$WARDEN_ALLOWED_SIGNERS`, or `~/.config/warden/allowed_signers`. It is written only by `warden approvers`:
    `init` writes the first one; after that `update` accepts a new list only when it is signed by a key already on
    the current list. Next to the list Warden keeps its SHA-256 (`allowed_signers.sha256`); a list that does not
    match it was edited by hand, and no approval is checked against it.

WHAT THIS DOES NOT DO
    A program with the person's full shell can still rewrite both the list and its digest file, or Warden's own
    code. That is not stopped on the machine. It is made visible off it: every signed grant records the approving
    key's fingerprint, and a receipt whose fingerprint is not the person's published key is not their approval.
    The passphrase must never be typed where an agent can read it (a chat, or a terminal an agent is driving).
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

#: What every request file starts with, and the SSH signature namespace for approvals of a change.
DOMAIN = "warden-approval/1"
NAMESPACE = "warden-approval"
#: The SSH signature namespace for a new approver list. A signature for one namespace never verifies for the other.
LIST_NAMESPACE = "warden-approvers"
#: Field order in a request. Every field is one line, `name: value`.
FIELDS = ("approver", "operation", "subject", "scope", "reason", "revision", "expires")
#: How long a request may live. A longer one is refused, so an old signature can not be saved up for later.
DEFAULT_MINUTES = 30
MAX_MINUTES = 24 * 60
#: Who may be named: what an `allowed_signers` principal can hold without quoting.
_PRINCIPAL = re.compile(r"^[A-Za-z0-9._@+-]{1,64}$")
_GOOD = re.compile(r"with \S+ key (SHA256:[A-Za-z0-9+/=]+)")
_TIMEOUT = 30


class ApprovalError(RuntimeError):
    """A signed approval was asked for and could not be made or checked. Nothing is approved."""


@dataclass(frozen=True)
class Checked:
    """The answer for one request: `key` is the approving key's fingerprint, set only when the signature held."""

    ok: bool
    why: str
    key: str = ""


# ---------------------------------------------------------------- where things live

def signers_path() -> Path:
    """The approver list Warden checks against."""
    env = os.environ.get("WARDEN_ALLOWED_SIGNERS", "").strip()
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME", "").strip() or str(Path.home() / ".config")
    return Path(base) / "warden" / "allowed_signers"


def _digest_path(signers: Path) -> Path:
    return signers.with_name(signers.name + ".sha256")


def _used_path(signers: Path) -> Path:
    return signers.with_name(signers.name + ".used")


def _ssh_keygen() -> str:
    found = shutil.which("ssh-keygen")
    if not found:
        raise ApprovalError("ssh-keygen was not found. Install OpenSSH (the openssh-client package) to sign and "
                            "check approvals.")
    return found


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- the request

def revision_of(folder: Path) -> str:
    """The git commit the folder is at, or "none" when it is not a git checkout (the request then binds no commit)."""
    try:
        out = subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"], capture_output=True, text=True,
                             timeout=_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        return "none"
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40,64}", sha) else "none"


def _check_value(name: str, value: str) -> str:
    value = str(value)
    if not value.strip():
        raise ApprovalError(f"the {name} of an approval can not be empty")
    if any(ch in value for ch in "\r\n\x00"):
        raise ApprovalError(f"the {name} of an approval must be one line")
    return value


def check_principal(actor: str) -> str:
    """The approver's name as the approver list holds it: letters, digits and `. _ @ + -`, no spaces."""
    if not _PRINCIPAL.fullmatch(actor or ""):
        raise ApprovalError(f"{actor!r} can not be an approver name for a signed approval: use the name from the "
                            "approver list (letters, digits and . _ @ + -, no spaces), for example wking53214")
    return actor


def request_text(*, approver: str, operation: str, subject: str, scope: str, reason: str, revision: str,
                 expires: str) -> str:
    """The exact text a person signs. Warden builds the same text from the run, so nothing in it can be swapped."""
    values = {"approver": check_principal(approver), "operation": operation, "subject": subject, "scope": scope,
              "reason": reason.strip(), "revision": revision, "expires": expires}
    lines = [DOMAIN] + [f"{k}: {_check_value(k, values[k])}" for k in FIELDS]
    return "\n".join(lines) + "\n"


def make_request(*, approver: str, operation: str, subject: str, scope: str, reason: str, revision: str,
                 minutes: int = DEFAULT_MINUTES, now: Optional[datetime] = None) -> str:
    if not 1 <= int(minutes) <= MAX_MINUTES:
        raise ApprovalError(f"an approval may last from 1 to {MAX_MINUTES} minutes, not {minutes}")
    now = now or datetime.now(timezone.utc)
    expires = (now + timedelta(minutes=int(minutes))).replace(microsecond=0).isoformat()
    return request_text(approver=approver, operation=operation, subject=subject, scope=scope, reason=reason,
                        revision=revision, expires=expires)


def parse_request(text: str) -> dict:
    lines = text.split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    if not lines or lines[0] != DOMAIN or len(lines) != len(FIELDS) + 1:
        raise ApprovalError("the file is not a Warden approval request")
    out = {}
    for name, line in zip(FIELDS, lines[1:], strict=True):
        prefix = f"{name}: "
        if not line.startswith(prefix):
            raise ApprovalError(f"the approval request has no {name} line where one belongs")
        out[name] = line[len(prefix):]
    return out


# ---------------------------------------------------------------- the approver list

def list_problem(signers: Path) -> str:
    """Why the approver list can not be used, or "" when it can."""
    if not signers.is_file():
        return (f"there is no approver list at {signers}. Run `warden approvers init` once, with your public key, "
                "to make it")
    pin = _digest_path(signers)
    if not pin.is_file():
        return f"the approver list at {signers} has no digest file, so it was not written by `warden approvers`"
    if pin.read_text(encoding="utf-8").strip() != _sha256(signers.read_bytes()):
        return (f"the approver list at {signers} was changed outside `warden approvers` (its digest does not match). "
                "No approval is checked against it")
    return ""


def _write_list(signers: Path, data: bytes) -> None:
    signers.parent.mkdir(parents=True, exist_ok=True)
    for path, payload in ((signers, data), (_digest_path(signers), (_sha256(data) + "\n").encode())):
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(payload)
        os.replace(tmp, path)


def _check_list_text(data: bytes) -> list[tuple[str, str]]:
    """The (name, key type) of every line of an approver list, or an error naming the first bad line."""
    rows = []
    for n, line in enumerate(data.decode("utf-8", "strict").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3 or "," in parts[0] or "*" in parts[0] or "?" in parts[0]:
            raise ApprovalError(f"line {n} of the approver list is not `name key-type key`, one plain name per line")
        check_principal(parts[0])
        rows.append((parts[0], parts[1]))
    if not rows:
        raise ApprovalError("the approver list names nobody")
    return rows


def init_list(name: str, public_key: str, signers: Optional[Path] = None) -> Path:
    """Write the first approver list. Refused when one exists: a change after that goes through `update_list`."""
    signers = signers or signers_path()
    if signers.exists() or _digest_path(signers).exists():
        raise ApprovalError(f"an approver list already exists at {signers}. Change it with `warden approvers "
                            "update`, signed by a key on it")
    key = public_key.strip().split()
    if len(key) < 2:
        raise ApprovalError("that is not an SSH public key (expected `key-type key [comment]`)")
    data = f"{check_principal(name)} {key[0]} {key[1]}\n".encode()
    _check_list_text(data)
    _write_list(signers, data)
    return signers


def update_list(new_list: Path, signature: Path, signers: Optional[Path] = None) -> list[str]:
    """Replace the approver list with `new_list`, only when `signature` is a signature of it by a key on the
    current list. Returns the names on the new list."""
    signers = signers or signers_path()
    problem = list_problem(signers)
    if problem:
        raise ApprovalError(problem)
    data = new_list.read_bytes()
    rows = _check_list_text(data)
    if not signature.is_file():
        raise ApprovalError(f"there is no signature at {signature}. Sign the new list with "
                            f"`ssh-keygen -Y sign -n {LIST_NAMESPACE} -f YOUR_KEY {new_list}`")
    tool = _ssh_keygen()
    found = subprocess.run([tool, "-Y", "find-principals", "-s", str(signature), "-f", str(signers)],
                           capture_output=True, text=True, timeout=_TIMEOUT, check=False)
    names = found.stdout.split() if found.returncode == 0 else []
    if not names:
        raise ApprovalError("the new list is not signed by a key on the current approver list")
    for name in names:
        res = subprocess.run([tool, "-Y", "verify", "-f", str(signers), "-I", name, "-n", LIST_NAMESPACE,
                              "-s", str(signature)], input=data, capture_output=True, timeout=_TIMEOUT, check=False)
        if res.returncode == 0:
            _write_list(signers, data)
            return [r[0] for r in rows]
    raise ApprovalError("the signature does not check for the new list (it was made for other bytes, or for "
                        "another purpose)")


# ---------------------------------------------------------------- checking one approval

def check(request_file: Path, *, approver: str, operation: str, subject: str, scope: str, reason: str,
          revision: str, signers: Optional[Path] = None, now: Optional[datetime] = None,
          consume: bool = True) -> Checked:
    """Whether `request_file` (signed in `request_file`.sig) approves exactly this run. Never raises for a bad
    approval: the answer says why it does not hold."""
    signers = signers or signers_path()
    now = now or datetime.now(timezone.utc)
    signature = request_file.with_name(request_file.name + ".sig")
    try:
        data = request_file.read_bytes()
        fields = parse_request(data.decode("utf-8", "strict"))
        expected = parse_request(request_text(approver=approver, operation=operation, subject=subject, scope=scope,
                                              reason=reason, revision=revision, expires=fields["expires"]))
    except (OSError, UnicodeDecodeError) as e:
        return Checked(False, f"the approval request could not be read ({type(e).__name__})")
    except ApprovalError as e:
        return Checked(False, str(e))
    for name in FIELDS:
        if fields[name] != expected[name]:
            return Checked(False, f"the approval was signed for a different {name} ({fields[name]!r}, this run is "
                                  f"{expected[name]!r})")
    try:
        expires = datetime.fromisoformat(fields["expires"])
    except ValueError:
        return Checked(False, "the approval's expiry is not a date and time")
    if expires.tzinfo is None:
        return Checked(False, "the approval's expiry has no time zone")
    if now >= expires:
        return Checked(False, f"the approval expired at {fields['expires']}")
    if expires - now > timedelta(minutes=MAX_MINUTES):
        return Checked(False, f"the approval lasts longer than {MAX_MINUTES} minutes from now")
    problem = list_problem(signers)
    if problem:
        return Checked(False, problem)
    if not signature.is_file():
        return Checked(False, f"there is no signature at {signature}")
    sig_bytes = signature.read_bytes()
    used = _used_path(signers)
    mark = _sha256(sig_bytes)
    if used.is_file() and mark in used.read_text(encoding="utf-8").split():
        return Checked(False, "this signed approval was already used; sign a new request")
    try:
        res = subprocess.run([_ssh_keygen(), "-Y", "verify", "-f", str(signers), "-I", approver, "-n", NAMESPACE,
                              "-s", str(signature)], input=data, capture_output=True, timeout=_TIMEOUT, check=False)
    except ApprovalError as e:
        return Checked(False, str(e))
    except (OSError, subprocess.SubprocessError) as e:
        return Checked(False, f"the signature could not be checked ({type(e).__name__})")
    if res.returncode != 0:
        return Checked(False, f"the signature does not check: it was not made by {approver}'s key on the approver "
                              "list over this request")
    found = _GOOD.search(res.stdout.decode("utf-8", "replace") + res.stderr.decode("utf-8", "replace"))
    key = found.group(1) if found else "unknown"
    if consume:
        used.parent.mkdir(parents=True, exist_ok=True)
        with open(used, "a", encoding="utf-8") as fh:
            fh.write(mark + "\n")
    return Checked(True, f"signed by {approver} with key {key}", key)

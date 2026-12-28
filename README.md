# Warden

*Formerly Elegant. Renamed in October 2026; the role is unchanged.*

The discipline of change.

**In plain words.** Warden is a command line tool for the person who owns a code project and wants a proposed change checked before it is allowed to stay. You give it a project folder, a change and the name of the person who approves it. It runs the project's own tests before and after, rescans with an inspector (ghost_tools), asks a separate judge (Judge) for a verdict, and undoes the change if anything fails. It prints one JSON record, and only exit code 0 means the change was accepted. It works on Python projects, and on Rust projects through `cargo test`. To do real work it needs checkouts of its four sibling repositories (see ROLE IN THE CIRCUIT).

Warden decides whether a change to code may be made, whether it stands once
made, and what is recorded about it. It does not decide what makes code
beautiful. That work lived in [Burnish](https://github.com/wking53214/burnish),
which plugs into Warden through one small interface; Burnish is released from the circuit by owner ruling (2026-10-29)
and still works on its own.

It is not a formatter, not a linter, not a beauty scorer, and not an automatic
rewriting bot. Nothing is written without a named human.


## WHAT THIS IS

A governor, and the only component authorized to apply changes within the assurance circuit. It runs a loop. Ghost
Tools reports what is wrong, and a change enters. The general way in is the claim seat (`--claim-commit` or `--claim-diff`): a real
change from any actor, which Warden proposes once and then nothing. A Drafter is an optional extra proposer, not a requirement.
Warden then asks, in
order: did a person grant this, are SWIZZLE's own proofs sound, is the target's
test suite green, did it stay green after the change, and does Ghost agree
nothing new appeared. Any "no" stops the change or puts it back. The loop
cycles until nothing is left to propose (or a cycle limit is
hit). A Finisher is optional and outside the circuit: Burnish was released, and nothing seats one unless you pass `--finisher`. Where one is seated, Warden then hands the code to it once, together with the facts it measured (the suite result and what Ghost still reports), so the Finisher counts and detects nothing itself. The Finisher beautifies the code and writes the final README. The Finisher's change goes through
the same gate.

The circuit is five repositories: ghost_tools (observes), SWIZZLE and ASSAY (instruments that attack the governor and grade the detector), JUDGE (decides ACCEPT, REJECT or INSUFFICIENT, which Warden reports as a hold) and WARDEN (applies, measures, refuses, puts the tree back). DRAFTER, BURNISH and WATCHER_MCU are released from the circuit by owner ruling (2026-10-29): not seats, nothing deleted, each still works on its own. CNS holds the contracts. See STACK.md.

Version `1.4.0` (seat contract `"1"`, unchanged). The history of every release is in
[CHANGELOG.md](CHANGELOG.md); the design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the exit codes in
[docs/EXIT_CODES.md](docs/EXIT_CODES.md). The repositories that pin Warden pin it by full commit SHA, not by
tag: Judge (its `warden` test extra) and the released Drafter and Burnish name the commit in `pyproject.toml`; ASSAY (its `consumers` CI job), SWIZZLE (its CI) and the released WATCHER_MCU check that commit out in CI; and CNS's `contracts/warden-stack.json` names it too. Release tags exist up to `v0.12.0`, and one more, `v0.16.5` (created 2026-11-05 on commit `8f808d9`); `v0.8.0` and `v0.9.0` also exist, as does `v1.0.0` (see below; checked 2026-12-09); the `0.13.x` releases are not
tagged, and `0.14.0` is not tagged either, nor are `0.15.0`, `0.15.1`, `0.16.0`, `0.16.1`, `0.16.2`, `0.16.3`, `0.16.4`, `0.16.6`, `0.17.0`, `0.18.0`, `0.19.0` and `0.20.0`. From 1.0.0 every release is tagged: the owner creates each tag on the commit that merges the release pull request, and `v1.0.0` exists, as do `v1.1.0` (on `2a0de6d`, checked 2026-12-21), `v1.2.0` (on `cfb7c72`, checked 2026-12-23) and `v1.3.0` (on `1a2bd3b`, checked 2026-12-28); `v1.4.0` is created by the owner on the commit that merges the 1.4.0 release pull request, so it does not exist until then. The older `v0.10.0` tag does not match its tree (it points at a tree whose `__version__` is `0.9.0`). The `v1.0.0` tag is on `0339c09`, which requires CNS v4.0.0. Every one of those places pins the same commit, `1a2bd3b` (the `v1.3.0` tag), which reports `1.3.0` and requires CNS v4.5.1 (each file read on its `main` on 2026-12-28); none of them pins the `1.4.0` code on this `main` yet, and the `v1.0.0` tag is left where it is (decided 2026-11-20). Tagging is
the owner's decision.

## ROLE IN THE CIRCUIT

Warden sits in an assurance circuit of five repositories. It is the governor: the only part that writes, and only after a named human approves.

| Part | Repository | Role |
|---|---|---|
| Answer key | ASSAY | Supplies known failure modes with independently known answers |
| Inspector | ghost_tools | Observes the target and reports defects |
| Adversary | SWIZZLE | Proves its own planted defects, and attacks Warden's governance rules |
| Governor | Warden | Enforces human approval, measures the test suite, requires rescan, restores rejected changes |
| Evidence evaluator | Judge | Reads the run's evidence and returns ACCEPT, REJECT, or INSUFFICIENT |

The table above matches the authoritative one in [STACK.md](STACK.md). The circuit is an assurance layer, not the orchestrator path. What backs each main claim, and what does not, is in [docs/VERIFICATION.md](docs/VERIFICATION.md). CNS holds the shared interoperability contracts and is not a decision-making seat. See [STACK.md](STACK.md) for the full description.

## WHAT THE HUMAN GRANT IS, AND WHAT WARDEN DOES NOT GOVERN

`--authorize NAME` is authorization supplied to Warden: a named person says "I approve this change". It is not authentication. Warden does not check that the name is really that person (any text works), so the boundary rests on who is allowed to run the command. The name alone is only an `unverified_claim` in the receipt: only a signed approval (`--approval FILE`, checked against Warden's list of approvers) makes the grant `human_operator`; in the horsemen circuit an unverified grant cannot carry a change to APPROVED, and the verdict becomes REQUIRES_HUMAN_REVIEW. Warden is not a complete sandbox, and what it confines depends on how it is run. By default (since 0.20.0) the Drafter, the Finisher and the Judge each run in their own program, and so does the target's own pytest suite, closed in by the operating system (Linux Landlock file rules and a seccomp filter): they can read the project and their own code, write only to a scratch folder (the suite may also write three cache folders inside the project), and use no network. On a machine that cannot give those limits the run is refused; it is not run open. With `--no-isolation` the target's tests and the seats run with the user's own access, and the claim seat and a Cargo suite are never confined.

Warden does not:

- govern the orchestrator path of the owner's wider library (≡TACK); it is an assurance layer beside that path;
- replace CNS, which supplies shared contracts and makes no decisions;
- prove who a human is from a supplied name;
- guarantee isolation of untrusted code (the Drafter, the Finisher and the Judge are each run in their own confined program by default since 0.20.0, and so is the target's own pytest suite, unless `--no-isolation` is given; the claim seat and a Cargo suite are not confined);
- certify its own instruments (ghost_tools, SWIZZLE, ASSAY) or its own Judge's verdict;
- guarantee that a change that passes every check is correct (the `mutate` check is declined by design).

## WHERE THIS FITS

Warden belongs to the assurance circuit: five repositories that check changes to code. Their jobs: ASSAY is the answer key, ghost_tools is the inspector, SWIZZLE is the adversary that tests the others, Warden is the governor, and Judge is the evidence evaluator that gives the verdict.

- **Warden receives** a proposed change (through the claim seat, or from an optional Drafter), the inspector's findings from ghost_tools, the proofs and attacks from SWIZZLE, and the answer-key score from ASSAY.
- **Warden hands on** the measured evidence to Judge, and one JSON record (and optionally a receipt) to the person who ran it.
- **Place in ≡TACK.** ≡TACK is the owner's whole library of repositories. The circuit sits in its assurance layer, beside the orchestrator path and not on it (see [STACK.md](STACK.md)). Warden is not shared infrastructure: only the circuit uses it, ASSAY's `consumers` CI job runs ASSAY's consumer tests against it, and the released Drafter and Burnish still import its data shapes.

## CNS CONNECTION

CNS is the repository that holds the shared row shapes the circuit repositories agree on.

- **This repository's side:** `warden/suite.py` is the file CNS's connection list (`contracts/cns-links.json` in CNS) names for Warden. Five more modules (`swizzle`, `tagteam`, `roles`, `epistemic`, `models`) also import CNS rows. CNS is required, not optional, and is pinned at the tag `v4.5.1`.
- **CNS's side:** `contracts/warden-stack.json` in CNS carries Warden.
- **List status:** two-way (checked against CNS commit `03eca66` on 2026-11-10, and again against CNS `main` `ebfa813` on 2026-12-10).
- **Built, tested, used:** the connection is built. The tests pass with CNS installed (`tests/test_cns_strict.py` and the pin checks in `tests/test_docs.py`). Every normal run uses it: each run builds a CNS suite row and reads CNS finding, attack and seat rows. In the connection list, Drafter and Burnish point to CNS's `contracts/released-seats.json`, which lists all three released seats; WATCHER_MCU's entry still points to `cns_composition/watcher_oath.py` in CNS, which is CNS's to update.

## AUTHORITY, TRUST AND FAILURE BEHAVIOR

How the jobs are kept apart in this repository (the text above and `docs/LIMITS.md` hold the detail):

- **Policy and authorization.** A named person, supplied as `--authorize NAME`. Warden does not authenticate the name; only a signed approval (`--approval FILE`) makes the grant `human_operator`, otherwise it is an `unverified_claim`.
- **Evaluation.** Shared by two seats. Judge returns ACCEPT, REJECT or INSUFFICIENT from the run's evidence. Warden makes the run's decision itself ([STACK.md](STACK.md)): it refuses or stops a run on its own checks before any Judge is asked (a missing or refused grant, SWIZZLE proofs that do not hold, a suite that is not green), and it can lower a Judge's ACCEPT, to a hold when a check did not run or a claimed commit removes code, and to REJECT when Ghost scores under the ASSAY floor. The one thing Warden cannot do alone is say a plain ACCEPT: with no Judge seated a run ends `ACCEPT_UNVERIFIED` at best.
- **Enforcement.** Warden is the only seat that writes. It applies a change, measures the target's tests before and after, requires a rescan, and puts the tree back if a check fails. Its writes are gated by the human grant.
- **Evidence generation.** Warden's JSON run record, and an optional receipt. Verification of that evidence is the reader's job. The record is unsigned unless Warden is given a key (`--record-key-file FILE` or `--record-key-env NAME` on `tagteam`): then the record carries a `record_mac`, an HMAC-SHA256 of the whole record (every field except `record_mac`, as sorted compact ASCII JSON, `warden/record_mac.py`), and a reader that holds the same key can check it (`watcher narrate --verify`). Without a key no MAC is written, the record is exactly what it always was, and nothing about it is verified. The MAC is a shared-key check: it shows the record was not changed since a holder of the key wrote it, not which holder. Early-stop records (a usage error, a refusal) carry no MAC. The chronicle file is unsigned. **The receipt is not covered by `record_mac`, with or without a key:** `--receipt FILE` writes a separate file that carries no MAC and no signature, so an edited receipt (its `final_verdict`, say) cannot be detected by Warden. Since 1.2.0 the run record's claim row carries the receipt's two facts, `authority_provenance` (who approved, with the approver's key fingerprint when the approval was signed) and `final_verdict`, worked out by the same code as the receipt's, so a record whose `record_mac` checks covers both. A reader who needs a checked statement should check the run record's `record_mac` and read those two fields there, not in the receipt file, and should get a receipt only from a place they trust. With `--sign-evidence SOCKET` (since 1.3.0, needs the `signed` extra) Warden has [SIGNET](https://github.com/wking53214/SIGNET) sign the Judge's evidence before the Judge is asked, and the record carries `evidence_signature`: the run and change it was signed for, and the signature. If SIGNET cannot be asked or refuses, the run ends as ERROR and nothing stands. `{"binding": ..., "evidence": ..., "signature": ...}`, put together from the record, is the package `judge decide --expect-run --expect-change` checks. With `--evidence-registry FILE --evidence-root-key HEX` as well, the Judge in the loop checks it before it decides: it must be `judge.signed_seat:SignedJudge` (JUDGE, not released yet; `--stack` seats it), it is handed only the signed evidence, and anything that does not check out is INSUFFICIENT, never ACCEPT (`docs/LIMITS.md` says what this does not catch).
- **Fail behavior.** Missing Ghost is treated as unknown, never clean. A SWIZZLE attack that did not run holds the run as `ACCEPT_UNVERIFIED`. Only exit code 0 means accepted. Declined Ghost checks are listed in the record, so a plain ACCEPT is not a claim that every check ran.
- **Bypass conditions.** Anyone who can run the command can supply any name. `--reuse-chronicle-suite` trusts an editable file. The target's own tests run with the user's access when `--no-isolation` is given (a Cargo suite and the claim seat always do). A forged hub passed with `--cns` is accepted. All of these are in `docs/LIMITS.md`.

Checked 2026-11-17 at commit `26d8128` (EXECUTED, Python 3.13 on Linux with Landlock). The whole suite, run the way CI's `pytest` job runs it (`ASSAY_ROOT` set, the pinned Judge installed, `WARDEN_FAIL_ON_SKIP=1`), passed with nothing skipped; it took about twelve minutes on a two-core machine. That is an older run. On 2026-12-09 at commit `2ba9296` (Python 3.13, `ssh-keygen` not installed, no Judge seat and no ASSAY checkout) `pytest` collected 1399 tests: 1361 passed, 16 skipped, 2 failed and 20 errors, and every failure and error came from the missing `ssh-keygen` that the signed-approval tests call; it took about thirteen minutes. That run is not the CI configuration, so it does not show the suite passing at this commit. `ruff check .` and `mypy` reported nothing. `tools/circuit_smoke.py --real-judge`, against live checkouts of ghost_tools, SWIZZLE and ASSAY at the commits the `circuit` CI job pins, passed: the real Judge returned ACCEPT for a one-line README change, and an edit to a test file ended held as `ACCEPT_UNVERIFIED` with the tree put back. A direct probe of the suite confinement: a test that wrote a file outside the project and a test that opened a network socket both failed when confined, and both passed with confinement off. Not run by the author: CI, Python 3.11 and 3.12, a Cargo target. CI itself ran on `main` at `fad7933` on 2026-12-09 (run 48415218199 of the `tests` workflow): `lint`, `extras`, `pytest` on 3.11, 3.12 and 3.13, `circuit` and `assay-latest` all succeeded.

## LICENSE

Apache-2.0, copyright William N. King (see `LICENSE` and `NOTICE`).

## HOW TO INSTALL AND RUN

Python 3.11, 3.12 or 3.13. The only runtime dependency is `cns`, installed from GitHub at the tag `v4.5.1`. Dated record: on 2026-10-22 (Warden 0.13.x, before the roster change of 2026-10-29) the first two blocks of commands below were run as written in a fresh virtual environment on Python 3.12 (from a clone of this repository), and `pip check` reported no broken requirements. That says nothing about later versions; CI installs the package on every push.

```
git clone https://github.com/wking53214/WARDEN.git
cd WARDEN
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
warden --version
pip check
```

Ghost Tools is optional. `pip install -e '.[ghost,dev]'` adds it, pinned to the commit in [STACK.md](STACK.md); without it `warden.ghost` still reads Ghost JSON produced elsewhere and treats a missing Ghost as unknown, never as clean.

Do not run `pip install warden` or `pip install cns`. On PyPI those names belong to other projects (checked 2026-10-22), not to this stack, so a bare install fetches someone else's code. Install from a checkout as above, or from the git URL. `tests/test_docs.py::test_no_document_tells_a_reader_to_install_a_bare_name_from_pypi` fails if a document in this repository says otherwise.

Observe only, which writes nothing (run it inside any clean git repository; with no Drafter named it can only look):

```
warden tagteam /path/to/a/clean/git/repository
echo $?
```

That prints one JSON document with `decision` `INCONCLUSIVE` and exits `6`, because nothing can be proposed and the instruments were not named. A governed run needs the whole circuit: see "The whole circuit in one command" below and [STACK.md](STACK.md). To exercise the circuit end to end without a project of your own, run `tools/circuit_smoke.py` (it builds a scratch repository, runs `warden tagteam` against live ghost_tools, SWIZZLE and ASSAY checkouts and the real Judge, and exits 0 only if every expectation holds):

```
python tools/circuit_smoke.py --ghost-tools DIR --swizzle DIR --assay DIR --real-judge
```

It needs the Judge installed (`pip install --no-deps` of the pinned JUDGE commit in STACK.md), and numpy and matplotlib installed normally (the versions CI uses are in `.github/workflows/tests.yml`). Install them with their own dependencies (`pip install numpy matplotlib`): ASSAY's answer key needs matplotlib's own dependencies (Pillow and the rest), and installed with `--no-deps` only 56 of the key's 60 claims are proven, so the key is NOT PROVEN and Ghost is not graded.

To run the tests, the linter and the type checker from a checkout:

```
pip install -e '.[dev]'
pip install --no-deps "git+https://github.com/wking53214/JUDGE@<the JUDGE commit in STACK.md>"
ASSAY_ROOT=/path/to/an/ASSAY/checkout WARDEN_FAIL_ON_SKIP=1 pytest -q -rs
ruff check .
mypy
```

Count the tests with `pytest --collect-only -q`; this README states no count, because a number written here goes stale. A test skips when something it exercises is absent: the live ASSAY registry (`ASSAY_ROOT`), the real Judge seat (`judge.seat`) and `cargo`. `WARDEN_FAIL_ON_SKIP=1` turns any skip into a failure, as CI does.

## THE COMMANDS

`warden --help` lists six commands (checked 2026-12-28, version 1.4.0):

| Command | What it does |
|---|---|
| `warden tagteam PATH` | The main loop: observe, propose, apply, re-inspect until converged, then finish once. Writes the project only with a human grant. |
| `warden keep PATH --digest D` | Applies one held `ACCEPT_UNVERIFIED` result, only with a human grant for that digest. |
| `warden audit PATH` | Writes `WARDEN_AUDIT.md`: Ghost findings under durable IDs. |
| `warden chronicle DIR` | Prints a chronicle folder's chain of runs, in order. |
| `warden approval-request KIND PATH` | Writes the request a person signs to approve one run (`KIND` is `tagteam`, `keep` or `audit`). |
| `warden approvers show\|init\|update` | Shows, starts or changes the list of keys that may sign approvals. |

## SIGNED APPROVALS NEED OPENSSH

A signed approval is made and checked with `ssh-keygen` (`-Y sign` by the approver, `-Y verify` by Warden), so the `openssh-client` package, or any OpenSSH that provides `ssh-keygen`, must be installed wherever approvals are signed or checked. Without it Warden stops with the error "ssh-keygen was not found" (`warden/signed_approval.py`), and the signed-approval tests in `tests/test_signed_approval.py` fail on a machine without it (seen 2026-12-09: 2 failures and 20 errors, all from the missing program). The steps to make the approver list and sign a request are in [docs/LIFECYCLE.md](docs/LIFECYCLE.md). A run with only `--authorize NAME` needs no OpenSSH, and its grant stays an `unverified_claim`.

## EXIT CODE VERSUS REQUIRES_HUMAN_REVIEW

These are two separate things. The exit code comes from the run's `decision` (table in [docs/EXIT_CODES.md](docs/EXIT_CODES.md)); only 0 means accepted. `REQUIRES_HUMAN_REVIEW` is a `final_verdict` in the production receipt that `--receipt FILE` writes, not a decision, and it has no exit code of its own. The receipt gives it when the run would otherwise be `APPROVED` but the grant is an `unverified_claim` (a typed name or a terminal answer) rather than a signed approval (`warden/horsemen/circuit.py`; `tests/test_approval_verification.py`). Writing the receipt never changes the run's decision or exit code (`warden/cli.py`, `_write_receipt`). So read the `final_verdict` and `authority_provenance`, not only the exit code, to learn whether a person's signed approval stands behind a change, and read them in a verified run record: since 1.2.0 the record's claim row carries both, with the same values as the receipt (`warden/approval.py`; `tests/test_record_receipt_facts.py`), and a record signed with a record key and checked with `watcher narrate --verify` covers them. The receipt itself is still a plain file with no MAC or signature, even when the run record is signed with a record key, so it shows what Warden wrote at the time and proves nothing if someone has had the chance to edit it.

## THE MAIN LIMITS

The full list is in [docs/LIMITS.md](docs/LIMITS.md). The ones to know first:

- `--authorize` takes a name and does not check that it belongs to a real person. The boundary rests on who can run the command.
- With `--no-isolation`, the target's tests and the seats run with your own access. By default they are confined as described above, which is a floor for checked code and not a wall against a determined attacker; the claim seat and a Cargo suite are never confined.
- A change that passes every check can still be wrong: the mutation check is declined by design.
- A weak claim test lets a wrong patch through. The claim test (`--claim-test`) is the claimant's own test. Since 1.4.0 Warden records three facts about it (which changed lines it ran, whether it still passes with each part of the change undone, and how many small wrong variants of the changed lines it catches) and a Judge with the claim-test hardening holds a change whose claim test is weak by those measures; neither checks that it tests what matters, and a claim test written to deceive can make the records look complete. In a blind, pre-registered run on 8 sealed cases, made before those records existed, a weak (gamed) claim test let 6 of 8 wrong patches be accepted; with an honest claim test no bad change was approved. That is 8 cases, one run each, a pass of pre-set criteria and not a rate. See `docs/LIMITS.md`.
- The receipt (`--receipt FILE`) is not covered by `record_mac`, even when a record key is given. Its approver fingerprint and final verdict are also in the record's claim row (1.2.0), which is covered. See `docs/LIMITS.md`.
- A confined suite cannot import a package installed in editable mode from a folder outside its own project. It goes red with a `PermissionError`; since 1.2.0 Warden's reason calls that a refused read of the editable source and names the folder (it used to say "a refused write"). See `docs/LIMITS.md`.
- A plain `ACCEPT` does not mean every Ghost check ran. Declined checks are listed in the run record.
- The loop has been run on scratch projects and on the circuit's own repositories, not on a third-party project ([docs/REGISTRY.json](docs/REGISTRY.json)).
- One human maintainer, with a large share of commits written by an AI assistant, and no independent review recorded.

## DOCUMENTATION MAP

| Read this | To learn |
|---|---|
| [STACK.md](STACK.md) | The authoritative description of the five-seat circuit, and the tested set of sibling commits |
| [docs/VERIFICATION.md](docs/VERIFICATION.md) | What backs each main claim: tested, inspected, demonstrated, unverified |
| [docs/LIFECYCLE.md](docs/LIFECYCLE.md) | How a run works: options, the whole circuit in one command, exit codes, held results, instrument roots, CI |
| [docs/EXIT_CODES.md](docs/EXIT_CODES.md) | The exit codes (generated from the code) |
| [docs/STABILITY_v1.md](docs/STABILITY_v1.md) | What Warden 1.x promises not to change: the command line, exit codes, run record and seat contract (in force from 1.0.0) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The run step by step, and the module table |
| [docs/REFERENCE.md](docs/REFERENCE.md) | Why Warden exists, what it owns and does not own, key concepts |
| [docs/WHAT_WORKS.md](docs/WHAT_WORKS.md) | Each working claim with its test or recorded run |
| [docs/LIMITS.md](docs/LIMITS.md) | What does not work, open defects, ceilings, architectural debt |
| [docs/HISTORY.md](docs/HISTORY.md) | What broke and how it was fixed, CNS pin moves, self-hosting records |
| [docs/RELEASE_1_0_CRITERIA_v1.md](docs/RELEASE_1_0_CRITERIA_v1.md) | What had to be true before Warden was called 1.0.0 (the plan; each item is met, and the live run is row 7 of `docs/REGISTRY.json`) |
| [CHANGELOG.md](CHANGELOG.md) | Every release |

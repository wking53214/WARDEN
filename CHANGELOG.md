# Changelog

All notable changes to Warden. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the version in `warden/__init__.py` (read by `pyproject.toml`) is the single source of truth.
The seat contract (`warden.CONTRACT`) is `"1"` throughout and has not changed.

Release tags exist up to `v0.12.0` (an annotated tag that peels to `72e5745`), and one more, `v0.16.5` (created 2026-11-05 on commit `8f808d9`); `v0.8.0` and `v0.9.0` also exist, and so does `v1.0.0` (on `0339c09`, checked 2026-12-09); the `0.13.x` releases are not tagged, and
`0.14.0` is not tagged either, nor are `0.15.0`, `0.15.1`, `0.16.0`, `0.16.1`, `0.16.2`, `0.16.3`, `0.16.4`, `0.16.6`, `0.17.0`, `0.18.0`, `0.19.0` and `0.20.0`. From 1.0.0 every release is tagged: the owner creates each tag on the commit that merges the release pull request, and `v1.0.0` exists, as do `v1.1.0` (on `2a0de6d`, checked 2026-12-21), `v1.2.0` (on `cfb7c72`, checked 2026-12-23) and `v1.3.0` (on `1a2bd3b`, checked 2026-12-28) and `v1.4.0` (on `a7cb2c6`, checked 2026-12-29; do not pin it, see 1.4.1); `v1.4.1` is created by the owner on the commit that merges the 1.4.1 release pull request, so it does not exist until then. The
older `v0.10.0` tag does not match its tree: it points at a tree whose `__version__` is `0.9.0`. Tagging is the owner's
decision, and the repositories that pin Warden (Judge, and the released Drafter, Burnish and WATCHER_MCU) pin it by full commit SHA, not by tag.

## [Unreleased]

### Added

- `tagteam --approve-skips FILE`: skipped tests the person in `--authorize` approves in advance (the owner's ruling of
  2027-01-02). The Judge no longer holds a code change for them and names them when it accepts. Needs CNS 5.1.0 and a
  ghost_tools with `--declared-skip`, neither released yet; the pins here are not moved.

### Changed

- The CNS pin moves from `v4.5.1` to `v5.0.0` (`728eda653956865dd3032104d355780191fae8de`, a lightweight tag). Every breaking
  change in 5.0.0 is in `cns_composition`, which Warden does not import; the `cns` package is the same but for its version.
- The ghost_tools pin moves from `2a550dd` to `f2ec2f1` (still 1.11.0), whose `cns` extra is also CNS `v5.0.0`: CNS's
  repin refuses a circuit whose repositories pin two CNS releases. The two commits differ only in that pin text, so no
  detector changes. ghost_tools 1.12.0, which does change what is reported, is taken in the entry below.
- The ghost_tools pin moves from `f2ec2f1` (1.11.0) to `6df7689` (1.12.0, after its tag `v1.12.0`), so Ghost's findings change.
  It reports the ten defects SWIZZLE 0.8.13 plants that 1.11.0 missed (SQL built one step back, hollow exception handlers, TLS
  checks off by default, and others), and no longer reports errors raised inside loops, `@overload` signatures or packages that
  are declared in other manifests. Measured on 2026-12-31 with the flags Warden passes, applying the Judge's rule for Ghost's
  findings: of 312 merged changes in 40 repositories of this library, none gains a hold or a rejection and 4 lose a hold; of
  28 CIRCUIT-benchmark patches, none changes. Through Warden and Judge, the ten planted defects went from 1 accepted, 8 held and
  1 rejected (the holds and the rejection for other findings, not the defect) to 1 held and 9 rejected.
  The findings a run recorded before this pin are not comparable with those after it. Ghost's opt-in `--orphan-files` is not used.

### Fixed

- Tests only: `test_a_confined_suite_runs_green_and_leaves_the_tree_as_it_found_it` looked for leftover scratch folders in the machine's shared temp folder, so it failed when another test had one open at that moment (seen on 2026-12-29 with four test workers). It now looks in a temp folder of its own, and for anything left there, not only a scratch folder.

## [1.4.1] - 2026-12-29

`CONTRACT` is still `"1"`. Tagged `v1.4.1` by the owner on the merge commit of this release (see the tag sentence above).
The claim-test hardening that 1.4.0 carried is taken out. The code under `warden/` is that of 1.3.0 except for the version.

### Removed

- **The claim-test hardening (#108), released in 1.4.0.** The owner decided on 2026-12-10 not to ship it, because it
  missed the pass mark set before the test (CIRCUIT-benchmark, `runs/claim-hardening-RESULT.md`, and Addendum 9 of
  `runs/claim-hardening-PREREGISTRATION.md`);
  it was merged on 2026-12-24 without that decision in view. JUDGE took its half out on 2026-12-29 (JUDGE #85), and the
  owner confirmed the same day that Warden's half comes out too. A run no longer records `changed_lines`, `hunk_revert`
  or `mutants`, and no longer makes the extra claim test runs. `warden/claimlines.py` and the five test files added with
  it are removed. The JUDGE that CI installs moves from `c18cfcf266df9b2ce4b627da30fff510e6d95af8` to
  `472903e975c00d61554484ce1c2d30d6290cc29e` (0.29.0, after JUDGE #85). No other test edited.

## [1.4.0] - 2026-12-28

**Do not pin 1.4.0.** It carries work the owner had decided not to ship; 1.4.1 takes it out. The entry below is kept as the record of what the tag holds.

`CONTRACT` is still `"1"`. Tagged `v1.4.0` by the owner on the merge commit of this release (see the tag sentence above).
The release that makes a weak claim test visible. Beside the claim test's counts, Warden records which changed lines the test ran,
whether the test still passes with each part of the change undone, and how many small wrong variants of the changed lines it
catches. The Judge reads the three records and holds a change whose claim test is weak. A run with no claim test is what it was.
The release step edits `tests/test_docs.py` only to allow 1.4 in its tag-sentence guard.

### Added

- **Claim test hardening, A1 to A3 (CIRCUIT-benchmark runs/PLAN-claim-test-hardening.md).** Beside the claim test's counts, the run on the final tree now records three things inside the existing hashed `claim_test` record (no new ledger column), for a Judge that has the same hardening to read: `changed_lines` (per hunk of the change, how many changed executable lines there are and how many the claim test ran; a small line tracer in a second pytest plugin, `warden/claimlines.py`), `hunk_revert` (the claim test run once per hunk on a copy of the final tree with only that hunk put back, at most 12 hunks) and `mutants` (the claim test run on copies with one small mechanical change on a changed line it ran, at most 20, an even fixed sample past that). The target tree is never touched. New cases in `tests/test_claim_lines.py`, `tests/test_claim_revert.py` and `tests/test_claim_mutants.py`; `docs/ARCHITECTURE.md` regenerated for the new module; no test edited.
- **Fixes from the independent review and from a second review, made when the hardening was brought onto main (2026-12-24, finding F-009).** The first review's fixes are step A5 (`tests/test_claim_review_fixes.py`). The second review found two more. The line record a claim run keeps (`executed`) was a field of the suite record, so every run's `suite_before` and `suite_after` gained `"executed": null` and the Judge, which refuses a suite record with a field it does not know, could judge none of them; it is now an attribute outside the record, and the suite record is what it was (A6). The check that the claim test did not edit the target was made after the first claim run only; it is made again after the runs on copies, which an unconfined claim test could use to reach the target (A7). New `tests/test_claim_second_review.py`; no test edited.
- **Known limit of the claim test hardening.** The three records come from running the claim test itself, in the same process as the line tracer and with the run's own settings in reach. A claim test written to deceive can write the line record itself and can tell a copy from the target, so its records can look complete when they are not. The records show that an honest claim test is weak. They do not stop a dishonest one: the claim test is still the claimant's.

### Changed

- **The tested JUDGE moves to the Judge that reads the claim test's three records.** From `219ca8c5ec3653a437ebf5ef5cd611a628ccb930` (0.28.0) to `c18cfcf266df9b2ce4b627da30fff510e6d95af8` (0.29.0, the merge of JUDGE PR #84, 15 commits after the tag `v0.29.0`), in `.github/workflows/tests.yml`, `STACK.md`, `docs/WHAT_WORKS.md` and the version text in `tests/test_docs.py` (`test_the_tested_set_is_the_same_everywhere_it_is_stated`, the one existing test edited, for the pin text it asserts). Why: the Judge pinned here was older than the claim-test hardening, so this repository's CI never ran the three records past the Judge that rules on them. EXECUTED 2026-12-28 with that Judge installed as each job installs it: the `pytest` job's suite, 1492 passed and none skipped (the same count as with the old pin), and the `circuit` job's smoke test passed, with a real ACCEPT and a real hold.
- **Four notes that said no check of the claim test exists are corrected.** `docs/LIMITS.md`, the limits list in `README.md`, `docs/REFERENCE.md` and the claim test line in `docs/WHAT_WORKS.md` said that nothing in Warden or the Judge measures the claim test. They now say what 1.4.0 records and what a Judge with the hardening holds, and keep what is still true: the measures are mechanical, they do not show that the test checks what matters, a claim test written to deceive can make them look complete, and the 6 of 8 figure was measured before the records existed and has not been measured again. Found by the release's review; docs only, no test edited.

## [1.3.0] - 2026-12-23

`CONTRACT` is still `"1"`. Tagged `v1.3.0` by the owner on the merge commit of this release (see the tag sentence above).
The release that can have the Judge's evidence signed through SIGNET and have the Judge check it before it decides. Both are
off unless asked for, and a run without the new options is what it was. The release step edits `tests/test_docs.py` only to
allow 1.3 in its tag-sentence guard.

### Added

- **`tagteam --sign-evidence SOCKET` has SIGNET sign the evidence before the Judge is asked** (step 2 of the Judge's release
  must-have 2, owner's OK of 2026-12-23). The record gains `evidence_signature`: a binding (a random name for the run, and the
  digests of the tree before and after) and SIGNET's signature over the binding and the evidence's SHA-256. If SIGNET is not
  there or refuses, the run ends as ERROR before the Judge is asked and the tree is put back. `--signet-uid UID` names the
  account SIGNET must run as. Refused with `--no-isolation` and without a Judge. New module `warden/evidence_sign.py`, new
  optional extra `signed`, new tests against a real SIGNET in `tests/test_evidence_sign.py`. Without the option nothing
  changes.
- **`tagteam --evidence-registry FILE --evidence-root-key HEX` has the Judge check that signature before it decides** (step 3,
  owner's OK of 2026-12-23). The Judge must be one with `decide_signed` (`judge.signed_seat:SignedJudge`, which `--stack` then
  seats; another is refused before anything runs). It is handed only the signed evidence, and the loop, not the signer, tells
  it the run and the change. A missing, edited, old or untrusted signature is INSUFFICIENT, never ACCEPT.
  `--evidence-registry-min-version N` refuses an older registry. `docs/LIMITS.md` says what this does not catch. New
  `tests/test_evidence_checked.py`: a real SIGNET, the real Judge and the attacks. Without the options nothing changes.

### Changed

- The tested JUDGE moves from `1004385` to `219ca8c5ec3653a437ebf5ef5cd611a628ccb930` (JUDGE PR #79, still 0.28.0), in `.github/workflows/tests.yml`, `STACK.md` and
  `docs/WHAT_WORKS.md`. It adds `judge.signed_seat:SignedJudge`; its rules are unchanged.
- The CNS pin moves from `v4.4.0` to `v4.5.1` (`37e336a9ce82f34c26e4e4d7d9ae9666596b5604`, a lightweight tag). The `cns` package is the same in both but
  for its version string, so no Warden code changes with it. Changed: `pyproject.toml`, the docs and the
  CI comments that state the pin, and the pin text in `tests/test_docs.py`.
- The ghost_tools pin moves from `09612f9` to `2a550dd` (still 1.11.0), whose `cns` extra is also CNS `v4.5.1`: CNS's
  repin refuses a circuit whose repositories pin two CNS releases. Between the two commits only its README, its changelog
  and its CNS pin changed.

## [1.2.0] - 2026-12-21

`CONTRACT` is still `"1"`. Tagged `v1.2.0` by the owner on the merge commit of this release (see the tag sentence above).
The release whose signed run record covers the receipt's approver fingerprint and final verdict (D5, option D, step 1).
It also carries the P4-18 reason fix and the P4-03 test-id fix listed below. No consumer reads the new fields, so nothing needs to repin for it.

### Added

- **The claim row carries `authority_provenance` and `final_verdict` (D5).** The receipt names who approved (with the
  approver's key fingerprint when the approval was signed) and the final verdict, but the receipt has no MAC. The run
  record's claim row now has both, `authority_provenance` after `authorization_id` and `final_verdict` after `decision`,
  worked out by new helpers in `warden/approval.py` (`provenance`, `final_verdict`) that the receipt now uses too, so
  the two can not drift apart. Both are null when the run had no granted authorization, as such a run has no receipt.
  A record signed with a record key therefore covers the approver fingerprint and the final verdict, and
  `watcher narrate --verify` checks them with no change on its side. The receipt itself is still unsigned. Evidence
  signed through SIGNET (the Judge's release must-have 2) is a separate, later project. Additive: the existing keys
  and their order are unchanged, and `cns.run` takes `claim` as a free mapping. New `tests/test_record_receipt_facts.py`;
  the release step edits `tests/test_docs.py` only to allow 1.2 in its tag-sentence guard.

### Fixed

- **A confined suite that cannot read an editable install is told so (P4-18).** When a confined suite went red
  because it could not read a package installed in editable mode (`pip install -e`) from a folder outside the target,
  the reason said "the suite's output shows a refused write". It now says it was a refused read, not a refused write,
  and names the source folder, found from the install's `direct_url.json` and matched in the refusal the output shows.
  Whether the suite is red, and every other reason, is unchanged. New `tests/test_editable_read_reason.py`; no existing
  test was edited.
- **Test ids no longer change between confined suite runs (P4-03).** A confined suite run gets a new random scratch
  folder as `TMPDIR` each time, so a test parametrised by the temp folder carried that folder in its id and was named
  differently on every run. The Judge pairs tests by id, so it read the old id as gone and could REJECT a harmless
  change. The scratch folder is now written as `<scratch>` in the test ids, the failed ids and the skip messages that
  `warden.suite` reports for a confined run. Counts, outcomes and the Judge's rules are unchanged. Unconfined runs
  are unchanged. Test: `tests/test_confined_suite_ids.py`.

## [1.1.0] - 2026-12-11

`CONTRACT` is still `"1"`. Tagged `v1.1.0` by the owner on the merge commit of this release (see the tag sentence above).
The release that can authenticate its run record: the opt-in record MAC from PR #98 (`--record-key-file` and
`--record-key-env` on `tagteam`, the first entry below). It also carries signed approvals, the horsemen workflow
changes and the pin moves made since 1.0.0, each listed below. The release step itself changes no code: the version,
this entry, the tag sentence, and `tests/test_docs.py`, which allows 1.1 in its tag-sentence guard (the only test
edited, and only to say so).

- **Opt-in authentication of the run record (`--record-key-file`, `--record-key-env` on `tagteam`).** Given a key from a file or an environment variable (never from command-line text, never printed or recorded, no default), `tagteam` adds one top-level field, `record_mac`: `hmac-sha256:` and the full 64 hex digits of the HMAC-SHA256 of the rest of the record as sorted compact ASCII JSON (new `warden/record_mac.py`). A reader with the same key, such as `watcher narrate --verify`, can then tell a changed or forged record from the one Warden wrote. Additive: without a key the record bytes, hashes, exit codes and every existing test expectation are unchanged. An unusable key (missing, empty, unreadable, or both options given) stops the run before anything runs, exit 2. Early-stop records carry no MAC. New `tests/test_record_mac.py` and `tests/test_record_mac_cli.py`; no existing test was edited.
- **Only a signed approval makes a run `human_operator` (audit 2026-11, owner decision 2026-12-03).** The terminal
  challenge could be answered by any process that owns a pseudo-terminal, so an agent could still approve its own
  change. New `warden.signed_approval`: the approver signs the exact run (approver, operation, subject, scope,
  reason, the folder's git commit, an expiry of at most 24 hours) with their own SSH key (`ssh-keygen -Y sign`,
  namespace `warden-approval`); `tagteam`, `keep` and `audit` take `--approval FILE`, rebuild every field from the run,
  and refuse (exit 5) a request that differs, has expired, was already used, or is not signed by that name's key on
  the approver list. New commands `warden approval-request` (writes the request) and `warden approvers`
  (`init` once; `update` only with a signature by a key already on the list; a hand-edited list no longer matches its
  digest file and is not trusted). `Authorization` gains `approver_key` (the signing key's fingerprint), and the
  production receipt gains `authority_provenance` (additive; `schema_version` unchanged), which names that key. **Behaviour change:** a terminal answer is still asked for when no `--approval` is
  given and is recorded as `verified_by: "terminal"`, but `authority` is now `unverified_claim` for it, so such a run
  ends `REQUIRES_HUMAN_REVIEW`, not `APPROVED`. Needs `ssh-keygen` (OpenSSH 8.2 or later) to check a signature. New
  `tests/test_signed_approval.py` (22 cases, real keys). Tests edited for this change: in
  `tests/test_approval_verification.py`, the terminal case now expects `unverified_claim` and
  `REQUIRES_HUMAN_REVIEW`, and the APPROVED case uses a signature; `tests/test_horsemen_circuit.py` and
  `tests/test_claim_row.py` use a new `signed_by_person` fixture (or `verified_by="signature"`) in place of
  `confirmed_on_terminal`, which they used to stand for a verified person.

- **Every horsemen workflow is strict by default.** `HorsemenWorkflow()` now defaults to `require_prior_phases=True`,
  so `authorize` refuses a grant until ASSAY, GHOST_INSPECT and SWIZZLE_ADVERSARIAL are on the record, wherever the
  workflow is built (history sweep DR-G9-014 follow-up: the strict check was opt-in, so a caller other than the
  circuit got the old order). A caller that means to skip the phases must now say `require_prior_phases=False`.
  Tests edited (setup only, assertions unchanged): `tests/test_authorization_scope.py::test_workflow_rejects_repository_scope_mismatch_before_edit`
  and the `_flow_to_transform` and `_flow_to_grant` helpers in `tests/test_horsemen_workflow_record.py` (six tests)
  now pass `require_prior_phases=False`, because none of them tests phase order. New case:
  `test_a_workflow_is_strict_by_default`.
- **`Authorization.permits` says where scope is enforced.** Docstring only: scope is checked per edit by
  `guard.scope_allows` and, on the horsemen path, by `ScopedGrant.permits` (history sweep DR-G9-012 reported that
  `permits` ignores scope; the check lives at the edit gate). No behaviour change; no test edited.
- **A horsemen grant is bound to the proposal it approved.** `authorize` records the SHA-256 of the proposal
  (`proposal_digest`, also in the authorization handoff) and `transform` refuses when the proposal or its id changed
  after the grant; phase records are frozen (history sweep DR-G9-006: workflow state was mutable, so a grant was not
  bound to the exact transition it approved). `WorkflowState` itself stays mutable. New cases in
  `tests/test_horsemen_workflow_record.py`; no test edited.
- **The circuit refuses a grant before the earlier phases.** `HorsemenWorkflow(require_prior_phases=True)` refuses
  `authorize` until ASSAY, GHOST_INSPECT and SWIZZLE_ADVERSARIAL are on the record (history sweep DR-G9-014: the
  workflow recorded the phases but did not require them). `receipt_for_run` builds the workflow this way; the default
  stays off so direct callers keep today's behaviour. New cases in `tests/test_horsemen_workflow_record.py`; no test
  edited.
- **A reinspection names the revision it describes.** `HorsemenWorkflow.ingest_findings` takes `repository_sha`;
  the circuit passes the post-change revision, and a reinspection after a transform without one is refused
  (history sweep DR-G9-015: the record stamped every reinspection with the frozen baseline). New
  `tests/test_horsemen_workflow_record.py`. One test edited for this change: in `tests/test_horsemen_circuit.py`,
  `test_the_receipt_records_what_the_handoffs_carried` asserted that every handoff carries the baseline SHA; it now
  asserts that of every handoff but the reinspection, which carries the post-change revision.
- **Judge pin moves to 0.28.0.** The tested JUDGE moves from `c455556` (0.27.2) to `1004385` (0.28.0, Judge PR #69: the missing-package skip exception is removed, so every skipped test holds a code change again), in `.github/workflows/tests.yml`, `STACK.md`, `docs/WHAT_WORKS.md` and `tests/test_docs.py`. No Warden code changed.
- **Judge pin moves to 0.27.2.** The tested JUDGE moves from `0880770` (0.6.0) to `c455556` (0.27.2, Judge PR #68, which requires CNS `v4.4.0`), in `.github/workflows/tests.yml`, `STACK.md`, `docs/WHAT_WORKS.md` and `tests/test_docs.py`. Why: the circuit job and the Judge-seat tests now run against the Judge that ships, which includes the claim test rule. No Warden code changed.
- **Pins move to CNS v4.4.0.** CNS `v4.3.0` to `v4.4.0` (`3c33217`), ghost_tools to `09612f9` (1.11.0), SWIZZLE to `c55b4dc` and ASSAY to `f16c2ec`, in `pyproject.toml`, `.github/workflows/tests.yml` and `STACK.md`. Why: Warden 1.0.0 required CNS `v4.3.0`, so pip could not install it beside a repository that requires `v4.4.0` (WATCHER_MCU). The JUDGE pin is unchanged and moves when Judge's own PR merges.
- **`--claim-test` needs isolation.** With `--no-isolation` it is a usage error: unconfined, a claim test could write
  pytest settings above the target that change how both suite runs collect (the independent review's re-check, S2).
  New case in `tests/test_claim_test.py`; no test edited.
- **Claim test fixes from the independent review of the upgrade** (CIRCUIT-benchmark runs/REVIEW-upgrade.md): the file
  is read once and both runs use those bytes, so the sha256 the Judge is told names what ran (S1); a claim test that
  changes any file of the target, tests included, stops the run as INCONCLUSIVE (S2; it was a source-only check); a
  confined claim test may write nothing in the target, not even its cache folders (S3); the claim result carries
  `xpassed`. The CNS that carries `Evidence.claim_test` is 4.4.0 (4.3.0 on CNS `main` lacks it). New
  `tests/test_claim_test_review_fixes.py`; no test edited. Still open (S6): the Judge pinned for Warden's CI is older
  than the claim test rule, so `tests/test_claim_test.py`'s real-Judge cases pass through there; the pin moves with the
  release.
- **Subtests are named.** pytest reports each unittest `subTest` under its parent's id, so on a project with
  subtests the plugin gave no test names at all (an id repeated), and the Judge could compare nothing by name. A
  subtest is now `<parent id> [subtest <message and parameters>]`, with ` #n` only when a label repeats; the names agree
  with the counts. Found by the held-out re-test of 2026-11-29 (three of four projects lost their names this way). A
  memory address in a parameter's repr (`<function f at 0x7f...>`) is written `at 0x?`, since it differs on every run
  (found by the re-run: the same subtests read as removed and added, and a real fix was REJECTed). New
  `tests/test_subtest_names.py`; no test edited.
- **The claim test keeps the target's `pythonpath`.** `suite.target_pythonpath` reads the `pythonpath` setting from the
  first settings file pytest would use (pytest.ini, .pytest.ini, pyproject.toml, tox.ini, setup.cfg), keeps folders
  inside the target only, and `run_claim_test` writes them into the claim test's own settings. Before, a claim test for a
  src-layout project could not import the code and errored before and after every change. New
  `tests/test_claim_test_settings.py`; no test edited.
- **`--ghost-external PACKAGE`** (repeatable): passed to Ghost as `--external` (ghost_tools 1.11.0), so a guarded
  import of a package the operator declares third-party is not an unchecked boundary gap. The run's notes name the
  packages; only a top-level name is accepted (usage error otherwise). Reason: the CIRCUIT benchmark of 2026-11-29
  found Ghost's boundary gap holding every change on real libraries with optional imports. New
  `tests/test_ghost_external.py`; `docs/STABILITY_v1.md` and `docs/WHAT_WORKS.md` list it; no test edited. The
  pinned ghost_tools (`491b870`) does not know `--external`; the pin moves when ghost_tools releases it.
- **Skip messages.** The pytest runner's result carries `skip_reasons`: for each skipped test (the same ids as
  `test_outcomes`, a collection skip ending " [collect]"; an xfail is not a skip), pytest's own skip message, one line,
  cut to 200 characters. An older or garbled plugin file gives None and the counts stand. Reason: the CIRCUIT
  benchmark of 2026-11-29 found tqdm's skips for missing optional packages holding every change; Judge 0.25.0 reads
  the messages to tell `pytest.importorskip` for a missing package from any other skip. New `tests/test_skip_reasons.py`;
  no test edited.
- **Against Judge 0.23.0 (the claim test rule).** `tests/test_claim_test.py` gains a real-Judge loop: the change with
  a claim test that failed before and passes after is ACCEPT, the same change with no claim test is ACCEPT_UNVERIFIED,
  and a change whose claim test still fails is JUDGE_REJECTED (with an older Judge the case is passed through, not
  skipped). One test edited for this change: `tests/test_real_judge_loop.py::test_every_honest_loop_shape_is_a_plain_accept_from_the_real_judge`
  now expects, when the installed Judge has the rule, that a code-scope loop is held with the missing claim test as the
  Judge's only reason; prose loops and older Judges are checked as before. Consequence to note: Warden's own Drafter
  loop gives no claim test, so under Judge 0.23.0 its code changes are held for a named human.
- **Claim test (`--claim-test FILE`).** With `--claim-diff` or `--claim-commit`, a pytest file that shows what the
  change claims to do. It is not part of the change (a changed test file is held by the Judge): Warden runs it on the
  tree before the change and on the final tree, through the suite runner (`suite.run_claim_test`; its own private
  folder and empty pytest settings; confined under `--isolate-seats`), and hands its sha256 and both results to the
  Judge as `Evidence.claim_test` (CNS 4.4.0; under an older CNS the record notes that the Judge was not told).
  Reason: the CIRCUIT benchmark of 2026-11-29 found a fix, a comment-only patch and a wrong patch all ACCEPTed on one
  bug. New `tests/test_claim_test.py`; `docs/STABILITY_v1.md` and `docs/WHAT_WORKS.md` list the option. One test
  edited for this change: `tests/test_ghost_severity.py::_evidence_without_ghost_severity` now copies each field's
  `kw_only` flag, because the new keyword-only field broke its rebuilt shape; nothing else in it changed.
- **The record names Ghost's declined checks.** When Ghost reports checks as declined (switched off by Warden's
  `--no-*` flags or opt-in and not requested), the run's notes now say so once, with their names, and that a clean
  Ghost result covers only the checks that ran. Declined checks still never reach `unmeasured` and the decision is
  unchanged. Reason: the CIRCUIT benchmark of 2026-11-29 found ACCEPT records with seven declined Ghost checks that
  nothing in the outcome mentioned. New `tests/test_ghost_declined_note.py`; no test edited.
- **Suite results name every test.** The pytest plugin now records each test's id and outcome (`passed`, `failed`,
  `error`, `skipped`, `xfailed`, `xpassed`) and the pytest runner's result carries them as
  `PytestSuiteRun.test_outcomes`, sorted by id. A setup failure is the test's own id; a teardown or collection failure
  gets ` [teardown]` or ` [collect]`, so the names agree with the counts one for one. When an id repeats or there are
  more than 100,000 tests, no names are given (`None`), never a partial list. The plugin's file may now be up to 16 MB
  (was 1 MB). Why: JUDGE 0.16.0 compares the suite before and after by name, so a run that removes one passing test
  and adds another, which keeps every count equal, is rejected. The cargo runner gives no names. The names travel to the Judge in the evidence and appear in the run
  record's `evidence` and `suite_passes`; the claim row leaves them out and keeps the counts, so a row does not grow with
  the suite. Held by `tests/test_suite_test_outcomes.py`. No version change; no other behaviour changed.

- Pin: ghost_tools moves from `491b870` to `fcff0a0` (ghost_tools PR #141: its `main`, whose CNS pin is `v4.3.0`; still 1.10.14), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` and `STACK.md`. Why: the old commit's `cns` extra is `v4.2.0`, so the CNS repository's `stack` job could not install this Warden next to CNS `v4.3.0`. No Warden code changed.
- CNS pin `v4.1.0` -> `v4.2.0` (`670246fe5006ae15757f90e48350f57b53c56414`), which adds `Evidence.edit_sources`; no code change here.
- Pin: ghost_tools moves from `9acd655` to `491b870` (ghost_tools PR #140: its `main` at `bfe70fe` plus its own CNS pin move to `v4.2.0`; still 1.10.14 with unreleased changes listed in its CHANGELOG), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` (the checkout and the `circuit` job's `--expect`) and `STACK.md`. Reason: the `cns` extra of `9acd655` is `v4.1.0`, so the CNS repin canary found the circuit seats on two CNS tags. The header comment of `tests.yml` said the extra of the pinned ghost_tools commit was already `v4.2.0`; that was wrong for `9acd655` and is true for `491b870`. No version change, no code change and no test was edited.

No version change.

### Added

- **The Judge is told where each listed edit came from.** Under a CNS that declares `Evidence.edit_sources` (4.2.0 and later), the Evidence handed to the Judge labels each entry of `changed`, in order, with the number of the cycle whose applied proposal made it or with `"finish"` for the Finisher's edit. Warden already built the list in that order and knew the answer; the Judge could not, so with one applied cycle two listed edits read the same whether the second was the Finisher's or padded in (JUDGE 0.8.0, KNOWN DEFECTS 1). Under CNS `v4.1.0` the field does not exist and nothing changes. The labels reach an isolated Judge through the seat wire unchanged. `tests/test_edit_sources.py` (each test asserts the branch for the installed CNS, so none is skipped).

### Security

- **A typed name no longer earns a `human_operator` receipt.** An outside review approved a credential-shaped change as "Claude Code agent" and the receipt read `authority_source: human_operator`: the approver was a free-text name checked only against a short blocklist. Now `Authorization.verified_by` is set only when someone types a fresh random challenge (`approve <code>`) on the controlling terminal (`warden/approval.py`, read from the tty device, not stdin). Otherwise the receipt says `unverified_claim`, adds an UNKNOWN note, and a run that would be APPROVED becomes REQUIRES_HUMAN_REVIEW. Limit: this is not a signature, since a process that owns a pseudo-terminal can answer. The real fix is a signed approval checked against the HUMANITY/SIGNET roster, which Warden does not yet call.
- **Ghost secret scanning is back on.** The ghost_buster call no longer passes `--no-secrets`. It may surface findings that were hidden before; it has not been run here against a live ghost_tools.

### Added

- **One place names the governed folder.** A separate `governed_folder` field was added on 2026-11-19 beside `versions.target.path`; it was never read by anything, so it is removed again. A reader (WATCHER_MCU) uses `versions.target.path`. CNS's `RunRecord.from_dict` still reads the record (`tests/test_ghost_honesty.py`).

### Changed

- **Pin.** The pin on ghost_tools moves from `801018f` to `9acd655`, the head of its `main` on 2026-11-16 (still
  1.10.14), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` (every job that checks it out and the
  `circuit` job's `--expect`) and `STACK.md`. Reason: ghost_tools' `cns` extra at `801018f` is the CNS v4.0.0 tag and at
  `9acd655` it is v4.1.0, so with the old pin the install file cannot hold ghost-tools and CNS v4.1.0 together, and the
  CNS `stack` job's `seat_pins` check fails on it. No version change, no code change and no test was edited.
- **Pin.** The pin on ghost_tools moves from `572fb31` to `801018f`, the head of its `main` on 2026-11-14 (still
  1.10.14), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` (every job that checks it out and the
  `circuit` job's `--expect`) and `STACK.md`. Reason: the CNS `stack` job's repin check requires the manifest to name
  ghost_tools' head, and `seat_pins` requires Warden's pin to agree with the install file. No version change, no code
  change and no test was edited.
- **Pin.** The pin on ghost_tools moves from `b7c99af` to `572fb31`, the head of its `main` on 2026-11-13 (still
  1.10.14; ghost_tools merged its own CNS v4.0.0 pin move), in `pyproject.toml` (the `ghost` extra),
  `.github/workflows/tests.yml` (every job that checks it out and the `circuit` job's `--expect`) and `STACK.md`.
  Reason: `seat_pins` in the CNS `stack` job reports that Warden's pin and ghost_tools' head disagree, and pip cannot
  install two commits of ghost-tools together. No version change, no code change and no test was edited.

## [1.0.0] - 2026-11-13

`CONTRACT` is still `"1"`. Tagged `v1.0.0` by the owner on the merge commit of this release (see the tag sentence above).
The first release that makes promises about what it will not change. No code differs from 0.20.0.

### What 1.0.0 promises

- Four things are public and stay stable through 1.x: the command line, the exit codes, the run record and the seat
  contract. [docs/STABILITY_v1.md](docs/STABILITY_v1.md) lists each one and what is not promised, such as message
  wording and the Python modules inside the package. `tests/test_stability.py` fails if the page and the code disagree.

### What changed since 0.19

- Isolation is on by default (0.20.0): the Drafter, Finisher and Judge each run in their own limited process, and the
  target's test suite runs closed in the same way. `--no-isolation` turns it off and puts a warning in the record.

### What to change when upgrading

- A machine that cannot give the limits (not Linux, or no Landlock) refuses the run: use `--no-isolation`.
- A Rust (Cargo) target is refused until it can be confined: use `--no-isolation`.
- A test suite that writes outside a scratch folder and the three cache folders goes red, with the reason in the
  record. It never passes.

### Evidence

- One live run on TIE, a repository outside the circuit, is row 7 of `docs/REGISTRY.json`: Warden 0.20.0, isolation by
  default, the real Judge 0.6.0 reading the Finisher field, ACCEPT, TIE's 195 tests green before and after. The first
  attempt was refused on 5 stale entries in TIE's Ghost baseline, fixed in TIE before the recorded run.

### What it does not do

- The claim seat still runs inside Warden. Row 7's Finisher was a do-nothing seat, the change was applied to a scratch
  copy and not pushed, and the row is self-reported. CPU and memory are capped, not prevented. Linux only. No live run
  is recorded on a Rust target, or with Warden's own Drafter on a repository outside the circuit. The full list is
  [docs/LIMITS.md](docs/LIMITS.md).

## [0.20.0] - 2026-11-13

`CONTRACT` is still `"1"`. Not tagged. A change in default behavior; the last code change before 1.0.0.

### Changed

- **Isolation is on by default.** `warden tagteam` runs the Drafter, the Finisher and the Judge each in its own
  confined program, and the target's own pytest suite closed in the same way, unless `--no-isolation` is given.
  `--isolate-seats` is still accepted; giving both is a usage error. Where the limits cannot be given (not Linux, no
  Landlock) the run is refused as `SEAT_NOT_LOADED` and nothing runs, and a Cargo suite is refused, so those need
  `--no-isolation`. With `--no-isolation` a warning goes to standard error and into the record's notes, and the seat
  entries carry no `isolated` key. The claim seat is still not isolated. Prevented by `tests/test_isolation_default.py`.

### Added

- `--no-isolation`.

## [0.19.0] - 2026-11-12

`CONTRACT` is still `"1"`. Not tagged. Completes the code half of 1.0.0 criterion 5.

### Added

- **`--isolate-seats` now also confines the target's own pytest suite.** It runs on the real tree under the rules of
  `warden/sandbox.py`: no network socket (unnamed local socket pairs are allowed, so asyncio suites run), reads
  limited to the tree, the interpreter's packages and the suite's `PYTHONPATH`, writes limited to a scratch folder
  (`TMPDIR`) and `.pytest_cache`, `.ruff_cache` and `.mypy_cache` inside the target. A suite that needs more is red
  and the result's reason says a write was refused; it never passes. Where the limits cannot be given the suite is
  not run. A Cargo suite is refused in this mode (not built yet). Prevented by `tests/test_isolated_seat.py`.

## [0.18.0] - 2026-11-12

`CONTRACT` is still `"1"`. Not tagged. Second slice of 1.0.0 criterion 5.

### Added

- **`--isolate-seats` now covers the Drafter and the Finisher as well as the Judge.** Each named seat runs in its own
  confined program (see 0.17.0). A seat's optional `scope` attribute and `describe_skipped` method are carried across,
  so Warden sees them exactly when the seat has them. The claim seat is built by Warden from the claimed change and
  still runs inside Warden; a warning says so. A seat that writes inside the governed folder (for example into `.git`)
  is blocked by the operating system. Prevented by `tests/test_isolated_seat.py`.

## [0.17.0] - 2026-11-12

`CONTRACT` is still `"1"`. Not tagged. First slice of 1.0.0 criterion 5 (`docs/RELEASE_1_0_CRITERIA_v1.md`).

### Added

- **`warden tagteam --isolate-seats`: the Judge runs in its own program.** The Judge is started as a separate process
  (`warden/seat_runner.py`, started by `warden/seatproc.py`) and closed in by the operating system before any of its code
  is imported (`warden/sandbox.py`): Landlock file rules (read the folder being governed, its own code and the Python
  installation; write only in a throwaway folder), a seccomp filter (no network socket, no io_uring, no ptrace) and size
  limits. Warden and the Judge exchange plain JSON messages (`warden/seatwire.py`); only classes of `cns` and `warden`
  are rebuilt from them. Linux only: where the kernel cannot give the limits the run stops as `SEAT_NOT_LOADED` and the
  seat is never run unprotected. A seat that does not answer in time is killed with everything it started, including
  one stuck outside Python. The record's `versions.seats.judge` gains `"isolated": true` with the flag (absent without it).
  Off by default; it becomes the default at 1.0.0. The Drafter, the Finisher, the claim seat and the target's own suite
  are not covered yet. Prevented by `tests/test_isolated_seat.py` (23 tests, the limit tests run real attempts).

## [0.16.6] - 2026-11-11

`CONTRACT` is still `"1"`. Not tagged. Owner decision A of 2026-11-11. This closes a hole in the pin check and the
dirty check; it adds no detector, counter or gate rule.

### Fixed

- **A `git replace` ref defeated the pin check, the dirty check and the claim read.** `git replace <pin> <new>` then
  `git checkout <pin>` made a stack checkout report the pinned commit and a clean status while holding other content,
  and a claimed commit read through a replace ref gave another commit's bytes while the row named the first SHA.
  Every git call Warden makes takes its environment from `warden.gitstate._env`, which now sets
  `GIT_NO_REPLACE_OBJECTS=1`. Prevented by `tests/test_replace_refs.py`. Grafts (`.git/info/grafts`) are not honoured
  by current git; that was not tested separately.
- `tests/test_docs.py` allows the version 0.16.6 in its tag-sentence guard (the only test edited, and only to say so).

## [Unreleased]

No version change: documentation and pin entries below were made before 0.16.6 and are carried in it; no other code in `warden/` moved.

### Changed

- **Pin.** The pin on JUDGE moves from `86d44e5` (0.5.7) to `0880770` (0.6.0), the head of its `main` on 2026-11-12, in
  `.github/workflows/tests.yml` (both jobs that install it) and `STACK.md`. Reason: JUDGE 0.6.0 reads `Evidence.finisher_ran`
  (plan item 2 in `docs/RELEASE_1_0_CRITERIA_v1.md`). When the field is `False` and no cycle applied anything, a listed edit
  is held; `True` and `None` behave as before. JUDGE 0.6.0 depends on CNS at the `v3.0.0` tag, the pin here. No version change,
  no code change. The only test edited is `tests/test_docs.py`, where the hand-kept JUDGE version moves from 0.5.7 to 0.6.0.
- **Pin.** The pin on ghost_tools moves from `88f5815` to `b7c99af`, the head of its `main` on 2026-11-12 (still
  1.10.14; ghost_tools merged a README-only change after the previous move). Same files as the move below and the same
  reason. No version change, no code change and no test was edited.
- **Pin.** The pin on ghost_tools moves from `99f0e3c` to `88f5815`, the head of its `main` on 2026-11-11 (still
  1.10.14), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` (every job that checks it out and
  the `circuit` job's `--expect`) and `STACK.md`. Reason: `seat_pins` in the CNS `stack` job reports that Warden's pin
  and ghost_tools' head disagree after ghost_tools merged its own CNS v3.0.0 pin move, and pip cannot install two commits
  of ghost-tools together. SWIZZLE, ASSAY and JUDGE in the tested set are not moved. No version change and no test was edited.
- **Documentation only, no code.** Five sentences corrected: the stack-checkout check is described as the commit the checkout reports and the files git reports as changed, and a `git replace` ref is listed as an open defect (reproduced 2026-11-11, not fixed); a protected edit's hold is the Judge's ruling, not Warden's; the stale claim that a restored deleted file loses its executable bit is removed; the Judge of the tested set (0.5.5) is no longer called the version CNS's manifest names (it names `b20c76c`, 0.5.6); "the table above" points at `docs/EXIT_CODES.md`. No test was edited.
- **Pin.** The pin on ghost_tools moves from `00d94d6` to `48d1a0f`, the head of its `main` on 2026-11-10 (still
  1.10.14), in `pyproject.toml` (the `ghost` extra), `.github/workflows/tests.yml` (every job that checks it out and
  the `circuit` job's `--expect`) and `STACK.md`. Reason: the `stack` job in CNS has been failing because CNS installs
  the circuit at each repository's head and pip cannot install two commits of ghost-tools together; Warden's pin was
  the older one. What moved in ghost_tools between the two commits: with CNS absent its adapter reports `cns_outcome`
  as None instead of an outcome, a tag pattern accepts a capital `V`, a banner word, and documents. SWIZZLE, ASSAY and
  JUDGE in the tested set are not moved. No test was edited.

## [0.16.5] - 2026-11-04

`CONTRACT` is still `"1"`. Not tagged. Owner decision of 2026-11-04 (the option recommended after the round-8 red team).
This is configuration integrity, a roster check of the same kind as the existing refusals for the other required members;
it adds no detector, counter or gate rule.

### Fixed

- **A manifest that omitted WARDEN was accepted with a dirty WARDEN checkout.** A `--stack-manifest` or `--cns` manifest that left out `warden` ended exit 0 with a modified `warden` checkout in the stack folder, while one that left out `ghost_tools`, `swizzle`, `assay` or `judge` was refused. A pinned manifest must now name all five circuit members (`ghost_tools`, `swizzle`, `assay`, `judge`, `warden`); one that omits any is a usage error (exit 2, `USAGE_ERROR`, "Nothing was run") naming the missing member, before anything is applied, and the `warden` checkout in the folder is checked for its pinned commit and for uncommitted changes through the path the other four already use (`_joins_from_manifest`). The refusal for the other four used to apply only to folders the run used, so an explicit `--swizzle-root` with a manifest omitting `swizzle` was accepted; that is refused too. Released seats are unchanged: `drafter` and `burnish` may still be left out when the manifest omits them and the folder lacks them. The refusal for an unnamed folder no longer suggests giving the option explicitly, because that does not help. Guard test: `tests/test_stack_roster.py::test_a_manifest_that_omits_warden_with_a_dirty_checkout_is_refused_naming_warden`.

### Changed

- Pre-existing tests edited under the exact-behaviour rule (each asserted the old acceptance or a count the change moves): `tests/test_stack_option.py` (the `_stack` helper's default folder names gain `Warden`, two join counts go from 6 to 7, and `test_a_folder_the_manifest_names_that_the_run_does_not_use_need_not_be_listed_for_it` now asserts the refusal); `tests/test_stack_released.py` (`_released_stack` adds a `warden` checkout); `tests/test_docs.py` (the tag sentence lists 0.16.5).
- Correction: the 0.16.4 entry below says a manifest omitting WARDEN is not refused (owner decision pending); that is no longer true as of 0.16.5.
- README: the gap is removed from WHAT DOES NOT WORK and the rule is stated; the `--stack` paragraph, `STACK.md`, `docs/EXIT_CODES.md` (generated) and the `--stack-manifest` help say that all five members must be named.

## [0.16.4] - 2026-10-30

`CONTRACT` is still `"1"`. Not tagged. One step, one commit.

### Changed

- **Pins.** The pins on ghost_tools, SWIZZLE and ASSAY move to the Stage 5 Wave 1 heads (ghost_tools 1.10.14 `a9115b5`, SWIZZLE 0.8.13 `87cddb4`, ASSAY 0.11.10 `f7ea4a4`). The Judge in the tested set stays at 0.5.3 (`62843b8`). Pre-existing test edited under the exact-behaviour rule: `tests/test_docs.py` (the versions written next to the pins and the tag sentence, which now lists 0.16.4). Nothing else about it changed.
- **Claim row.** `claimrow.KEYS` gains, after `removals`, `target_tree_digest` and `base_matches_parent`. Record only: no new refusal. `--claim-commit` help says the touched files must match the parent and the row says whether the whole tree did.
- README: quickstart date labelled, "all seven live" lists seven, the claim seat bullet and the known-gaps bullet say per path what is refused (a `--claim-commit` rename is a delete plus an add and ends held; a `--claim-diff` rename header is refused; quoted paths are refused by `--claim-diff` only), suite reuse across runs is reconciled with the opt-in flag, and WHAT DOES NOT WORK now says plainly that `--authorize` is an unauthenticated string, that `--cns` and the manifest are the trust root, that a manifest omitting WARDEN is not refused (owner decision pending), that the suite runs unsandboxed, that a change passing every test can be wrong, that `drafter-main` and `drafter.git` are not matched, and that the held file keeps `.git/config` base64 encoded.

### Fixed

- **The claim row named bytes that did not land.** The claim seat wrote through `textio.encode_like`, which keeps a pure-CRLF file CRLF, so a claimed commit turning CRLF into LF left CRLF on disk while `after_sha256` was the commit's blob. The claim seat now writes the claimed bytes exactly, `after_sha256` is the digest of the landed bytes, and a landed digest that differs from the claimed blob refuses the run before the after-suite (`USAGE_ERROR`, exit 2, the file and both digests named, everything put back). A claimed commit that changes only line endings was skipped as "nothing to propose"; it is applied. Drafter and Finisher edits keep `encode_like`.
- **A held deletion of an executable left the tree dirty.** The snapshot restores (`guard.Snapshot` and the proposal snapshot) now record and restore permission bits.
- **Credentials leaked into the record.** `claimrow.strip_credentials` removes URL and scp-style userinfo and token-like query or fragment parameters from the origin before it is recorded or slugged.
- **`warden chronicle DIR`** exits 2 naming the file and line for a non-UTF-8 file, a bad JSON line or a non-object line.
- **A claimed path through a symbolic link** is refused (lstat per component), and a `--claim-diff` that is not a regular file is refused before it is opened.
- **`_fingerprint`** encodes names with `os.fsencode`, so a tree with a non-UTF-8 file name fingerprints. Hashes of ordinary names are unchanged.

### Correction

- The 0.16.3 entry "A damaged chronicle gave a traceback or was silently skipped" says `chronicle.read` now refuses a damaged file and exits 2. That was true of the run path (`warden tagteam --chronicle`) only. The reader command `warden chronicle DIR` still gave a traceback (exit 1) for a non-UTF-8 file and skipped bad lines until 0.16.4. The 0.16.3 text is left as it was.
- README before 0.16.4 said the target "must stand at the parent". Only the touched files were compared.

## [0.16.3] - 2026-10-30

`CONTRACT` is still `"1"`. Not tagged. One step, one commit.

### Changed

- **Pins.** The pins on ghost_tools, SWIZZLE and ASSAY move to the Stage 4 Wave 1 heads (ghost_tools 1.10.13 `eaf2ae8`,
  SWIZZLE 0.8.12 `60ba9fc`, ASSAY 0.11.9 `3faba86`: documentation-only releases). The Judge in the tested set moves from 0.5.1
  (`ad3d66f`) to 0.5.3 (`62843b8`) by owner decision, so that Warden's own `circuit` job exercises the rulings of the Judge that
  ships. Pre-existing test edited under the exact-behaviour rule: `tests/test_docs.py` (the versions written next to the pins, and
  the tag sentence, which now lists 0.16.3). Nothing else about those tests changed.
- The roster text (README, STACK.md) says the circuit is five repositories, that any actor's real change enters through the claim
  seat, and that DRAFTER, BURNISH and WATCHER_MCU are released from the circuit. A bare `--stack` still requires all six checkouts.
  The README no longer cites the 0.13.9 run as the most recent: the run for any head is on the Actions page and the last checked
  runs are listed in the CNS repository's `docs/STATUS.md`. Dated records (the 2026-10-14 run, the 2026-10-22 and 2026-10-23
  self-hosting record) are labelled as the old circuit and are otherwise unchanged. Every Warden run declines eight Ghost checks
  (the count is eight because ghost_tools 1.10.11 lists the ledger as declined under `--no-ledger`, not because Warden declined a
  new check).

### Fixed

- **A claimed mode change was not refused.** The README and the claim module promised it, but a commit whose only change was a mode
  (identical blobs, 100644 to 100755) was read as a write of the same text and went through, and `new file mode 100755` in a
  `--claim-diff` file was written without the executable bit. A commit file whose old and new mode differ, a new file whose mode is
  not 100644 (in a commit or a `--claim-diff` file) and `old mode`/`new mode` headers are now refused with a reason that names the
  path and both modes (`warden/claim.py`).
- **The tree fingerprint could collide.** `tagteam._fingerprint` hashed each path and then its bytes with no delimiter, so a shift
  of the boundary between a path and its content, or between two files, gave two different trees one hash, and the executable bit
  was not hashed. It now hashes the number of entries and, per entry, the length-prefixed path, the executable bit and the
  length-prefixed bytes; the output is still 16 hex digits. **Fingerprints, and chronicle `reusable_suite` matches, from Warden
  0.16.2 and earlier no longer match**: a chronicle line from an older Warden is simply not reused, and a held result saved by an
  older Warden cannot be kept (its baseline fingerprint differs). The snapshot still does not give back the executable bit of a
  deleted file it restores; the fingerprint now sees that bit (recorded in the README, not changed here).
- **A damaged chronicle gave a traceback or was silently skipped.** `chronicle.read` raised on a file that is not UTF-8 and skipped a
  line that is not JSON without a word. Both now refuse the run with exit 2 (`USAGE_ERROR`, "Nothing was run") with a reason naming
  the file and the line. Blank lines are ignored. The chronicle stays an unsigned plain file; no tamper detection was added.

## [0.16.2] - 2026-10-30

`CONTRACT` is still `"1"`. Not tagged. One step, one commit.

### Fixed

- **A `--stack` folder holding a seat the pinned manifest omits was accepted when an option supplied the seat.** With a manifest
  that omits `drafter`, a folder that still held a drafter checkout was refused on a bare `--stack` but accepted with
  `--claim-commit`, `--claim-diff` or an explicit `--drafter`; the same for `burnish` with `--finisher`. The README says such a
  folder is refused. `_resolve_stack` compared the folder with the manifest only for a seat whose option was still unset, and
  those options had already set it. The rule now holds in every combination: a releasable seat (`drafter`, `burnish`) is used
  only if the manifest names it and the folder holds it, and is absent only if the manifest omits it and the folder lacks it;
  any other combination is a usage error (exit 2) naming the seat, made before any option is substituted. A bare `--stack`
  is unchanged, the governed target itself is not counted as a held seat (as in the other checks), and a manifest that is not
  one this Warden accepts (wrong schema or contract, no repositories) is treated as no manifest here, so its own problem is the
  one reported. New tests in `tests/test_stack_released.py`. Pre-existing test edited: `tests/test_docs.py`
  (`test_the_tags_are_described_without_claiming_a_release_that_is_not_tagged`: the tag sentence and the version prefix list
  gain 0.16.2, because the test pins the version to the sentence); no test that asserted the old acceptance existed.

## [0.16.1] - 2026-10-30

`CONTRACT` is still `"1"`. Not tagged. Two steps (Pin22), one commit each. No Warden code changed.

### Changed

- **Pin22 step 1: the CNS pin moves from the tag `v2.1.0` to the tag `v2.2.0`** (`ce6bd05578a7a3e3cafa0cfa1e9a2cca8a5f171f`, a
  lightweight tag). The `cns` package at v2.2.0 equals v2.1.0 except its version string; the release adds a composition layer
  beside it that Warden does not import. The pins on the siblings move to the Wave 1 heads: ghost_tools 1.10.12
  (`e77f1bc`), SWIZZLE 0.8.11 (`dfef358`) and ASSAY 0.11.8 (`fe0179d`), in `pyproject.toml` (the `ghost` extra), the
  workflow, the `--expect` lines, `STACK.md` and the README. The Judge tested set stays at JUDGE `ad3d66f` (0.5.1), whose own
  CNS dependency is still `v2.1.0`; it is installed with `--no-deps`, so CNS there is this repository's pin, and the workflow
  comment now says so. Pre-existing test edited under the exact-behaviour rule: `tests/test_docs.py` (the version table in
  the pins test, and `test_the_cns_pin_is_the_v2_1_0_tag_and_is_stated_in_stack`, renamed `..._v2_2_0_tag_...`, with the pin
  text, the commit and the `STACK.md` row). The `circuit` job passes against the new sibling heads.
- **Pin22 step 2: version 0.16.1**, this entry, and the tag sentence in the README, here and in `tests/test_docs.py`.
- **A governed run now declines eight checks (`mutate`, `kernel`, `structure`, `tests`, `project`, `secrets`, `correlate`,
  `ledger`), not seven.** The count is eight because ghost_tools 1.10.11 lists the ledger as declined when it is called with
  `--no-ledger`, as Warden always does, not because Warden declined a new check. No Warden test hard-coded seven. The README
  states the eight beside the 2026-10-22 record; that record, and the self-hosting paragraph that quotes the 2026-10-23
  record, keep their seven because those runs had seven. The claim row's `removals` key (0.16.0) is Warden's own key; nothing
  in the CNS package reads it.

## [0.16.0] - 2026-10-30

`CONTRACT` is still `"1"`. Not tagged. Three steps (Stage 1, section W), one commit each; no pin on ghost_tools, SWIZZLE, ASSAY
or CNS moved, and only the tested-set line for the Judge did.

### Changed

- **Step W1 (borderline; the owner ruled "fix the gate" on 2026-10-30): a claimed commit's removals are applied, measured and
  held.** A commit named through the claim seat (`--claim-commit`, `--claim-diff`) that deletes a file or shrinks a code file
  used to meet the removal gate in `warden.deletion`: refused without Ghost, declined without a cited finding, so such real
  commits were not governed. Now, for the claim seat only (the seat object, not a field a Drafter could set), the removal is
  applied and measured like any claimed change (suite before and after, Ghost before and after, Rule 7 unchanged), named in a
  new claim-row key `removals` (`path`, `kind` `deleted` or `shrunk`, `lines_before`, `lines_after`, `protected`), and the run
  ends `ACCEPT_UNVERIFIED` with the result held for a named person even when the Judge says `ACCEPT`. A removal proposed by a
  Drafter or a Finisher, test material, Ghost's `.ghost_*` files and paths outside the project keep the gate exactly as before.
  Before any edit the real Judge (JUDGE `ad3d66f`, 0.5.1) was run with the real Ghost, SWIZZLE and ASSAY on a claimed commit
  that deletes a non-test file and one that shrinks a code file, in a throwaway repository, Warden's gate stepped over for the
  probe only: it said `ACCEPT` on both (exit 0), so no JUDGE change is needed and the hold, which is Warden's, is reachable end
  to end; the same two commits through the final code ended `ACCEPT_UNVERIFIED`, exit 3, nothing unmeasured. `removals` is
  the last key of the claim row (`claimrow.KEYS`).
- **Step W2: the tested set moves the Judge from 0.4.8 (`e5c3f98`) to 0.5.1 (`ad3d66f84a15ad7c320285e4d9ab006de90bdfdd`)**,
  the head of its branch by `git ls-remote` on 2026-10-30, in the workflow header, both installs of the Judge (the `pytest` and
  `circuit` jobs), `STACK.md` and the README. The `circuit` job now exercises the Judge's rulings: `tools/circuit_smoke.py
  --real-judge` adds a run in which a code-scope Drafter edits a test file, and the real Judge's `INSUFFICIENT` must hold it
  (`ACCEPT_UNVERIFIED`, exit 3, nothing unmeasured, the tree put back, the result held by digest, the row's `protected` flag).
  The README limit "the pinned Judge still says REJECT on a protected edit" is removed.
- **Step W3: opt-in suite reuse across runs, keyed by the chronicle** (`--reuse-chronicle-suite`, default off, needs
  `--chronicle`). The first suite pass takes a green result an earlier chronicle line recorded for this run's base tree when
  the environment key (Python, pytest and Warden versions, platform, suite runner, suite command) is equal; otherwise the
  suite runs. The record, the row and a note say `chronicle:<run id>`. Chronicle lines now store `run_id` and `suite_trees` (per
  tree the suite result, its green flag and the environment key); a line without them never matches. The chronicle is an
  unsigned file, so whoever can edit it can make this flag skip a suite run: use it only where that person is trusted. No
  signing or tamper detection was added.
- Version 0.16.0, README version line and tag sentence, and this entry.

### Tests

- New: `tests/test_claimed_removal.py` (W1) and `tests/test_chronicle_suite_reuse.py` (W3). The circuit smoke test (W2) is
  exercised by the `circuit` job.
- Edited under rule 5, step W2: `tests/test_docs.py::test_the_tested_set_is_the_same_everywhere_it_is_stated`, the JUDGE
  version `0.4.8` becomes `0.5.1` (the pinned version it asserts, nothing else).
- Edited under rule 5, step W4: `tests/test_docs.py::test_the_tags_are_described_without_claiming_a_release_that_is_not_tagged`
  accepts the version `0.16.0` (the assertion about which versions the tag sentence covers, nothing else). No other
  pre-existing test was edited.

## [0.15.1] - 2026-10-29

`CONTRACT` is still `"1"`. Not tagged. This release sits on the 0.15.0 head `a959724`. No code changed; the pins moved.
Patch version.

### Changed

- **CNS is pinned to the tag `v2.1.0`**: `cns @ git+https://github.com/wking53214/CNS.git@v2.1.0` with the comment
  `v2.1.0 = fde931ffa89aebec95647742256ad53033bd3d02` (the tag object is `0cc90472f7edc46c3bf40079e69fb03a06718e29`),
  from `v2.0.0`. 2.1.0 types `RunRecord.claim`, `RunRecord.evidence` and `Evidence.ghost_severity`; Warden already
  wrote the first two as record keys and filled the third only when the field exists, so no code changed. (Pin21
  step 1.)
- **The tested set moves to the 2026-10-29 heads of three siblings**: ghost_tools 1.10.10
  `99f3d5209bc98657db91eea1c25e833136ea61ab` (the `ghost` extra too), SWIZZLE 0.8.10
  `b7451ad417cd166d10d4897a6b7dbe076ec02029` and ASSAY 0.11.7 `8f6ef8599d9acb2a2672a5a78c36ec0e276fa78c`, in
  `pyproject.toml`, `.github/workflows/tests.yml` (checkouts and the `circuit` job's `--expect` lines) and `STACK.md`.
  The JUDGE pin (0.4.8, `e5c3f98`) is a tested-set line and is not moved, so the `circuit` job here still runs the older
  Judge. The header sentence about the siblings' cns extras now says what is true: v2.1.0 for the three moved commits,
  v1.9.0 for the JUDGE commit, which is installed with `--no-deps`. (Pin21 step 1.)
- Version 0.15.1, README version line and tag sentence, and this entry. (Pin21 step 2.)

### Tests

- Edited under rule 5, Pin21 step 1: `tests/test_docs.py` (the CNS tag and commit assertions, the three sibling
  versions, and the guard test renamed `..._v2_1_0_...`); `tests/test_ghost_severity.py` (under CNS 2.1.0 the installed
  `Evidence` already has `ghost_severity`, so the module did not collect and `EvidenceWithout`, meant as the 2.0.0 shape,
  inherited the field: the stand-in now declares the field keyword-only as CNS does, and `EvidenceWithout` is built from
  the installed `Evidence` fields without `ghost_severity`; no assertion changed).
- Edited under rule 5, Pin21 step 2: `tests/test_docs.py::test_the_tags_are_described_without_claiming_a_release_that_is_not_tagged`
  accepts the version `0.15.1`. Nothing else changed in any pre-existing test.

## [0.15.0] - 2026-10-29

`CONTRACT` is still `"1"`. Not tagged. This release sits on the 0.14.0 head `68f2a95`. CNS stays at the tag `v2.0.0`; no
cross-repository pin moved. Minor version: a new rule for `--stack`, a new record key and a renamed row field. No exit
code changed.

### Changed

- **`--stack` with a pinned manifest may leave out `drafter` and `burnish`** (the owner released both, and WATCHER_MCU,
  from the circuit on 2026-10-29; nothing is deleted). `--stack DIR` alone is unchanged: all six checkouts are required.
  With `--stack-manifest FILE` (or `--cns DIR`) `ghost_tools`, `swizzle`, `assay` and `judge` must be named by the
  manifest and present; `drafter` and `burnish` are absent only when the manifest does not name them and the folder does
  not hold them. A folder that holds one the manifest does not name is still refused as an unnamed seat, and a manifest
  that names one the folder lacks is still refused. A stack without `drafter` needs `--claim-commit`, `--claim-diff` or
  `--drafter` (usage error 2 otherwise); a stack without `burnish` runs with no finisher (`Evidence.finisher_ran` is
  false); an explicit `--finisher` or `--drafter` still wins. The run record gains `released_seats` and a note
  `released seats not seated: ...`; the claim row and `participants` list only seated seats. (Step W1.)
- **The claim row's `new_findings[].severity` is Ghost's own word** (critical, major, minor, informational), the word the
  Judge receives in `evidence.ghost_severity`; Warden's remapped word moves to `warden_severity` in the same entry. The
  proof run of 2026-10-28 found the row saying "medium" where the Judge saw "minor". `TagTeamResult.ghost_words` keeps the
  words, so this also holds under CNS 2.0.0. (Step W2.)
- Version 0.15.0; README entries under WHAT WORKS, WHAT DOES NOT WORK and the ledger. (Step W3.)

### Tests

- New: `tests/test_stack_released.py` (Step W1) and one test in `tests/test_ghost_severity.py` (Step W2).
- Edited under rule 5: Step W3, `tests/test_docs.py::test_the_tags_are_described_without_claiming_a_release_that_is_not_tagged`
  accepts the version `0.15.0` (the assertion about which versions the tag sentence covers). Nothing else changed in
  any pre-existing test.

## [0.14.0] - 2026-10-28

`CONTRACT` is still `"1"`. This release sits on top of the 0.13.10 commit `9ecd1124e6c1b1c4ad7daed37b17f9009662dd9d`
(the branch head `9ecd112`) and builds the four strategies of the sim9 simulations (A claim row, B severity, C chronicle,
D suite reuse) plus the owner's two rulings on the Judge. CNS stays at the tag `v2.0.0`; the new record keys are extra keys
there and typed from CNS 2.1.0. Not tagged. Minor version: new command-line options, a new subcommand, a changed guard
rule and record keys. No exit code changed.

### Added

- **The claim seat** (`warden/claim.py`): `--claim-commit SHA` (with `--claim-repo PATH`) or `--claim-diff FILE` with
  `--claim-subject` and `--claim-author` takes the Drafter seat with a real change, proposed once as writes and deletes
  of UTF-8 text and then nothing. Binary files, symbolic links, submodules, renames, copies, mode changes, quoted paths and
  a target not at the change's base are refused with a reason before anything runs (exit 2); `--claim-*` beside
  `--drafter` is a usage error. `Transformation.claim` carries the facts. (Step 1.)
- **The claim row** (`warden/claimrow.py`, `claim_row(result, authorization, versions)`): the record's `claim` key with
  the shared field names (origin, base and claimed commits and tree digests, subject, author, date, diff sha256 and size,
  files by sha256 with a protected flag, actor, authority, authorization and transformation ids, scope, suite results,
  Ghost counts, new and closed findings, `rules_fired`, judge, decision, held digest, held tree digest, participants,
  finisher edits) and the Judge's whole Evidence as `evidence`; both also in the held file (`held.attach`) and the
  receipt. `TagTeamResult` gained `held_tree_digest`, `evidence`, `finish_cycle`; each applied cycle records what landed
  by file and the tree fingerprint after the apply. (Step 2.)
- **`Evidence.ghost_severity`** is filled with Ghost's own severity word per finding id when the installed
  `cns.seat.Evidence` has the field (CNS 2.1.0); under 2.0.0 nothing changes. (Step 3.)
- **Suite reuse within a run** (`--suite-always` turns it off): a pass on a tree whose fingerprint was already measured in
  this run reuses that result, with a note and a `suite_passes` list (`reused_from`) in the record and `pass`,
  `reused_from` on the row's suite results. Six passes become three on a run with one change and one finishing edit.
  (Step 4.)
- **The chronicle** (`warden/chronicle.py`, `--chronicle DIR`, `warden keep --chronicle DIR`, `warden chronicle DIR
  [--origin X]`): one JSON line per run keyed by (origin, base commit, claimed commit) with the promises a result opens
  if kept; a later run on the same tree settles them (HELD, BROKEN, OPEN with the measurement) into its own line and
  its record's notes and `chronicle` key. (Step 7.)

### Changed

- **A protected path is applied, measured, named and held, not refused** (the owner's ruling, borderline, reviewed by the
  author). `guard.violation` no longer refuses tests, test or build configuration, CI, dependency lists and git hooks;
  the edit is applied and measured, `judging_files_touched` names it (by its own name or where a link really points) and
  the Judge decides, so the run ends held for `warden keep`. Test material and `.ghost_*` files stay refused
  (`guard.is_ghost_file`); escapes stay escapes. The pinned Judge 0.4.8 still says REJECT on such an edit. (Step 5.)
- An `ACCEPT` record's `reason` is never empty: it says what converged, what the Judge said and what was measured. A
  red suite at a proposal (INCONCLUSIVE) or at the finishing change (FINISH_REJECTED) names the failing tests, ten at
  most (`suite.PytestSuiteRun.failed_ids`). (Step 6.)
- Version 0.14.0; README entries under WHAT WORKS, WHAT DOES NOT WORK and the ledger; docs/ARCHITECTURE.md and
  docs/EXIT_CODES.md regenerated. (Step 8.)

### Fixed

- `tests/test_stale_bytecode.py`'s control plants its `.pyc` where plain Python looks even when the suite runs under a
  bytecode cache prefix, as it does under Warden's own `suite.py` (self-hosting run 3). (Step 6.)

### Tests

- New: `tests/test_claim_seat.py` (Step 1), `tests/test_claim_row.py` (Step 2), `tests/test_ghost_severity.py` (Step 3),
  `tests/test_suite_reuse.py` (Step 4), `tests/test_protected_hold.py` (Step 5), `tests/test_record_honesty.py` and one
  test in `tests/test_stale_bytecode.py` (Step 6), `tests/test_chronicle.py` (Step 7).
- Edited under rule 5 because the behaviour they assert is what a step changed: Step 4,
  `tests/test_closing_false_accepts.py::test_a_suite_that_goes_red_in_a_later_cycle_puts_the_earlier_edits_back` (the red
  third run is now the second cycle's after-pass, REJECT); Step 5,
  `tests/test_seams.py::test_the_loop_cannot_weaken_the_tests_that_judge_it`, `::test_a_finisher_cannot_plant_a_conftest`,
  `tests/test_round3_suite_and_guard.py::test_a_symlink_to_a_protected_file_is_not_a_way_in`,
  `::test_a_symlinked_folder_into_a_protected_folder_is_protected`, `::test_the_folder_git_runs_hooks_from_is_protected`,
  `tests/test_honest_exit_codes.py::test_a_proposal_that_also_touches_a_test_file_is_still_rejected`; Step 6,
  `tests/test_honest_exit_codes.py::test_0_is_accept_and_only_accept` (an ACCEPT reason is no longer empty); Step 8,
  `tests/test_docs.py::test_the_tags_are_described_without_claiming_a_release_that_is_not_tagged` (the version is 0.14.0 and
  the documents say it is not tagged). Nothing else was edited.

## [0.13.10] - 2026-10-24

`CONTRACT` is still `"1"`. This release sits on top of the 0.13.9 commit `b57b81e1c98333c43d422666c89a8fcf3ae6eaca` and
answers the round-6 audit. CNS stays at the tag `v2.0.0`. No decision changed; one exit code does: a result that could not
be delivered (below).

### Fixed

- **A seat's record named the pip install record, not the checkout that ran.** In the `--stack` case the checkout's code
  runs, but `versions.seats.<seat>` reported the version and commit of an older copy pip also installed (JUDGE 0.4.8
  beside a 0.4.10 checkout; the finisher as Burnish 0.3.11 when 0.3.12 ran). When a module's file sits in a git checkout of
  its own, version, commit and dirty flag now come from that checkout; a checkout whose version cannot be read says
  `null`. A seat in site-packages still reports its install record. Instrument roots already read their own checkout.
  (Step 1.)
- **A result nobody received was not handled.** `warden tagteam DIR | head -c0` printed a `BrokenPipeError` traceback and
  exited 1 where the run had earned 6 (120 when buffered). Everything on stdout now goes through one function that keeps
  the first failure: a gone reader keeps the earned exit code; a closed stdout or any other failed write (a full device) says so
  in one line on stderr, prints no traceback and turns an earned 0 into 1; a non-zero code is kept. A receipt is still
  written after a failed print. (Step 2.)
- **A planted or stale `.pyc` in a seat or instrument checkout could run.** An unchecked-hash `.pyc` in an ignored
  `__pycache__` was loaded in place of the source, invisible to `git status`, and the governed run still ended `ACCEPT`.
  `main` now runs inside a fresh private bytecode directory (`sys.pycache_prefix`, removed afterwards) and every
  instrument is started with the same directory in `PYTHONPYCACHEPREFIX`, so Python never reads a tree's `__pycache__`.
  Cost: modules imported during a run compile once per run. Not covered: modules imported before `main` (Warden's own, `cns`),
  sourceless `.pyc` files, and the rest of the ignored-or-excluded-file class, which stays a known defect. (Step 3.)

### Changed

- Statements made true: no pin is called "the head of" a `main` or a branch (tests.yml, STACK.md, `pyproject.toml`, README);
  the tested set is the last set this repository's CI tested on its own, and whether the landing set works together is the CNS
  `stack` job; the cited CI run is the previous release's; the unmeasured run time is gone; the paragraph on a seat's
  `version` and `commit` describes the new precedence. SELF-HOSTING cites the CNS record
  `docs/evidence/SELFHOSTING_2026-10-23.md` for this repository (ACCEPT, 4165 s, 953 passed and 2 skipped, 93 Ghost findings,
  seven gaps, under Burnish 0.3.11) and says what it does not mean. (Step 4.)
- The install pins moved to the wave-F final commits: ghost_tools 1.10.9 `3df51b374ed016b3f42def17c080700cd770e85a`, SWIZZLE
  0.8.8 `6853c92cf000c5b86c6b83090ec192b2974b70aa`, ASSAY 0.11.6 `1de36ca9b56ba51b6b1f577bf046d7270b7e6c2a` (the `ghost`
  extra, CI checkouts, `--expect` values, comments, STACK.md). The JUDGE pin (0.4.8, `e5c3f98f0f3998a8c5dac458ad0fcf4e050eb074`)
  and the CNS tag are unchanged. (Step 5.)
- Version 0.13.10. README ledger entries for the new defects. (Step 6.)

### Tests

- New: `tests/test_versions_precedence.py` (Step 1), `tests/test_report_delivery.py` (Step 2), `tests/test_stale_bytecode.py`
  (Step 3), and in `tests/test_readme_ledger.py` the self-hosting numbers (copied from the CNS record), no "head of" claims and
  the seat-record wording (Step 4).
- Edited because the behaviour they assert is what a step changed: `test_the_tested_set_is_the_same_everywhere_it_is_stated`
  expects the versions 1.10.9, 0.8.8 and 0.11.6 next to the three moved pins (Step 5). Nothing else was edited.

## [0.13.9] - 2026-10-22

`CONTRACT` is still `"1"`. This release sits on top of the 0.13.8 commit `380894f0304ef40587dd29efd41b4ceccf94a5d3`. No exit
code and no decision changed. The patch number follows this file's convention: 0.13.2 added record keys in a patch too.

### Changed

- The CNS pin is the tag `v2.0.0`: `cns @ git+https://github.com/wking53214/CNS.git@v2.0.0`, comment
  `v2.0.0 = b13e5d2f9e0e4291725f82794b89117c3d840ac1`, in `pyproject.toml`, the CI header, README and STACK.md. The suite
  passes against the installed `cns` 2.0.0 (its `direct_url.json` names the tag and that commit). Warden imports none of
  the one breaking item (`cns.stack.StackPin`). (Step 1.)
- The tested set moved to the stage-1 heads of three siblings: ghost_tools 1.10.8 `5a9154d3c76670f5bf1f46d845acadfed46d7bc8`,
  SWIZZLE 0.8.7 `3f35dad5568b590c2ee36e60533d50a35db94aa2`, ASSAY 0.11.5 `184679c06e0a636a9a08a8403efa410b375c9429` (CI
  checkouts, the `--expect` values, the `ghost` extra, comments and the STACK.md table). The JUDGE pin is unchanged
  (0.4.8, `e5c3f98f0f3998a8c5dac458ad0fcf4e050eb074`). `pip install -e ".[ghost,dev]"` resolves with no conflict and
  `pip check` is clean. (Step 2.)
- Version 0.13.9. (Step 5.)

### Added

- `Evidence.finisher_ran` (new in CNS 2.0.0) is filled. It is True when the Finisher's `finish` was called after the loop
  converged (even if it had nothing to finish) and False when no Finisher was seated. Warden never sends None: Evidence is
  built only on those two paths, and a run that ends before the finishing step builds none. Before, the Judge always
  received None. (Step 3.)

### Fixed

- `warden[ghost]` was written as an install line in the README and in a `pyproject.toml` comment, but `warden` on PyPI is
  another project. Both now say `pip install -e '.[ghost]'` from a checkout. (Step 4.)

### Documentation

- README rewritten: WHAT THIS IS, HOW TO INSTALL AND RUN, WHAT WORKS, WHAT DOES NOT WORK / NOT PROVEN, KNOWN DEFECTS,
  WHAT BROKE AND HOW IT WAS FIXED, SELF-HOSTING, CEILINGS CODE CANNOT FIX, then the behaviour description under REFERENCE.
  New open defects recorded with how each was reproduced: `.git/info/exclude` can hide an untracked file from the dirty
  check; the neutral git configuration refuses a folder owned by another user; the Ghost scan summary is cut at 10 gaps
  and 20 declined checks; the printed record does not say whether the Finisher was called. Two statements nothing records
  were dropped (a hand check dated 2026-10-09, and "live on CNS"). (Step 4.)

### Tests

- New: `tests/test_finisher_ran.py` (Step 3); `tests/test_readme_ledger.py` and
  `tests/test_docs.py::test_no_document_tells_a_reader_to_install_a_bare_name_from_pypi` (Step 4).
- Edited because the behaviour they assert is what a step changed (the step that caused it):
  `tests/test_docs.py::test_the_cns_pin_is_the_v1_9_0_tag_and_is_stated_in_stack` is renamed `..._v2_0_0_...` and asserts the
  `v2.0.0` pin text and its row in STACK.md (Step 1); `test_the_tested_set_is_the_same_everywhere_it_is_stated` reads the
  new versions of the three pins (Step 2); a comment in `test_dependencies_and_ci_siblings_are_pinned_to_full_commits` that
  named the renamed test now names the new name, no assertion changed (Step 1, committed with Step 4).

## [0.13.8] - 2026-10-22

`CONTRACT` is still `"1"`. This release sits on top of the 0.13.7 commit `1636e1a21f124eedbf6e158db95dc75344f4308d`.

### Fixed

- **A manifest that named only some of the stack still let the rest run.** `_joins_from_manifest` checked only the
  names the manifest listed, while `--stack` uses every one of its folders as an instrument root or a seat. A manifest
  `{"DRAFTER": sha}` with a modified, unpinned JUDGE seat ended `ACCEPT` and the modified Judge ran. A stack run now
  exits 2, "Nothing was run", naming the folder, when a stack folder it uses (the three instrument roots and the three
  seats that `--stack` fills in, except those given by an explicit option) is not named by the manifest in force, is not
  at the manifest's commit, or has uncommitted changes; without a manifest it must still have no uncommitted changes. The
  governed target stays excluded. The same-commit exemption (a clone of the target at the same commit as a stack member)
  also skipped the dirty check; now only the join is skipped and the member is still checked. (Step 1.)
- **The dirty check depended on who asked.** `tree_state` ran plain `git status --porcelain`, which honours the user's
  git configuration and index flags. `git update-index --assume-unchanged` and `--skip-worktree` on a modified seat file,
  a global `status.showUntrackedFiles=no`, a global `core.excludesFile` hiding an untracked file, and
  `core.fileMode=false` hiding a chmod each made a tampered seat look clean. Git now runs with no user or system
  configuration, with `-c core.excludesFile=`, `--untracked-files=all` and `--ignore-submodules=none`, comparing the mode
  bit; a tracked file that `git ls-files -v` flags lowercase or `S` is refused. Files ignored by the repository's own
  `.gitignore` are still accepted; `index.lock`, a corrupt index and missing objects are still refused. The target's own
  dirty policy uses the same check. (Step 2.)
- **A target inside an instrument checkout was not refused.** `_instrument_inside` refused only an instrument root inside
  the target. A target that is a subfolder of an instrument checkout (for example the SWIZZLE package folder) now
  exits 2 (`SEAT_NOT_LOADED`) before anything runs, as the other direction does. (Step 3.)
- **A file written by rename could replace a special file.** `--receipt` is written under a temporary name and renamed
  into place, so a root caller naming a named pipe, a device node or a folder would have it replaced. An existing
  target that is not a regular file is now refused before anything runs (exit 2, "Nothing was run"), checked again just
  before the rename, and an existing regular file keeps its permission bits. `warden audit --authorize` refuses a
  `WARDEN_AUDIT.md` that is not a regular file (a pipe used to block it). (Step 4.)

### Changed

- **Docs truth for a suite that is red from the start.** README and `docs/EXIT_CODES.md` said it is `INCONCLUSIVE`, exit
  6. That holds when the Drafter proposes a change ("Cycle N: the suite is not green"). When the Drafter has nothing to
  propose and the Finisher does, the run ends `FINISH_REJECTED` ("Finishing: SUITE_RED"), exit 1; when no one proposes
  anything the Judge sees the red suite and the run ends `JUDGE_REJECTED`, exit 1. The documents and the exit-code help
  text now say so. No code path and no exit code changed. (Step 5.)
- The tested set moved to the wave D mains: ghost_tools 1.10.6 `2d03d8e19dc5937a6f45379c429d1a3afce4ab29`, SWIZZLE 0.8.5
  `522658415b026ac3211d3fc130ba7da7c77cc400`, JUDGE 0.4.8 `e5c3f98f0f3998a8c5dac458ad0fcf4e050eb074`, ASSAY 0.11.3
  `a1732f2bf3748235661f65b96e590a6d44ace71c` (CI checkouts, the `--expect` values, the real-Judge install, the `ghost`
  extra, comments and the STACK.md table). (Step 6.)
- Version 0.13.8. (Step 7.)

### Tests

- Edited (the step that caused it): `test_a_stack_manifest_pins_every_checkout_and_joins_all_but_the_target` puts the
  stack member back before its clone run, because the run before it changes that member and it is now checked even when
  skipped as a join; its assertions are unchanged (Step 1). `test_the_tested_set_is_the_same_everywhere_it_is_stated`
  reads the new versions of the four pins (Step 6).
- New: manifests that leave out a used folder, dirty or covered seats, explicit options, the same-commit clone (Step 1);
  `tests/test_gitstate_strict.py` for each bypass and the refusals that still hold (Step 2); a target inside an
  instrument checkout (Step 3); a pipe, a folder and links to them as the receipt, the writer's own check, permission
  bits, a pipe as the audit file (Step 4); `tests/test_red_suite_from_the_start.py` (Step 5).

## [0.13.7] - 2026-10-21

`CONTRACT` is still `"1"`. This release sits on top of the 0.13.6 commit `0c1ea567f0b69586cfd735f82260774aec9552bb`.

### Fixed

- **A stack manifest pin could be a prefix.** `_joins_from_manifest` accepted any prefix of 7 or more characters, so a
  manifest that pinned ghost_tools to `c2ada82` ended `ACCEPT`, exit 0. A pin must now be the full 40 characters, lowercase
  hex as git prints it, and equal the checkout's commit. A prefix, a longer string, non-hex text, uppercase or a padded pin
  is a usage error, exit 2, "Nothing was run", naming the repository and saying a full 40-character commit is required.
  (Step 1.)
- **A dirty joined checkout was accepted.** A modified JUDGE seat that wrote a marker file still ended `ACCEPT`, exit 0,
  with `judge.dirty: true` recorded and ignored. A checkout the manifest joins that has uncommitted changes (a modified
  tracked file or an untracked file that is not ignored: what `git status --porcelain` reports, as `gitstate` reads it;
  ignored files such as `__pycache__` do not count) is now a usage error, exit 2, "Nothing was run", naming the folder and
  how many paths are dirty. A checkout whose state git cannot say is refused the same way. The governed target is still
  excluded from the joins and keeps its own dirty policy. There is no opt-out: `--allow-uncommitted-instruments` means a
  root with no commit of its own, not a dirty tree. (Step 2.)

### Changed

- The README and this file named `v0.11.4` as the newest tag. They now say release tags exist up to `v0.12.0`, that `0.13.x`
  is not tagged, that the older `v0.10.0` tag does not match its tree (it points at a `0.9.0` tree), and that tagging is the
  owner's decision. STACK.md's `bash` fence at "One command runs all seven" is closed where the command ends. The CI
  workflow has `permissions: contents: read`. README and STACK.md say ASSAY's answer key needs numpy and matplotlib
  installed normally, with matplotlib's own dependencies; with `--no-deps`, 56 of its 60 claims are proven. (Step 3.)
- The tested set moved to the current mains: ghost_tools 1.10.5 `c2ada82d2f6c0404074a668ba749c7872743aad9`, SWIZZLE 0.8.4
  `6bd88f3a6e9de1f83e64f401e13cbcb5233499fc`, JUDGE 0.4.7 `cf71fb468d483e868834c8c06b650a5d60726967` (CI checkouts, the
  `--expect` values, the real-Judge install, the `ghost` extra, comments and the STACK.md table). ASSAY stays at
  `54248beb5a36600f69de7c816cb2271dda20a879`. (Step 4.)

### Tests

- New: pin spellings refused and a full pin accepted; modified, untracked, ignored and clean joined checkouts; the target
  not asked as a join; balanced Markdown fences; the read-only CI token; the ASSAY dependency note.
- Edited because the behaviour they assert is what a step changed: the tag-sentence test in `tests/test_docs.py`
  (step 3); the versions written next to each pin in `tests/test_docs.py`, and one docstring in
  `tests/test_real_judge_loop.py` (step 4).

## [0.13.6] - 2026-10-21

No change to the behaviour of the `warden` package; `CONTRACT` is still `"1"`. This release sits on top of the 0.13.5
commit `decc3c3b5af479ad0eef3df4d66dbcb21e90897c`.

### Changed

- The CNS pin is spelled as the tag, `cns @ git+https://github.com/wking53214/CNS.git@v1.9.0`, in place of the full commit
  SHA. The tag peels to `da18e411743d4e3b0e783105394d845fb1c16746`; STACK.md's CNS row names `v1.9.0` and that commit.
  `tests/test_docs.py` now requires the exact tag spelling and that STACK.md row. This supersedes the 0.13.5 note that
  the pin stays a full commit SHA.
- The tested set's ASSAY pin moved from `01c713a316dc0513d30e566fffe4d94536888e81` to the head of ASSAY's `main`,
  `54248beb5a36600f69de7c816cb2271dda20a879` (PR #23, ASSAY 0.11.2). CI (both checkouts and the `--expect` value), the
  CI header comments and STACK.md say so.

## [0.13.5] - 2026-10-21

No change to the behaviour of the `warden` package; `CONTRACT` is still `"1"`. This release sits on top of the 0.13.4
commit `36e98433f4928b7d12905f02b56e55ee1943b56e`, which the satellites pinned, and merges `main`.

### Changed

- Merged `origin/main` (`72e5745`), which pins CNS at v1.9.0. The pin stays a full commit SHA, not the tag:
  `cns @ git+https://github.com/wking53214/CNS.git@da18e411743d4e3b0e783105394d845fb1c16746  # v1.9.0` (pip treats a tag
  URL and a SHA URL as two sources and will not resolve them together). STACK.md states the CNS pin in the tested set,
  and `tests/test_docs.py` fails if the `pyproject.toml` pin is not a full SHA with its tag, or STACK.md disagrees.
- The tested set's ASSAY pin moved from `4c415567d1c1cb2c1a9e8f343a7a11a5064258c8` to the head of ASSAY's `main`,
  `01c713a316dc0513d30e566fffe4d94536888e81` (ASSAY 0.11.2, cns extra at CNS v1.9.0). ASSAY's work was squash-merged into
  `main` as its parent `b6b1ccf1feb39993e50d38b875cd52ff0bd38039`, whose tree is identical to the ASSAY branch head
  (`023589f`); the old pin was a commit of that branch, so it no longer lay on `main`. CI (both checkouts and the `--expect`
  value), the CI header comments, STACK.md and `tests/test_docs.py` say so. ghost_tools, SWIZZLE and JUDGE are unchanged.
- Four comments in `warden/` (`roles.py`, `models.py`, `suite.py`, `epistemic.py`) said "cns 1.7.0"; they now name the
  pinned CNS, v1.9.0. Comment text only.

## [0.13.4] - 2026-10-21

### Fixed

- **An installed copy could still be named as the root.** `--ghost-root $VENV/lib/python3.13/site-packages
  --swizzle-root <the same> --assay-root <ASSAY>` with a rubber-stamp Judge ended in `ACCEPT`, exit 0, nothing unmeasured,
  with `commit` and `version` null in the record and `module_in_root` true: the root held the package and the package
  resolved under it. A root is now also refused when it is, or lies inside, a `site-packages` or `dist-packages` folder or
  the interpreter's stdlib or site folders (links followed first), whatever it holds; and when Warden cannot name it: no
  git commit of its own or no readable version (a plain copy of the package). The opt-in is
  `--allow-uncommitted-instruments` (library: `TagTeam(allow_uncommitted_instruments=True)`, and `allow_uncommitted=` on
  `ghost.scan`, `swizzle_contract_holds`, `swizzle_proofs_hold`, `governor_attacks`, `assay_score`, `verify_root`): the
  run record says `allow_uncommitted_instruments: true`, `instrument_provenance` is added to `unmeasured`, and the run is
  at best `ACCEPT_UNVERIFIED`. It never opens an installed location. A real git checkout, including one also installed
  with `pip install -e`, is unchanged. Refusals are as before: Ghost `INCONCLUSIVE`, SWIZZLE `swizzle_sound` false (exit 2),
  ASSAY ungraded.
- `swizzle_sound` was null when Ghost failed after SWIZZLE's proofs had held (a bad `--ghost-root` beside a good
  SWIZZLE) although the notes said "12 of 12 proofs hold". It is now the proofs' answer (true here); the Ghost failure is
  recorded separately in `decision`, `reason` and `unmeasured`.
- Reasons were cut mid-word ("... does n)"). Every message that shortened text now uses `warden.textio.clip`: cut at a
  word, ` ...` marks the cut, text that fits is untouched.
- The article before ASSAY is "an" (one place, a test's skip reason). A test now fails on it anywhere in the repository's text.
- A garbage `--from-ghost` file gave `ERROR` with "Warden failed with JSONDecodeError". It still ends `ERROR`, exit 4 (now
  listed in the exit-code text), but the reason names the file and what was wrong ("... is not valid JSON (Expecting
  property name enclosed in double quotes, at line 1 column 2) ... Nothing was run."); an unreadable file, non-UTF-8 text and
  a file that is not a findings list are named the same way.

### Changed

- README: what is true about installed copies is stated exactly (the three conditions above, what the flag does, and that a
  Ghost chosen by SWIZZLE itself when `--ghost-root` is not given is not checked, which is why that run is at best
  `ACCEPT_UNVERIFIED`). That behavior is unchanged.

- Two older tests (`test_the_real_root_is_used_even_when_the_target_has_a_fake`,
  `test_a_scan_that_hangs_is_ghost_being_down_not_a_hang`) built their instrument root as a bare copy of the package. A root
  must now be a checkout with a commit and a version, so their fixtures make it one (`tests/gitutil.py::as_checkout`);
  what they assert is unchanged. New tests: `tests/test_messages.py`, and in `tests/test_instrument_roots.py` the audit's
  run with site-packages as the root, plain copies with and without the flag, and the editable-install checkout.

## [0.13.3] - 2026-10-21

### Changed

- **Merged the owner's authorization hardening** (`origin/main` d237acf, "Harden WARDEN authorization boundaries",
  2026-10-19) into this branch with a merge commit; neither history was rewritten.
  - `warden.models.Transformation.authorize` and `.apply` now refuse a reserved stack actor (`warden`, `self`, ...) or an
    actor that is empty once canonicalised (blank, zero-width), at the model boundary, in addition to `grant`.
  - `warden.horsemen.ScopedGrant.permits` and `validate_scoped` now take the repository and require it to match the scope's.
    The base grant and the scope must each permit the operation and subject (an empty allowlist denies), and the change
    class must be a `ChangeClass` matching the grant's. `validate_scoped(..., repository=...)` is a required argument now.
    Warden's own receipt path (`HorsemenWorkflow.transform`) passes it.
  - Warden's `tagteam`, instrument-root checks, `--authorize`, receipts and the Judge floor are unaffected: the run's
    grant already came from `grant`, which refused those actors, and the receipt's scope is built from the same repository
    it is checked against. No public import the satellites use changed (`warden.models`, `tagteam`, `authorization`, `held`,
    `roles`, `suite`, `cli._load_seat`), and `CONTRACT` is still `"1"`.
- The tested set moved: SWIZZLE 0.8.1 at `8166c47f321ecfb66b8efa72c1deac5d954e8e48`, ASSAY 0.11.1 at
  `4c415567d1c1cb2c1a9e8f343a7a11a5064258c8` and JUDGE 0.4.3 at `50f90f47660916d99deeb11370dd57bf85922dbe` (ghost_tools is
  unchanged at 1.10.1). CI, STACK.md and the pin tests say so.

### Fixed

- `tools/circuit_smoke.py` resolves `--ghost-tools`, `--swizzle` and `--assay` to absolute paths when the arguments are
  parsed. It runs Warden from a temporary folder, so the relative roots the CI `circuit` job passes
  (`_circuit/ghost_tools` and the like) pointed nowhere there and the job failed ("SWIZZLE's own proofs hold") while it
  passed locally with absolute paths. A root that is not a folder is now a usage error. Tooling, CI and tests only: the
  `warden` package, the version and the seat contract are unchanged. `tests/test_circuit_smoke_args.py` covers it.

## [0.13.2] - 2026-10-17

### Fixed

- **An installed copy of an instrument can no longer stand in for a root that is not there.** Dropping `PYTHONPATH`
  was not enough: the interpreter's site-packages stays importable, so with Ghost Tools installed
  `--ghost-root /nonexistent` (or `/etc`) still scanned ("Ghost Tools observed 0 finding(s)"), and with SWIZZLE
  installed `--swizzle-root /nonexistent/swz` reported "12 of 12 proofs hold" and `swizzle_sound` true, while the record
  named the missing path with a null commit. Now each instrument root (`--ghost-root`, `--swizzle-root`,
  `--assay-root`, and the folders `--stack` fills them from) must be an existing directory that holds the
  instrument's package (`ghost_buster`, `swizzle`, `assay_production`), and the interpreter, started the way the
  instrument is started, must resolve that package under the root. The module file is located, never imported. Otherwise
  nothing is run and the run fails closed exactly as it does with nothing installed: Ghost is `INCONCLUSIVE` with `ghost`
  unmeasured, SWIZZLE's contract and proofs are unconfirmed (`swizzle_sound` false, exit 2), a SWIZZLE that cannot start
  leaves ASSAY ungraded, and a bad ASSAY or Ghost root handed to `swizzle assay` leaves the key unusable. New:
  `warden.isolation.verify_root`, `locate_module`, `InstrumentRootError`, and a `packages` argument to `run_instrument`.
  A library call with no root at all (`ghost.scan(target)`) is now refused instead of using an installed Ghost.
- **`versions.assay.version` was null.** `project_version` read only a static `[project] version`; ASSAY's is dynamic.
  It now follows `[tool.setuptools.dynamic] version = {attr = "pkg.module.__version__"}` by reading the module's source
  with `ast` (a plain string literal assigned once at the top level, nothing else), without importing or running anything.
  Anything it cannot follow is still `None`, never a guess. The Watcher prints the real version.

### Changed

- The run record's `versions.ghost_tools`, `versions.swizzle` and `versions.assay` carry two new keys:
  `module` (the file the instrument's package resolved to) and `module_in_root`. They are added to what was there.
- The two ASSAY floor defaults are named and documented, and asserted by a test; **no behavior changed**. The command
  line's `--assay-floor` defaults to 3 (`warden.cli.CLI_ASSAY_FLOOR`) and the library's `TagTeam(assay_floor=...)`
  defaults to 0, floor not enforced (`warden.tagteam.LIBRARY_ASSAY_FLOOR`). README and the generated
  `docs/EXIT_CODES.md` say so.
- The `ghost` extra is pinned to ghost_tools 1.10.1 (`5d7a38638b12a75b25c84ab3652e4774acb9aa10`). `pip install -e
  ".[ghost,dev]"` resolves and `pip check` is clean (and is now a CI job).
- CI: every action is pinned by full commit SHA (checkout v4.2.2, setup-python v5.6.0). The sibling pins moved to the
  tested set: ghost_tools 1.10.1 (`5d7a38638b12a75b25c84ab3652e4774acb9aa10`), SWIZZLE 0.8.1
  (`123d7aba5d91896b6c9b381c8b0de4c89365ab81`), ASSAY 0.11.1 (`7b781cf9cb2bbc3748aaff4343d778c64dc20d8c`) and JUDGE 0.4.2
  (`51a58c01e55686c1c16a634dddd1a569cf1a98df`). The `pytest` and `circuit` jobs install the pinned Judge, so the Judge-seat
  tests run instead of skipping, and a skipped test now fails the job (`WARDEN_FAIL_ON_SKIP=1`, `tests/conftest.py`).
  The circuit job installs numpy and matplotlib (ASSAY 0.11.1 exits 1 on a skipped claim, so the answer key is not
  proven without them) and also runs the governed change under the real Judge (`tools/circuit_smoke.py --real-judge`).
  The non-blocking `assay-latest` job is kept.

### Tests

- `tests/test_instrument_roots.py`: for each of Ghost Tools, SWIZZLE and ASSAY, an installed copy in the interpreter's
  site-packages and a root that is missing, a file, a folder without the package, a package without `__init__.py`, or a
  link out to the installed copy must be refused; a good checkout still wins over the installed copy; on the command
  line, with `--stack`, and for `audit`.
- `tests/test_real_judge_loop.py`: the real Judge (JUDGE 0.4.2, which rejects internally contradictory evidence) reads
  the evidence of the real Warden loop in nine shapes (nothing to propose, one or two applied cycles, two edits in a
  cycle, a finisher only, a declined proposal, a commented-out removal) and ACCEPTs each; it does reject the same
  evidence when it is made to contradict itself on the way.
- `tests/test_versions.py`: static, dynamic-attr and unparsable versions, and the live ASSAY checkout.
- `tests/test_docs.py`: the two ASSAY floor defaults, and that the tested set agrees everywhere it is stated.
- `tests/test_skip_policy.py`: `WARDEN_FAIL_ON_SKIP=1` fails the run on a skip.

## [0.13.1] - 2026-10-17

### Behavior changes

- **Warden checks SWIZZLE's contract before it reads anything SWIZZLE prints.** It runs
  `python -m swizzle.cli --contract` and requires a JSON object with `name` `"swizzle"` and `contract` `1`
  (SWIZZLE 0.8.0, `docs/CONTRACT.md`). Fails closed: a SWIZZLE with no such flag (older than 0.8.0), a different
  contract number, another tool answering as SWIZZLE, output that is not that JSON, or a check that cannot run
  makes the SWIZZLE proof gate unmeasured: `swizzle_sound` is false, `swizzle` is in `unmeasured`, ASSAY
  grading (which runs through SWIZZLE) is not run, nothing is written, and the run ends `INCONCLUSIVE`
  (exit 2, like any SWIZZLE whose proofs do not hold), never a plain `ACCEPT`. The reason is in `reason` and
  `notes`. A matching SWIZZLE changes nothing.
- New API: `warden.swizzle.swizzle_contract_holds`, and `swizzle_proofs_hold(..., check_contract=True)`, which
  returns `(False, reason)` for an unconfirmed SWIZZLE without running `prove`. The seat contract
  (`warden.CONTRACT`) is still `"1"` and no other public name changed.

### Changed

- The `ghost` extra is pinned to ghost_tools 1.10.0 (`288cefa7608cace8be0f91cabcc305930466d84b`).
- CI sibling pins moved to the fixed siblings so the `circuit` job tests what is shipped: ghost_tools 1.10.0
  (`288cefa7608cace8be0f91cabcc305930466d84b`), SWIZZLE 0.8.0 (`04b72b197b703e7e64be62039509c1c9e6c3bf20`)
  and ASSAY 0.11.0 (`5aafbf3b45c68d0948574ff4364cde614890839e`). The non-blocking `assay-latest` job is kept.
- `tests/test_closing_false_accepts.py::test_a_fake_ghost_inside_the_target_is_not_used_by_the_scan` no longer
  assumes Ghost Tools is absent: with `warden[ghost]` installed the real Ghost answers, and the test checks the
  fake in the target is not the one that ran, in either environment.

## [0.13.0] - 2026-10-17

### Behavior changes

- **A Judge's ACCEPT can no longer waive the ASSAY floor.** Warden now enforces `--assay-floor` itself: when
  the score is graded and Ghost caught fewer known failure modes than the floor, the run ends `REJECT`
  (exit 1) whatever the Judge said, and also when no Judge is seated. Before, only a Judge that happened to
  check the floor enforced it, and a stub Judge returning ACCEPT left the changes standing under
  `--assay-floor 7`. Floor `0` is still the one explicit way to skip it.
- **A Judge verdict with no reasons is an `ERROR`** (exit 4, tree put back), for any label. A verdict with
  reasons that are all blank counts as none. A return that is not a verdict at all (a string, `None`, a
  tuple) was already an `ERROR` and is now pinned by tests.
- **SWIZZLE attacks that did not run now hold the run.** When SWIZZLE's proofs hold but its attacks on the
  governor cannot be run or read, `unmeasured` gains `swizzle_attacks` and the run ends `ACCEPT_UNVERIFIED`
  (exit 3) instead of leaving the decision to the Judge. This reverses the old KNOWN DEFECTS line that said
  such attacks "do not by themselves turn an ACCEPT into ACCEPT_UNVERIFIED".
- **The target's test suite no longer receives credentials from the caller's environment.** Variables whose
  names mark a credential (`*TOKEN*`, `*SECRET*`, `*PASSWORD*`, `*API_KEY*`, `AWS_*`, `ANTHROPIC_*`,
  `OPENAI_*`, `SSH_AUTH_SOCK` and similar) are withheld from `pytest` and `cargo test` runs. `PYTHONPATH` is
  kept. `WARDEN_SUITE_ENV_PASSTHROUGH=1` hands over the full environment for a suite that really needs one.
  This is a cheap hardening, not a sandbox: see KNOWN DEFECTS.
- `SwizzleAdapter.handoff_verdicts` no longer counts a result it does not know (`UNKNOWN`, `NOT_RUN`,
  `ERROR`) as a pass; the handoff is `INCONCLUSIVE` with epistemic state `UNKNOWN`.
- `warden.horsemen.try_import_shared_contracts` is removed. It imported a module (`horsemen_contracts`) that
  does not exist and nothing used it.

### Not changed, pinned by a test

- With no `--swizzle-root`, a run is `ACCEPT_UNVERIFIED` (exit 3), never `ACCEPT`, under either scope and
  whatever the Judge says. The README's old "a change can still be ACCEPTed" line was stale and is corrected.

### Added

- `warden tagteam --receipt FILE`: writes the horsemen production receipt for an authorized run, built by
  walking a real `HorsemenWorkflow` through `AssayAdapter`, `GhostToolsAdapter` and `SwizzleAdapter`
  (`warden.horsemen.circuit.receipt_for_run`). The file must lie outside the target. The run's decision,
  exit code and stdout JSON are unchanged.
- Logging with the standard library, to stderr only: seat load, each instrument run, the suite, the verdict
  and the put-back. `-v` / `-vv` on every command, or `WARDEN_LOG_LEVEL`. Stdout stays one JSON document.
- `TagTeamResult.attacks`: SWIZZLE's attack results as reported (default `None`).
- `CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/EXIT_CODES.md` (the exit-code page is generated from
  `warden.cli.EXIT_CODES` by `tools/gen_docs.py`, and a test fails when either page is stale).
- `tools/circuit_smoke.py` and a `circuit` CI job: the horsemen circuit smoke test against ASSAY,
  ghost_tools and SWIZZLE at pinned commits.
- Rust projects are measured with `cargo test` (Rule 7 gate, merged after 0.12.0 without a version bump).

### Changed

- Lint and types are gates: ruff (`E`, `F`, `W`, `B`) and mypy run in CI and pass. 14 mypy errors fixed,
  among them an `int + None` in the cargo reader, a `.group` on a possibly-missing match in the audit
  reader, and a possibly-`None` suite result passed to `preserved`.
- CI runs on Python 3.11, 3.12 and 3.13.
- Pins: `cns` by commit SHA (v1.8.0), the `ghost` extra by commit SHA (ghost_tools main after V1.9.1), and
  the CI ASSAY checkout by commit SHA, each with a bump instruction beside it.
- The version is read from `warden/__init__.py` by `pyproject.toml` instead of being written twice.
- README: the history paragraph moved here, test counts removed (the count was wrong: 535 against 571
  passing), the seat pin described correctly (a commit SHA, not tag `v0.11.0`), and "NOT PROVEN" corrected
  to say what `docs/REGISTRY.json` actually records.

## [0.12.0] - 2026-10-17

- Enforces the two CNS rows where Warden reads records from other repositories. A Ghost finding that does
  not meet `cns.finding` stops the observation as unreadable, so the run is `INCONCLUSIVE`; a SWIZZLE
  attack result that does not meet `cns.attack` leaves the attacks not measured. Clean records are read as
  before. Depends on CNS `v1.8.0`.

## [0.11.5] - 2026-10-15

- Checks the Ghost findings and SWIZZLE attack results against their CNS rows and notes drift without
  refusing it.

## [0.11.4] - 2026-10-15

- Imports the shared rows (defects, seat rows, epistemic vocabulary, suite result) from CNS 1.7.0 instead of
  carrying copies. Classes and behavior unchanged.
- Every run record is printed as `cns.run/1`: the schema marker and text reasons.

## [0.11.3] - 2026-10-15

- `--cns DIR` reads the stack manifest from CNS, the hub, instead of a file.

## [0.11.2] - 2026-10-15

- `--join PATH` and `--stack-manifest FILE`: sibling checkouts Ghost may read beside the target, so a
  cross-repository boundary is measured instead of held as `ghost_partial`.
- Refuses an instrument checkout inside the governed folder, and any edit under a fixture folder.

## [0.11.1] - 2026-10-14

- Hardens the tree watch around each seat: source files are compared byte for byte, and `.venv`, `venv`,
  `env` and `node_modules` are watched by name, size and time.

## [0.11.0] - 2026-10-13

- `--stack DIR` seats the whole circuit from one folder of checkouts.
- The scope handoff: a Drafter or Finisher that keeps a `scope` attribute is told the grant's scope.

## [0.10.1] - 2026-10-12

- Version corrected after v0.10.0 (the held-result rule and the instrument isolation fix).

## [0.10.0] - 2026-10-12

- Held results: an `ACCEPT_UNVERIFIED` run is put back and saved under a digest; `warden keep` applies it
  only under a human grant for that exact digest.
- Instruments run with only their named roots on `PYTHONPATH`.
- Stops the run when Ghost's baseline has entries that match nothing. Restores the tree when saving a held
  result fails.

## [0.9.0] - 2026-10-10

- Closes the round 3 red-team holes: dirty folder refused, the suite result read from pytest's own report
  and exit status, the protected-file guard, the keep-test journal, Judge handling, seat checks, honest
  accounting. Hands Ghost's baseline report to the Judge. Declares Ghost Tools as the optional `ghost` extra.

## [0.8.0] - 2026-10-09

- Seat handshake: a seat must declare `requires_contract`; the output names `contract` and `versions`.
- Honest exit codes, honest "not measured", strict instrument readers, both Ghosts read honestly, the
  Drafter's skipped reasons surfaced, eleven false accepts closed, defect lifecycle moves checked.

## [0.7.0] and earlier - 2026-10-04 to 2026-10-08 (untagged)

- 2026-10-08: renamed from Elegant to Warden. Judge seat (only a third party can turn a run into ACCEPT),
  ASSAY in the loop (Ghost graded against the answer key first, floor default 3), the removal gate (keep
  test then comment-out test, never delete), seam checks, converging loop with a one-time Finisher, Rule 7
  test gate and Rule 9 audit file.
- 2026-10-07: tag team calls SWIZZLE; no write when SWIZZLE's proofs fail; the ASSAY link fails loudly
  instead of returning no specimens. Apache-2.0 licence.
- 2026-10-05: the Four Horsemen interface (typed handoffs, scoped grants, receipts).
- 2026-10-04: Elegant 0.1.0, the first commit.

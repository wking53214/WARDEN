# Stack role: Warden

**ASSURANCE (not the orchestrator path).**

The governor. Runs the loop and is the only part allowed to write. A named human grant, the target's suite green before and after, the adversary's proofs, the inspector's re-inspection, and a durable record. Never certifies itself.

## The circuit

Five repositories, one loop. Warden is the only one that writes, and nothing is
written without a named human.

| # | Part | Repository | Role |
|---|------|------------|------|
| 1 | Answer key | [ASSAY](https://github.com/wking53214/ASSAY) | Known failure modes with independently known answers; the inspector is graded against it before anything is written. |
| 2 | Inspector | [ghost_tools](https://github.com/wking53214/ghost_tools) (Ghost Buster) | Observes: finds defects; findings keep their identity across the loop; says what it could not look at. |
| 3 | Adversary | [SWIZZLE](https://github.com/wking53214/SWIZZLE) | Proves its own planted defects, scores the inspector against the answer key, attacks the governor's rules. |
| 4 | Governor | [Warden](https://github.com/wking53214/Warden) | Applies, measures, refuses and puts the tree back; the only part allowed to write; human grant, green suite before and after, durable record. |
| 5 | Evidence evaluator | [Judge](https://github.com/wking53214/Judge) | Reads the evidence of the whole run and says ACCEPT, REJECT or INSUFFICIENT; Warden reports INSUFFICIENT as a hold. |

**This table is the authoritative description of the circuit.** The README and the other documents repeat it and must agree with it. CNS is the shared contract layer: it supplies interoperability shapes and contracts and makes no governance decisions. Any actor's real change enters through Warden's claim seat (`--claim-commit` or `--claim-diff`);
an optional Drafter may propose one instead. No finisher is part of the circuit; one can still be seated by the explicit `--finisher` option.

```text
CODEBASE
   │
   ▼
SWIZZLE   proves its own instrument (12 planted-defect proofs must all hold)
ASSAY     grades the inspector against the answer key (the key is proven first)
   │         nothing is written if either fails
   ▼
CLAIM SEAT  a real change from any actor (--claim-commit or --claim-diff),
            or one proposal from an optional Drafter
   │
   ▼
┌─ WARDEN applies and measures ───────────────────────────────────────────┐
│  GHOST     observe: what is wrong (ghost-* ids)                          │
│  WARDEN    human grant · suite green before · apply · suite green after  │
│  GHOST     re-inspect: nothing new, or the change is put back            │
└──────────────────────────────────────────────────────────────────────────┘
   │
   ▼
SWIZZLE   attacks the governor; every scenario must be held
   │
   ▼
JUDGE     ACCEPT (stands) · REJECT (whole tree put back) · INSUFFICIENT (reported as a hold)
```

Known limit of the claim seat: the claim test (`--claim-test`) is the claimant's own, and a weak one lets a wrong patch through (6 of 8 wrong patches were accepted in a blind run on 8 sealed cases; see [docs/LIMITS.md](docs/LIMITS.md)).

Each seat declares `requires_contract = "1"` and reads and returns the shared rows defined in
CNS. Warden imports those rows from CNS (a required dependency, pinned at `v4.5.1`) and makes the decisions with them itself; CNS supplies shapes and decides nothing. Warden tells a Drafter, when one is seated, the grant's scope
(`documentation` or `code`) before it asks it.

**One command runs the circuit.** With a clone of each repository in one folder (names matched
without regard to case):

```bash
warden tagteam PATH --stack FOLDER --stack-manifest stack.json --claim-commit SHA --authorize "Your Name" --reason "why" --scope code
```

A bare `--stack` still requires all six checkouts (`ghost_tools`, `swizzle`, `assay`, `judge`,
`drafter` and `burnish`). Only a pinned `--stack-manifest` that omits `drafter` and `burnish`,
with a folder that lacks them, runs without them, and the run record lists `released_seats`.
Exit 0 means `ACCEPT` and nothing else does. Every run declines eight Ghost checks (mutate, kernel, structure, tests, project, secrets, correlate,
ledger) since ghost_tools 1.10.11; a record that says seven describes a dated earlier run.

A target that imports a sibling (every repository in this circuit does) is, to Ghost, a scan with a
gap, and the result is held as `ACCEPT_UNVERIFIED` rather than accepted. Join the siblings so the
boundary is measured: `--join PATH` for each, or `--stack-manifest FILE` with a pinned list
(`{"schema": "warden-stack/1", "contract": "1", "repos": {name: commit}}`, each commit the full
40 characters); every named checkout is verified at exactly that commit, with no uncommitted changes, and joined,
the target itself excepted. The manifest must name all five circuit members, `ghost_tools`, `swizzle`, `assay`, `judge` and `warden` (a manifest that omits any is a usage error naming it; the `warden` checkout in the folder is pinned and vetted like the others), and also `drafter` and `burnish` when the folder holds them (a pinned manifest that omits them, with a folder that lacks them,
releases them, and the record lists `released_seats`). An unnamed folder that is present is refused. Without a manifest
those folders still must have no uncommitted changes. The manifest is the shape CNS is meant to hold for the circuit.

## The tested set

Warden's CI runs against these sibling commits, each a full SHA. They are the last set this repository's CI tested on its
own; none is claimed to be the head of any repository's `main`, none is tagged, and a sibling may have moved on. Whether the
set that lands works together is checked by the `stack` job in the CNS repository, not here.
CNS is the exception: `pyproject.toml` pins it by the tag `v4.5.1`, spelled the same way in every repository of the
circuit, and its row gives the commit the tag is (a lightweight tag, so the row gives the commit it points at).
The ASSAY commit (`f16c2ec`, 0.11.10) has its cns extra at the CNS v4.4.0 tag, one release behind the pin here. The JUDGE commit (`1841e15`, 0.29.0) is the one the tag `v0.29.0` is on. It released `judge.signed_seat:SignedJudge`, the seat `tests/test_evidence_checked.py` uses. It has no rule for the three facts Warden sends in `claim_test.after`: the claim-test hardening that read them was merged to JUDGE's `main` (PR #84) and taken out again before any release (PR #85). It depends on CNS at the v4.5.1 tag, the pin here; Judge is installed with `--no-deps`. CNS's stack manifest (`contracts/warden-stack.json`) names its own set, which can be behind the table below. The Judge moved from 0.5.1 to 0.5.3 in an earlier set so that Warden's own `circuit` job exercises the rulings of the Judge that ships.
`pyproject.toml` pins the `ghost` extra to the same ghost_tools commit, and `tests/test_docs.py` fails if any
place that states one of them disagrees with the others.

| Repository | Version | Commit |
|---|---|---|
| ghost_tools | 1.11.0 | `2a550dd47627b84211b68e6b80f895d485361a7a` |
| SWIZZLE | 0.8.13 | `c55b4dc3af41c8c09786bfb05cbc57dd871adc57` |
| ASSAY | 0.11.10 | `f16c2ecd4adeeaefb2bd84d7dbe842efafcfdc1c` |
| JUDGE | 0.29.0 | `1841e15c34e0e3752353cbea961bfe281e0d48e5` |
| CNS | v4.5.1 | `37e336a9ce82f34c26e4e4d7d9ae9666596b5604` |

ASSAY's answer key needs numpy and matplotlib installed normally, with matplotlib's own dependencies (Pillow,
`packaging` and the rest). Installing them with `--no-deps` leaves 56 of the 60 claims proven, so the key is NOT PROVEN
and Ghost is not graded: install them with `pip install numpy matplotlib` (the CI `circuit` job pins the versions).

## Released from the circuit

DRAFTER, BURNISH and WATCHER_MCU are released from the circuit by owner ruling (2026-10-29). They are
not seats of the circuit Warden runs. Nothing was deleted, and each still works on its own as its
README describes. CNS holds the contracts and records the ruling in `docs/RELEASED_SEATS.md`. An
earlier recorded run (2026-10-14, every seat live on a scratch repository, `ACCEPT` under both grants;
see Warden's `docs/REGISTRY.json`) used the older circuit that seated them.

```text
Orchestrator path: Admission → OBSERVE/Keys → Locks → PERCEIVE → Decision → Conservation → Execution → Custody
Assurance: ASSAY · ghost_tools · SWIZZLE · Warden · Judge  (this circuit, off the orchestrator path)
```

CNS (public, github.com/wking53214/CNS) holds the interoperability contracts. No repository in the circuit modifies it.

See [README.md](README.md).

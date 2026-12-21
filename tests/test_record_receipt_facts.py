"""The record's claim row carries the receipt's two facts, so a record checked with its MAC covers them (1.2.0).

The receipt names who approved (with the approver's key fingerprint when the approval was signed) and the final
verdict, but the receipt has no MAC. The claim row now carries the same two facts as `authority_provenance` and
`final_verdict`, worked out by the same helpers in `warden.approval`, so they sit under `record_mac` and
`watcher narrate --verify` checks them. The receipt itself is still unsigned.
"""

import json

import pytest

from warden import record_mac
from warden.authorization import grant
from warden.claimrow import KEYS, claim_row
from warden.tagteam import TagTeam

from fakes import FakeDrafter
from test_horsemen_circuit import cli, measured  # noqa: F401  (fixtures)

KEY = "unit-test-key-0123456789abcdef"
FACTS = ("authority_provenance", "final_verdict")


def _signed_run(cli):  # noqa: F811
    keyfile = cli.tmp / "record.key"
    keyfile.write_text(KEY, encoding="utf-8")
    out = cli.tmp / "receipt.json"
    code, record, _ = cli("--receipt", str(out), "--record-key-file", str(keyfile))
    return code, record, json.loads(out.read_text(encoding="utf-8"))


def test_a_signed_approval_puts_the_receipts_fingerprint_and_verdict_in_the_signed_record(cli, signed_by_person):  # noqa: F811
    code, record, receipt = _signed_run(cli)
    assert code == 0 and record["decision"] == "ACCEPT" and record_mac.matches(record, KEY.encode())
    claim = record["claim"]
    assert claim["authority_provenance"] == receipt["authority_provenance"]
    assert "signed with key SHA256:test" in claim["authority_provenance"]
    assert claim["final_verdict"] == receipt["final_verdict"] == "APPROVED"


@pytest.mark.parametrize("field,value", [
    ("authority_provenance", "approved by william, signed with key SHA256:another"),
    ("final_verdict", "REQUIRES_HUMAN_REVIEW"),
])
def test_editing_either_fact_in_a_signed_record_fails_its_mac(cli, signed_by_person, field, value):  # noqa: F811
    _, record, _ = _signed_run(cli)
    assert record["claim"][field] != value and record_mac.matches(record, KEY.encode())
    edited = {**record, "claim": {**record["claim"], field: value}}
    assert not record_mac.matches(edited, KEY.encode())


def test_an_unsigned_record_with_an_unverified_approver_says_what_the_receipt_says(cli):  # noqa: F811
    out = cli.tmp / "receipt.json"
    _, record, _ = cli("--receipt", str(out))
    receipt = json.loads(out.read_text(encoding="utf-8"))
    assert record_mac.FIELD not in record
    claim = record["claim"]
    assert claim["authority_provenance"] == receipt["authority_provenance"] and "NOT verified" in claim["authority_provenance"]
    assert claim["final_verdict"] == receipt["final_verdict"] == "REQUIRES_HUMAN_REVIEW"


def test_a_run_with_no_grant_has_neither_fact(tmp_path):
    (tmp_path / "NOTE.md").write_text("old note\n", encoding="utf-8")
    result = TagTeam(drafter=FakeDrafter(steps=("new note\n",))).run(tmp_path, findings=[], authorization=None)
    row = claim_row(result, None)
    assert tuple(row) == KEYS and all(f in KEYS for f in FACTS)
    assert row["authority_provenance"] is None and row["final_verdict"] is None


def test_the_row_and_the_receipt_take_the_facts_from_one_helper(tmp_path):
    (tmp_path / "NOTE.md").write_text("old note\n", encoding="utf-8")
    auth = grant("william", "transform", str(tmp_path.resolve()), "documentation", "row test",
                 verified_by="signature", approver_key="SHA256:abc")
    result = TagTeam(drafter=FakeDrafter(steps=("new note\n",))).run(tmp_path, findings=[], authorization=auth)
    row = claim_row(result, auth)
    from warden import approval
    assert row["authority_provenance"] == approval.provenance(auth) == "approved by william, signed with key SHA256:abc"
    assert row["final_verdict"] == approval.final_verdict(result.decision, auth)

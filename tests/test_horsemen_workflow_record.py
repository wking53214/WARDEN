"""The horsemen workflow records what really happened: the revision a reinspection describes, the phases an
authorization rests on, and the exact proposal a grant approved (history sweep DR-G9-015, 014 and 006)."""

import pytest

from warden.horsemen import HorsemenWorkflow
from warden.horsemen.adapters import GhostFinding
from warden.horsemen.authorization_scope import ChangeClass
from warden.horsemen.contracts import HandoffKind

BASE = "0" * 40
AFTER = "1" * 40


def _flow_to_transform():
    wf = HorsemenWorkflow(require_prior_phases=False)
    st = wf.start(repository="repo", baseline_id="b-1", baseline_sha=BASE,
                  change_class=ChangeClass.DOCUMENTATION_ONLY)
    wf.ingest_specimens(st.workflow_id, [])
    wf.ingest_findings(st.workflow_id, [GhostFinding("g-1", "dead", "low", "a.md")])
    wf.propose(st.workflow_id, {"proposal_id": "p-1"})
    wf.authorize(st.workflow_id, actor="human", operation="edit", subject="a.md", reason="record test")
    wf.transform(st.workflow_id, current_sha=BASE, operation="edit", subject="a.md", edit_fn=lambda: ["a.md"])
    return wf, st


def _finding_handoffs(st):
    return [h for h in st.handoffs if h.kind == HandoffKind.FINDING]


def test_a_reinspection_is_stamped_with_the_post_change_revision():
    wf, st = _flow_to_transform()
    wf.ingest_findings(st.workflow_id, [], phase="reinspect", repository_sha=AFTER)
    inspect, reinspect = _finding_handoffs(st)
    assert inspect.repository_sha == BASE
    assert reinspect.repository_sha == AFTER


def test_a_reinspection_after_a_transform_without_a_revision_is_refused():
    wf, st = _flow_to_transform()
    with pytest.raises(ValueError, match="post-change revision"):
        wf.ingest_findings(st.workflow_id, [], phase="reinspect")
    assert len(_finding_handoffs(st)) == 1


def test_a_reinspection_with_nothing_changed_still_defaults_to_the_baseline():
    wf = HorsemenWorkflow()
    st = wf.start(repository="repo", baseline_id="b-1", baseline_sha=BASE,
                  change_class=ChangeClass.DOCUMENTATION_ONLY)
    wf.ingest_findings(st.workflow_id, [], phase="reinspect")
    assert _finding_handoffs(st)[0].repository_sha == BASE


def _strict_flow():
    wf = HorsemenWorkflow(require_prior_phases=True)
    st = wf.start(repository="repo", baseline_id="b-1", baseline_sha=BASE,
                  change_class=ChangeClass.DOCUMENTATION_ONLY)
    return wf, st


def _authorize(wf, st):
    return wf.authorize(st.workflow_id, actor="human", operation="edit", subject="a.md", reason="order test")


def test_a_strict_workflow_refuses_a_grant_before_the_earlier_phases():
    from warden.authorization import Unauthorized
    wf, st = _strict_flow()
    wf.propose(st.workflow_id, {"proposal_id": "p-1"})
    with pytest.raises(Unauthorized, match="ASSAY, GHOST_INSPECT, SWIZZLE_ADVERSARIAL"):
        _authorize(wf, st)
    wf.ingest_specimens(st.workflow_id, [])
    wf.ingest_findings(st.workflow_id, [])
    with pytest.raises(Unauthorized, match="SWIZZLE_ADVERSARIAL"):
        _authorize(wf, st)
    assert st.grant is None


def test_a_strict_workflow_grants_once_every_earlier_phase_is_recorded():
    wf, st = _strict_flow()
    wf.ingest_specimens(st.workflow_id, [])
    wf.ingest_findings(st.workflow_id, [])
    wf.ingest_adversarial(st.workflow_id, [])
    wf.propose(st.workflow_id, {"proposal_id": "p-1"})
    assert _authorize(wf, st).base.granted


def test_the_circuit_builds_a_strict_workflow(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from warden.authorization import grant
    from warden.horsemen import circuit
    seen = {}

    class Built(Exception):
        pass

    class Spy(circuit.HorsemenWorkflow):
        def __init__(self, **kw):
            seen.update(kw)
            raise Built

    monkeypatch.setattr(circuit, "HorsemenWorkflow", Spy)
    auth = grant("human", "transform", str(tmp_path), "documentation", "circuit test")
    with pytest.raises(Built):
        circuit.receipt_for_run(result=SimpleNamespace(baseline="b-1"), target=tmp_path, authorization=auth,
                                baseline_sha=BASE)
    assert seen.get("require_prior_phases") is True


def _flow_to_grant():
    wf = HorsemenWorkflow(require_prior_phases=False)
    st = wf.start(repository="repo", baseline_id="b-1", baseline_sha=BASE,
                  change_class=ChangeClass.DOCUMENTATION_ONLY)
    wf.propose(st.workflow_id, {"proposal_id": "p-1", "edits": ["a.md"]})
    wf.authorize(st.workflow_id, actor="human", operation="edit", subject="a.md", reason="binding test")
    return wf, st


def _transform(wf, st):
    return wf.transform(st.workflow_id, current_sha=BASE, operation="edit", subject="a.md",
                        edit_fn=lambda: ["a.md"])


def test_the_grant_records_the_digest_of_the_proposal_it_approved():
    from warden.horsemen.workflow import proposal_digest
    wf, st = _flow_to_grant()
    auth = next(h for h in st.handoffs if h.kind == HandoffKind.AUTHORIZATION)
    assert auth.payload["proposal_digest"] == proposal_digest(st.proposal_payload) == st.proposal_digest
    assert _transform(wf, st) == ["a.md"]


def test_a_proposal_edited_after_the_grant_is_refused():
    from warden.authorization import Unauthorized
    wf, st = _flow_to_grant()
    st.proposal_payload["edits"].append("b.md")
    with pytest.raises(Unauthorized, match="proposal changed"):
        _transform(wf, st)
    assert st.files_changed == []


def test_a_new_proposal_after_the_grant_is_refused():
    from warden.authorization import Unauthorized
    wf, st = _flow_to_grant()
    wf.propose(st.workflow_id, {"proposal_id": "p-2", "edits": ["a.md"]})
    with pytest.raises(Unauthorized, match="proposal changed"):
        _transform(wf, st)


def test_a_phase_record_cannot_be_rewritten():
    import dataclasses
    wf, st = _flow_to_grant()
    with pytest.raises(dataclasses.FrozenInstanceError):
        st.phases[-1].result = "DENIED"


def test_a_workflow_is_strict_by_default():
    from warden.authorization import Unauthorized
    wf = HorsemenWorkflow()
    assert wf.require_prior_phases is True
    st = wf.start(repository="repo", baseline_id="b-1", baseline_sha=BASE,
                  change_class=ChangeClass.DOCUMENTATION_ONLY)
    wf.propose(st.workflow_id, {"proposal_id": "p-1"})
    with pytest.raises(Unauthorized, match="ASSAY, GHOST_INSPECT, SWIZZLE_ADVERSARIAL"):
        _authorize(wf, st)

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
    wf = HorsemenWorkflow()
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

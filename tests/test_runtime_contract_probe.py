import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control_plane.runtime_contract_probe import probe_runtime_contracts


def assignment(**overrides):
    record = {
        "contract_type": "DispatchAssignment",
        "assignment_id": "assign-1",
        "task_id": "task-1",
        "idempotency_key": "idem-123456789012",
        "target_head": "abcdef1",
        "status": "dispatched",
        "acceptance_authority": False,
    }
    record.update(overrides)
    return record


def lease(**overrides):
    record = {
        "contract_type": "WorkerLease",
        "lease_id": "lease-1",
        "assignment_id": "assign-1",
        "target_head": "abcdef1",
        "status": "active",
        "expires_at": "2026-06-15T10:00:00Z",
    }
    record.update(overrides)
    return record


def source_lock(**overrides):
    record = {
        "contract_type": "SourceLock",
        "lock_id": "lock-1",
        "assignment_id": "assign-1",
        "lease_id": "lease-1",
        "repo_id": "repo-1",
        "path_set": ["control_plane/a.py"],
        "lock_mode": "write",
        "status": "active",
    }
    record.update(overrides)
    return record


def failure(**overrides):
    record = {
        "contract_type": "FailureRecord",
        "failure_id": "failure-1",
        "assignment_id": "assign-1",
        "failure_type": "timeout",
        "retryable": True,
    }
    record.update(overrides)
    return record


def audit(**overrides):
    record = {
        "contract_type": "AuditEvent",
        "event_id": "audit-1",
        "assignment_id": "assign-1",
        "event_type": "heartbeat_recorded",
    }
    record.update(overrides)
    return record


def violation_codes(records):
    return {violation.code for violation in probe_runtime_contracts(records)}


def test_clean_runtime_contract_records_have_no_violations():
    records = [
        assignment(status="completed", lease_id="lease-1", completed_at="2026-06-15T09:59:00Z"),
        lease(),
        source_lock(status="released"),
    ]

    assert probe_runtime_contracts(records) == []


def test_duplicate_dispatch_is_detected():
    records = [
        assignment(assignment_id="assign-1", status="queued"),
        assignment(assignment_id="assign-2", status="leased"),
    ]

    assert "DUPLICATE_DISPATCH" in violation_codes(records)


def test_expired_lease_completion_is_detected():
    records = [
        assignment(status="completed", lease_id="lease-1", completed_at="2026-06-15T10:01:00Z"),
        lease(status="expired"),
    ]

    assert "STALE_LEASE_COMPLETION" in violation_codes(records)


def test_overlap_source_lock_is_detected():
    records = [
        source_lock(lock_id="lock-1", path_set=["control_plane"]),
        source_lock(lock_id="lock-2", assignment_id="assign-2", path_set=["control_plane/runtime_contract_probe.py"]),
    ]

    assert "OVERLAP_SOURCE_LOCK" in violation_codes(records)


def test_cancellation_after_completion_requires_failure_record():
    records = [
        assignment(
            status="completed",
            completed_at="2026-06-15T10:00:00Z",
            cancellation_requested_at="2026-06-15T10:01:00Z",
        ),
    ]

    assert "CANCELLATION_AFTER_COMPLETION" in violation_codes(records)


def test_cancellation_after_completion_is_allowed_when_failure_recorded():
    records = [
        assignment(
            status="completed",
            completed_at="2026-06-15T10:00:00Z",
            cancellation_requested_at="2026-06-15T10:01:00Z",
        ),
        failure(failure_type="cancellation_after_completion", retryable=False),
    ]

    assert "CANCELLATION_AFTER_COMPLETION" not in violation_codes(records)


def test_retry_non_retryable_failure_is_detected():
    records = [
        failure(retryable=False),
        audit(event_type="retry_scheduled"),
    ]

    assert "RETRY_NON_RETRYABLE_FAILURE" in violation_codes(records)


def test_dispatch_success_cannot_claim_task_success():
    records = [
        assignment(status="completed", task_success=True),
    ]

    assert "DISPATCH_PROMOTED_TO_TASK_SUCCESS" in violation_codes(records)

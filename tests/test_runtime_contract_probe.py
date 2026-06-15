import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control_plane.runtime_contract_probe import (
    DryRunRuntimeStateMachine,
    probe_runtime_contracts,
)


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


def runtime_authorization(**overrides):
    record = {
        "contract_type": "RuntimeAuthorization",
        "authorization_id": "auth-1",
        "assignment_id": "assign-1",
        "task_id": "task-1",
        "status": "active",
        "scopes": ["paper_real_content", "writelab_live_dispatch"],
        "authorized_at": "2026-06-15T09:00:00Z",
        "expires_at": "2026-06-15T11:00:00Z",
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


def test_state_machine_records_happy_path_without_final_verdict():
    machine = DryRunRuntimeStateMachine()

    assert machine.dispatch_assignment(assignment()).allowed
    assert machine.acquire_lease(lease()).allowed
    assert machine.record_heartbeat("lease-1", "2026-06-15T09:50:00Z").allowed
    assert machine.acquire_source_lock(source_lock()).allowed
    result = machine.complete_assignment(
        "assign-1",
        "lease-1",
        "2026-06-15T09:59:00Z",
        "abcdef1",
    )

    completed = next(record for record in machine.records if record.get("contract_type") == "DispatchAssignment")
    assert result.allowed
    assert completed["status"] == "completed"
    assert completed["acceptance_authority"] is False
    assert "task_success" not in completed
    assert "final_verdict" not in completed
    assert probe_runtime_contracts(machine.records) == []


def test_state_machine_duplicate_dispatch_blocks_second_active_assignment():
    machine = DryRunRuntimeStateMachine()

    first = machine.dispatch_assignment(assignment(assignment_id="assign-1"))
    second = machine.dispatch_assignment(assignment(assignment_id="assign-2"))

    active_assignments = [
        record for record in machine.records
        if record.get("contract_type") == "DispatchAssignment"
        and record.get("status") in {"created", "queued", "leased", "dispatched"}
    ]
    assert first.allowed
    assert not second.allowed
    assert second.code == "DUPLICATE_DISPATCH"
    assert len(active_assignments) == 1
    assert any(record.get("event_type") == "duplicate_dispatch_detected" for record in machine.records)
    assert any(record.get("failure_type") == "duplicate_dispatch" for record in machine.records)


def test_state_machine_blocks_stale_completion():
    machine = DryRunRuntimeStateMachine([
        assignment(status="leased", lease_id="lease-1"),
        lease(status="expired"),
    ])

    result = machine.complete_assignment(
        "assign-1",
        "lease-1",
        "2026-06-15T10:01:00Z",
        "abcdef1",
    )

    assert not result.allowed
    assert result.code == "STALE_LEASE_COMPLETION"
    assert any(record.get("event_type") == "completion_rejected_stale" for record in machine.records)
    assert any(record.get("failure_type") == "stale_completion" for record in machine.records)


def test_state_machine_blocks_overlap_source_lock():
    machine = DryRunRuntimeStateMachine([
        source_lock(lock_id="lock-1", path_set=["control_plane"]),
    ])

    result = machine.acquire_source_lock(
        source_lock(
            lock_id="lock-2",
            assignment_id="assign-2",
            lease_id="lease-2",
            path_set=["control_plane/runtime_contract_probe.py"],
        )
    )

    assert not result.allowed
    assert result.code == "OVERLAP_SOURCE_LOCK"
    assert any(record.get("event_type") == "source_lock_conflict" for record in machine.records)
    assert any(record.get("failure_type") == "source_lock_conflict" for record in machine.records)


def test_state_machine_cancellation_after_completion_is_audit_only():
    machine = DryRunRuntimeStateMachine([
        assignment(status="completed", completed_at="2026-06-15T10:00:00Z"),
    ])

    result = machine.cancel_assignment(
        "assign-1",
        "2026-06-15T10:01:00Z",
        reason="late user cancellation",
    )

    completed = next(record for record in machine.records if record.get("contract_type") == "DispatchAssignment")
    assert result.allowed
    assert result.code == "CANCELLATION_AUDIT_ONLY"
    assert completed["status"] == "completed"
    assert any(record.get("event_type") == "assignment_cancelled" for record in machine.records)
    assert any(record.get("failure_type") == "cancellation_after_completion" for record in machine.records)


def test_state_machine_blocks_retry_non_retryable_failure():
    machine = DryRunRuntimeStateMachine([
        failure(retryable=False),
    ])

    result = machine.retry_assignment("assign-1")

    assert not result.allowed
    assert result.code == "RETRY_NON_RETRYABLE_FAILURE"
    assert any(record.get("event_type") == "retry_rejected" for record in machine.records)
    assert any(record.get("failure_type") == "retry_non_retryable" for record in machine.records)


def test_probe_blocks_paper_real_content_live_without_runtime_authorization():
    records = [
        assignment(
            task_domain="paper",
            dispatch_method="writelab_live",
            paper_data_classification="real_paper_full_text",
            created_at="2026-06-15T10:00:00Z",
        ),
    ]

    assert "RUNTIME_AUTHORIZATION_REQUIRED" in violation_codes(records)


def test_probe_allows_synthetic_paper_dry_run_without_runtime_authorization():
    records = [
        assignment(
            task_domain="paper",
            dispatch_method="dry_run_only",
            paper_data_classification="synthetic",
            created_at="2026-06-15T10:00:00Z",
        ),
    ]

    assert "RUNTIME_AUTHORIZATION_REQUIRED" not in violation_codes(records)


def test_probe_blocks_real_paper_content_even_when_dispatch_is_dry_run():
    records = [
        assignment(
            task_domain="paper",
            dispatch_method="dry_run_only",
            paper_data_classification="real_paper_full_text",
            created_at="2026-06-15T10:00:00Z",
        ),
    ]

    assert "RUNTIME_AUTHORIZATION_REQUIRED" in violation_codes(records)


def test_probe_blocks_synthetic_paper_live_writelab_without_runtime_authorization():
    records = [
        assignment(
            task_domain="paper",
            dispatch_method="writelab_live",
            paper_data_classification="synthetic",
            created_at="2026-06-15T10:00:00Z",
        ),
    ]

    assert "RUNTIME_AUTHORIZATION_REQUIRED" in violation_codes(records)


def test_state_machine_blocks_paper_live_dispatch_without_runtime_authorization():
    machine = DryRunRuntimeStateMachine()

    result = machine.dispatch_assignment(
        assignment(
            task_domain="paper",
            dispatch_method="writelab_live",
            paper_data_classification="real_paper_full_text",
            created_at="2026-06-15T10:00:00Z",
        )
    )

    active_assignments = [
        record for record in machine.records
        if record.get("contract_type") == "DispatchAssignment"
    ]
    assert not result.allowed
    assert result.code == "RUNTIME_AUTHORIZATION_REQUIRED"
    assert active_assignments == []
    assert any(record.get("event_type") == "runtime_authorization_required" for record in machine.records)
    assert any(record.get("failure_type") == "runtime_authorization_missing" for record in machine.records)


def test_state_machine_allows_paper_live_dispatch_with_fresh_scoped_runtime_authorization():
    machine = DryRunRuntimeStateMachine([
        runtime_authorization(),
    ])

    result = machine.dispatch_assignment(
        assignment(
            task_domain="paper",
            dispatch_method="writelab_live",
            paper_data_classification="real_paper_full_text",
            created_at="2026-06-15T10:00:00Z",
        )
    )

    dispatched = next(record for record in machine.records if record.get("contract_type") == "DispatchAssignment")
    assert result.allowed
    assert dispatched["status"] == "dispatched"
    assert dispatched["acceptance_authority"] is False
    assert "task_success" not in dispatched
    assert "final_verdict" not in dispatched
    assert "RUNTIME_AUTHORIZATION_REQUIRED" not in violation_codes(machine.records)


def test_state_machine_blocks_paper_live_dispatch_with_expired_runtime_authorization():
    machine = DryRunRuntimeStateMachine([
        runtime_authorization(expires_at="2026-06-15T09:59:59Z"),
    ])

    result = machine.dispatch_assignment(
        assignment(
            task_domain="paper",
            dispatch_method="writelab_live",
            paper_data_classification="real_paper_full_text",
            created_at="2026-06-15T10:00:00Z",
        )
    )

    assert not result.allowed
    assert result.code == "RUNTIME_AUTHORIZATION_REQUIRED"

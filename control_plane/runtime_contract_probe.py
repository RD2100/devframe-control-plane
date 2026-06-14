"In-memory checks for Phase 1/2-pre control-plane runtime contracts."
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable


ACTIVE_ASSIGNMENT_STATUSES = {"created", "queued", "leased", "dispatched"}
ACTIVE_LOCK_STATUSES = {"requested", "active"}
WRITE_LOCK_MODES = {"write", "exclusive"}
PROMOTION_FIELDS = {
    "task_success",
    "task_accepted",
    "reviewer_accepted",
    "governance_accepted",
    "release_approved",
    "final_verdict",
}


@dataclass(frozen=True)
class ProbeViolation:
    code: str
    message: str
    record_id: str = ""


def probe_runtime_contracts(records: Iterable[dict[str, Any]]) -> list[ProbeViolation]:
    """Detect unsafe coordination states without touching external runtime."""
    record_list = list(records)
    assignments = _by_id(record_list, "DispatchAssignment", "assignment_id")
    leases = _by_id(record_list, "WorkerLease", "lease_id")
    failures = [r for r in record_list if r.get("contract_type") == "FailureRecord"]
    audits = [r for r in record_list if r.get("contract_type") == "AuditEvent"]
    violations: list[ProbeViolation] = []

    violations.extend(_check_dispatch_promotion(assignments.values()))
    violations.extend(_check_duplicate_dispatch(assignments.values()))
    violations.extend(_check_stale_completion(assignments.values(), leases))
    violations.extend(_check_overlap_locks(record_list))
    violations.extend(_check_cancellation_after_completion(assignments.values(), failures))
    violations.extend(_check_retry_non_retryable(failures, audits))
    return violations


def _by_id(records: list[dict[str, Any]], contract_type: str, id_field: str) -> dict[str, dict[str, Any]]:
    return {
        record[id_field]: record
        for record in records
        if record.get("contract_type") == contract_type and record.get(id_field)
    }


def _check_dispatch_promotion(assignments: Iterable[dict[str, Any]]) -> list[ProbeViolation]:
    violations: list[ProbeViolation] = []
    for assignment in assignments:
        assignment_id = assignment.get("assignment_id", "")
        if assignment.get("acceptance_authority") is not False:
            violations.append(ProbeViolation(
                "DISPATCH_PROMOTED_TO_TASK_SUCCESS",
                "DispatchAssignment must not carry acceptance authority.",
                assignment_id,
            ))
        promoted_fields = sorted(PROMOTION_FIELDS.intersection(assignment))
        if promoted_fields:
            violations.append(ProbeViolation(
                "DISPATCH_PROMOTED_TO_TASK_SUCCESS",
                f"DispatchAssignment contains final-success fields: {', '.join(promoted_fields)}.",
                assignment_id,
            ))
    return violations


def _check_duplicate_dispatch(assignments: Iterable[dict[str, Any]]) -> list[ProbeViolation]:
    active_by_key: dict[str, list[str]] = {}
    for assignment in assignments:
        if assignment.get("status") not in ACTIVE_ASSIGNMENT_STATUSES:
            continue
        key = assignment.get("idempotency_key")
        if not key:
            continue
        active_by_key.setdefault(key, []).append(assignment.get("assignment_id", ""))

    return [
        ProbeViolation(
            "DUPLICATE_DISPATCH",
            f"Active idempotency key is used by multiple assignments: {', '.join(ids)}.",
            key,
        )
        for key, ids in active_by_key.items()
        if len(ids) > 1
    ]


def _check_stale_completion(
    assignments: Iterable[dict[str, Any]],
    leases: dict[str, dict[str, Any]],
) -> list[ProbeViolation]:
    violations: list[ProbeViolation] = []
    for assignment in assignments:
        if assignment.get("status") != "completed":
            continue
        lease = leases.get(assignment.get("lease_id", ""))
        if not lease:
            continue
        assignment_id = assignment.get("assignment_id", "")
        completed_at = _parse_time(assignment.get("completed_at"))
        expires_at = _parse_time(lease.get("expires_at"))
        if completed_at and expires_at and completed_at > expires_at:
            violations.append(ProbeViolation(
                "STALE_LEASE_COMPLETION",
                "Completion arrived after WorkerLease expiry.",
                assignment_id,
            ))
        if lease.get("status") in {"expired", "cancelled", "stale", "rejected"}:
            violations.append(ProbeViolation(
                "STALE_LEASE_COMPLETION",
                f"Completion references inactive WorkerLease status: {lease.get('status')}.",
                assignment_id,
            ))
        if assignment.get("target_head") != lease.get("target_head"):
            violations.append(ProbeViolation(
                "STALE_LEASE_COMPLETION",
                "Completion target_head does not match WorkerLease target_head.",
                assignment_id,
            ))
    return violations


def _check_overlap_locks(records: list[dict[str, Any]]) -> list[ProbeViolation]:
    locks = [
        record for record in records
        if record.get("contract_type") == "SourceLock"
        and record.get("status") in ACTIVE_LOCK_STATUSES
    ]
    violations: list[ProbeViolation] = []
    for index, left in enumerate(locks):
        for right in locks[index + 1:]:
            if left.get("repo_id") != right.get("repo_id"):
                continue
            if not _paths_overlap(left.get("path_set", []), right.get("path_set", [])):
                continue
            if {left.get("lock_mode"), right.get("lock_mode")}.isdisjoint(WRITE_LOCK_MODES):
                continue
            violations.append(ProbeViolation(
                "OVERLAP_SOURCE_LOCK",
                f"Overlapping active SourceLock records: {left.get('lock_id')} and {right.get('lock_id')}.",
                left.get("lock_id", ""),
            ))
    return violations


def _check_cancellation_after_completion(
    assignments: Iterable[dict[str, Any]],
    failures: list[dict[str, Any]],
) -> list[ProbeViolation]:
    failure_keys = {
        failure.get("assignment_id")
        for failure in failures
        if failure.get("failure_type") == "cancellation_after_completion"
    }
    violations: list[ProbeViolation] = []
    for assignment in assignments:
        completed_at = _parse_time(assignment.get("completed_at"))
        cancellation_at = _parse_time(assignment.get("cancellation_requested_at"))
        assignment_id = assignment.get("assignment_id", "")
        if completed_at and cancellation_at and cancellation_at > completed_at and assignment_id not in failure_keys:
            violations.append(ProbeViolation(
                "CANCELLATION_AFTER_COMPLETION",
                "Cancellation after completion must be recorded as a FailureRecord.",
                assignment_id,
            ))
    return violations


def _check_retry_non_retryable(
    failures: list[dict[str, Any]],
    audits: list[dict[str, Any]],
) -> list[ProbeViolation]:
    non_retryable = {
        failure.get("assignment_id")
        for failure in failures
        if failure.get("retryable") is False
    }
    violations: list[ProbeViolation] = []
    for audit in audits:
        assignment_id = audit.get("assignment_id")
        if audit.get("event_type") == "retry_scheduled" and assignment_id in non_retryable:
            violations.append(ProbeViolation(
                "RETRY_NON_RETRYABLE_FAILURE",
                "Retry was scheduled for a non-retryable failure.",
                assignment_id or "",
            ))
    return violations


def _paths_overlap(left_paths: Iterable[str], right_paths: Iterable[str]) -> bool:
    for left in left_paths:
        left_norm = _normalize_path(left)
        for right in right_paths:
            right_norm = _normalize_path(right)
            if left_norm == right_norm:
                return True
            if left_norm.startswith(f"{right_norm}/") or right_norm.startswith(f"{left_norm}/"):
                return True
    return False


def _normalize_path(path: str) -> str:
    return path.replace("\\", "/").strip("/").lower()


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    if not isinstance(value, str):
        return None
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed

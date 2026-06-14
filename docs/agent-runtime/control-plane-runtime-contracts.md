# Control Plane Runtime Contracts (Phase 1/2-pre)

> Status: contract layer only. These contracts prepare future dry-run runtime work; they do not start workers, run dispatch, or authorize live execution.

## Purpose

The control-plane runtime contract layer records the inputs needed to coordinate delegated work safely:

- `DispatchAssignment`: what logical work was assigned and how duplicate dispatch is detected.
- `WorkerLease`: which worker temporarily owns an assignment and when that ownership expires.
- `SourceLock`: which repository paths are protected during the lease. This is a runtime path lock and is distinct from `SourceLockRecord`, which pins external skill sources for Phase 6 quarantine review.
- `AuditEvent`: append-only facts about assignment, lease, lock, heartbeat, retry, cancellation, and rejection events.
- `FailureRecord`: typed coordination failures that block unsafe promotion or retry.

The schema is [control-plane-runtime-contracts.schema.json](../../schemas/agent-runtime/control-plane-runtime-contracts.schema.json).

## Operational Boundary

Control-plane owns orchestration facts, not task truth.

It may report that a dispatch record, dry-run submission, lease, heartbeat, source lock, stage result, or evidence artifact was mechanically produced. It must not convert those mechanical statuses into task success, reviewer acceptance, release approval, or final verdict.

`dispatch success != task success`.

`dry_run_success != reviewer accepted`.

`completed assignment != accepted TaskSpec`.

### Owns

- Assignment identity, idempotency, queue status, and dispatch metadata.
- Worker lease acquisition, heartbeat timestamps, expiry, renewal, release, and stale detection.
- Runtime source/path lock requests, conflicts, expiry, release, and cancellation.
- Audit events for coordination decisions and rejected transitions.
- Failure records that describe why a completion, retry, or dispatch action was blocked.

### Does Not Own

- Final TaskSpec semantics.
- Reviewer verdicts.
- Governance acceptance.
- Release approval.
- Claims that code changes are correct.
- Claims that a worker completion proves task success.

### Cannot Claim Final Success

Any final success claim must come from the independent reviewer, governance gate, or human authorization path. Control-plane records can be evidence inputs to that path, but they are not the verdict.

## Contract Summaries

### DispatchAssignment

Records a single logical dispatch attempt.

Required identity fields:

- `assignment_id`
- `plan_id`
- `task_id`
- `task_spec_ref`
- `idempotency_key`
- `worker_role`
- `target_repo`
- `target_path`
- `target_head`

Required safety fields:

- `read_set`
- `write_set`
- `forbidden_paths`
- `acceptance_authority: false`
- `runtime_execution_authorized: false`

Status lifecycle:

```text
created -> queued -> leased -> dispatched -> completed
                                  |            |
                                  |            -> failed
                                  |            -> blocked
                                  -> cancelled
                                  -> expired
```

`completed` means the worker returned a completion packet. It does not mean the task passed review.

### WorkerLease

Records temporary worker ownership of an assignment.

Required identity fields:

- `lease_id`
- `assignment_id`
- `task_id`
- `worker_id`
- `worker_role`
- `target_repo`
- `target_path`
- `target_head`

Required timing fields:

- `acquired_at`
- `expires_at`
- `heartbeat_at`

Required completion policy:

- `reject_if_lease_expired: true`
- `reject_if_head_changed: true`
- `reject_if_assignment_cancelled: true`

Status lifecycle:

```text
offered -> active -> renewed -> released
                       |       -> expired
                       |       -> cancelled
                       |       -> stale
                       -> rejected
```

A completion received after `expires_at`, after cancellation, or against a different `target_head` must be rejected as stale.

### SourceLock

Records runtime protection for repository paths.

Required identity fields:

- `lock_id`
- `assignment_id`
- `lease_id`
- `repo_id`
- `repo_path`
- `target_head`

Required conflict fields:

- `lock_scope`: `repo`, `directory`, or `file_set`
- `lock_mode`: `read`, `write`, or `exclusive`
- `path_set`
- `conflict_policy`: `block`, `serialize`, or `human_required`
- `protected_files_touched`

Status lifecycle:

```text
requested -> active -> released
                    -> expired
                    -> conflict
                    -> cancelled
```

Overlapping write or exclusive locks cannot run in parallel unless a future runtime explicitly serializes them and records that serialization.

### AuditEvent

Records append-only coordination facts.

Important event types:

- `duplicate_dispatch_detected`
- `lease_acquired`
- `heartbeat_recorded`
- `source_lock_conflict`
- `completion_rejected_stale`
- `assignment_cancelled`
- `retry_rejected`
- `final_verdict_refused`

Audit events are evidence. They are not GateResult, Review, or ExecutionReport verdicts.

### FailureRecord

Records coordination failures that must block unsafe state promotion.

Important failure types:

- `duplicate_dispatch`
- `stale_completion`
- `lease_expired`
- `source_lock_conflict`
- `cancellation_after_completion`
- `retry_non_retryable`
- `timeout`
- `runtime_unavailable`
- `artifact_missing`

`final_verdict_allowed` must be `false`.

## Dry-Run Negative Cases

These are design inputs for future runtime tests. They are not executed in Phase 1/2-pre.

### Duplicate Dispatch

Input:

- Two `DispatchAssignment` records with the same `idempotency_key`, `task_id`, and active lifecycle window.

Expected dry-run behavior:

- Do not create a second active lease.
- Link to the existing assignment or block the duplicate.
- Emit `AuditEvent.event_type = duplicate_dispatch_detected`.
- Emit `FailureRecord.failure_type = duplicate_dispatch` if the duplicate cannot be idempotently linked.

### Stale Lease Completion

Input:

- `WorkerLease.status = expired` or completion timestamp after `expires_at`.
- Or completion `target_head` does not match the lease `target_head`.

Expected dry-run behavior:

- Reject completion.
- Emit `AuditEvent.event_type = completion_rejected_stale`.
- Emit `FailureRecord.failure_type = stale_completion` or `lease_expired`.
- Do not set TaskSpec, review, or governance status to pass.

### Overlap Lock

Input:

- Two active `SourceLock` records with overlapping `path_set`.
- At least one lock uses `write` or `exclusive`.

Expected dry-run behavior:

- Block, serialize, or require a human decision according to `conflict_policy`.
- Emit `AuditEvent.event_type = source_lock_conflict`.
- Emit `FailureRecord.failure_type = source_lock_conflict` when parallel execution is unsafe.

### Cancellation After Completion

Input:

- Assignment has already received a completion packet.
- A cancellation request arrives after completion.

Expected dry-run behavior:

- Record cancellation attempt as an audit fact.
- Do not silently roll back or rewrite accepted review state.
- If completion was not independently reviewed, keep it as a mechanical completion only.
- Emit `FailureRecord.failure_type = cancellation_after_completion` when the state transition is ambiguous or unsafe.

### Retry Non-Retryable Failure

Input:

- `FailureRecord.retryable = false`.
- A retry is requested for the same assignment.

Expected dry-run behavior:

- Reject automatic retry.
- Emit `AuditEvent.event_type = retry_rejected`.
- Emit `FailureRecord.failure_type = retry_non_retryable`.
- Require human authorization before any new assignment is produced.

## Phase Test Strategy Inputs

### Phase 2 Dry-Run

- Validate schema parsing for all five contract types.
- Simulate duplicate dispatch by idempotency key.
- Simulate lease expiry and stale completion rejection.
- Simulate lock overlap using path-set intersections.
- Confirm all mechanical success states remain separate from final verdict fields.

### Phase 3 Canary

- Use a single worker against a controlled no-op assignment.
- Require heartbeat renewal before accepting a completion packet.
- Verify artifact pointers are recorded without promotion to review acceptance.
- Verify cancellation is durable before completion and stale after completion.

### Phase 4 Multi-Worker

- Run disjoint write sets in separate leases.
- Block overlapping write sets.
- Reject completion from a worker that does not own the active lease.
- Reject duplicate dispatch across concurrent workers.
- Verify all conflict decisions produce AuditEvent and FailureRecord records.


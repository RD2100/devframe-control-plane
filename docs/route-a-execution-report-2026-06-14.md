# Route A Candidate Execution Report - 2026-06-14

## Result

Status: human_required.

Reason: Route A baseline candidate work is implemented and verified, but the
project's Phase 0-5 policy requires explicit human approval before git state
mutation. The candidate cannot become a clean frozen baseline until reviewed,
committed, and re-verified from a clean worktree.

## Scope

Goal: close the release-readiness gaps identified before Route A baseline
review.

In scope:

- Run `/rdinit` bootstrap for `D:\devframe-control-plane`.
- Register the project in `D:\agent-acceptance\.agent\PROJECT_REGISTRY.json`.
- Stop tests from polluting tracked or untracked repository artifacts.
- Remove stale paper validator xfail markers.
- Fix release packaging so templates, schemas, and pipelines are available from
  installed wheels.
- Record Route A baseline candidate evidence.

Out of scope:

- Commit, push, tag, reset, clean, or stash.
- Live CDP hardening.
- Historical mojibake cleanup.
- `CURRENT_STATE.yaml` mutation.
- CodeGraph initialization.

## Changes

Runtime and packaging:

- `.gitignore` ignores coverage, pytest cache, build output, dist output, and
  `artifacts/cli-test-*.json`.
- `control_plane/cli.py` supports source-checkout and installed-wheel doctor
  layouts.
- `scripts/run_history.py` supports `DEVFRAME_ARTIFACTS_DIR`.
- `scripts/workflow_artifacts.py` supports `DEVFRAME_ARTIFACTS_DIR` and avoids
  import-time artifact directory creation.
- `setup.py` packages `templates`, `schemas`, and `pipelines`.
- `pipelines/__init__.py`, `schemas/__init__.py`, and `templates/__init__.py`
  make those resource directories packageable.

Tests:

- `tests/test_generic_workflow.py` isolates workflow artifacts in `tmp_path`.
- `tests/test_generic_workflow.py` covers installed-resource doctor layout.
- `tests/test_paper_b2_synthetic_workflow.py` removes stale xfail markers.
- `tests/test_paper_validator_pipeline_integration.py` removes stale xfail and
  corrects the ZIP-only corruption expectation.

Governance and evidence:

- `/rdinit` generated `AGENTS.md`, `rules/`, `docs/agent-runtime/`,
  `templates/runtime-bootstrap/`, and governance schemas.
- `docs/route-a-baseline-candidate-2026-06-14.md` records the candidate
  baseline evidence and human gate.
- `RELEASE_CHECKLIST.md` now reports `73/73 tests PASS`, wheel install smoke,
  and remaining clean-baseline tasks.

## Verification

| Command | Output summary | Verdict |
|---|---|---|
| `python -m pytest tests -q` | `73 passed in 7.75s` | passed |
| `python -m control_plane.cli doctor` | `Doctor: 9/9 checks passed` | passed |
| `python setup.py sdist bdist_wheel` | wheel and sdist generated | passed |
| temp venv wheel smoke | installed wheel, `devframe doctor` 9/9, `devframe init paper_iteration` created template files | passed |
| `git diff --check` | exit 0, Windows line-ending warnings only | passed |
| JSON registry check | `pending_binding`, total projects 18 | passed |
| `git status --short --ignored .coverage artifacts` | `.coverage` and `artifacts/cli-test-*.json` are ignored | passed |
| `git diff -- artifacts/run_history.jsonl` | no output | passed |

## Reviewer Index

Changed files:

- `.gitignore`
- `RELEASE_CHECKLIST.md`
- `control_plane/cli.py`
- `scripts/run_history.py`
- `scripts/workflow_artifacts.py`
- `setup.py`
- `tests/test_generic_workflow.py`
- `tests/test_paper_b2_synthetic_workflow.py`
- `tests/test_paper_validator_pipeline_integration.py`

New artifacts and files:

- `AGENTS.md`
- `docs/agent-runtime/`
- `docs/route-a-baseline-candidate-2026-06-14.md`
- `docs/route-a-execution-report-2026-06-14.md`
- `rules/`
- `templates/runtime-bootstrap/`
- `pipelines/__init__.py`
- `schemas/__init__.py`
- `templates/__init__.py`
- governance schemas under `schemas/`
- `dist/devframe_control_plane-0.1.0-py3-none-any.whl`
- `dist/devframe_control_plane-0.1.0.tar.gz`

Critical code paths:

- `control_plane.cli.cmd_doctor`
- `control_plane.cli.cmd_init`
- `scripts.run_history.log`
- `scripts.run_history.tail`
- `scripts.workflow_artifacts.save`
- `scripts.workflow_artifacts.list_runs`
- package discovery and resource inclusion in `setup.py`
- paper pre-submission validator integration through existing stage executor
  tests

Suggested review focus:

- Verify installed-wheel behavior is acceptable with top-level resource packages.
- Confirm `.gitignore` ignores only generated artifacts, not release evidence
  that should be tracked.
- Confirm stale xfail removal is justified by the current validator-backed
  positive tests.
- Confirm `/rdinit` governance schemas belong under root `schemas/` for this
  repository.
- Confirm `CURRENT_STATE.yaml` should remain unchanged until separate state
  mutation authorization.

Known gaps:

- Worktree is still dirty by design.
- Commit/push/tag are blocked until explicit human approval.
- Live CDP remains experimental.
- Existing mojibake is not fixed.
- CodeGraph is not initialized; project instructions require asking before
  running `codegraph init -i`.

## Decision Gate

Verdict: human_required.

Next authorized step:

1. Human approves git state mutation for this Route A candidate.
2. Stage and commit the reviewed candidate changes.
3. Re-run tests, doctor, package build, and installed-wheel smoke.
4. Confirm clean worktree.
5. Promote from `candidate_not_frozen` to frozen baseline only if all evidence
   remains green.

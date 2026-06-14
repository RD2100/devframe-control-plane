# Route A Baseline Candidate Record - 2026-06-14

## Verdict

Status: candidate_not_frozen.

The control-plane core is ready for Route A baseline review, but it is not a
frozen clean baseline yet. The remaining gate is human approval for git state
mutation, followed by commit and a fresh clean-worktree verification pass.

## Scope

Included:

- `/rdinit` governance bootstrap for `D:\devframe-control-plane`.
- Project registry entry in `D:\agent-acceptance\.agent\PROJECT_REGISTRY.json`.
- Test artifact hygiene for run history and CLI artifacts.
- Paper validator positive path moved from xfail to normal passing tests.
- Wheel/sdist package resource completeness for templates, schemas, and pipelines.
- Installed-wheel smoke coverage for `devframe doctor` and `devframe init`.

Excluded:

- Live CDP stabilization.
- Mojibake cleanup in historical docs and source strings.
- Route A commit, tag, push, or release publication.
- `CURRENT_STATE.yaml` mutation.

## Evidence

| Gate | Command | Result |
|---|---|---|
| Unit and integration tests | `python -m pytest tests -q` | `73 passed` |
| Source checkout doctor | `python -m control_plane.cli doctor` | `Doctor: 9/9 checks passed` |
| Package build | `python setup.py sdist bdist_wheel` | wheel and sdist generated |
| Installed wheel smoke | temp venv, install wheel, run `devframe doctor` and `devframe init paper_iteration` | doctor 9/9, template files created |
| Diff hygiene | `git diff --check` | exit 0, line-ending warnings only |
| Registry consistency | JSON check against `PROJECT_REGISTRY.json` | `pending_binding`, total projects 18 |

Latest post-record verification:

- `python -m pytest tests -q` -> `73 passed in 7.75s`.
- `python -m control_plane.cli doctor` -> `Doctor: 9/9 checks passed`.
- `git diff --check` -> exit 0, line-ending warnings only.
- `git status --short --branch` -> dirty candidate changes remain, no
  tracked `artifacts/run_history.jsonl` drift.

Generated package artifacts:

- `D:\devframe-control-plane\dist\devframe_control_plane-0.1.0-py3-none-any.whl`
- `D:\devframe-control-plane\dist\devframe_control_plane-0.1.0.tar.gz`

## Current Git State

Branch: `main`.

Dirty by design:

- Release and runtime fixes in code, tests, setup metadata, and `.gitignore`.
- `/rdinit` assets: `AGENTS.md`, `docs/agent-runtime/`, `rules/`,
  `templates/runtime-bootstrap/`, and governance schemas under `schemas/`.
- New package marker files: `pipelines/__init__.py`, `schemas/__init__.py`,
  `templates/__init__.py`.

No tracked test-output drift remains in `artifacts/run_history.jsonl`.

## Human Gate

Project `AGENTS.md` declares Phase 0-5 git mutations forbidden:

- no commit
- no push
- no reset
- no clean
- no stash

Therefore the next transition to a frozen Route A baseline requires explicit
human approval for at least:

1. Commit the reviewed candidate changes.
2. Re-run `python -m pytest tests -q`.
3. Re-run `python -m control_plane.cli doctor`.
4. Re-run installed-wheel smoke.
5. Confirm `git status --short --branch` is clean after commit.

## Residual Risks

- Top-level resource packages `schemas`, `templates`, and `pipelines` preserve
  the current `ROOT / ...` lookup contract. This is intentionally minimal, but
  package-local resource loading would be cleaner for a later release.
- Live CDP depends on browser state and ChatGPT UI behavior. It remains a
  candidate capability, not a stable runtime guarantee.
- Historical docs and some source strings still show mojibake under the current
  Windows terminal/code-page view.

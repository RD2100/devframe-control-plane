# Route A Baseline Candidate Record - 2026-06-14

## Verdict

Status: local_clean_baseline_candidate.

The control-plane core is now implemented, locally committed, and verified as a
clean Route A baseline candidate. It is not a remote release yet because push,
tag, and release publication remain out of scope for this record.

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
- Route A tag, push, or release publication.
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

- `python -m pytest tests -q` -> `73 passed in 8.83s`.
- `python -m control_plane.cli doctor` -> `Doctor: 9/9 checks passed`.
- `git diff --check` -> exit 0, line-ending warnings only.
- `python setup.py sdist bdist_wheel` -> wheel and sdist generated.
- Installed wheel smoke from a temp directory -> `devframe doctor` 9/9 and
  `devframe init paper_iteration` created template files.
- `git status --short --branch` -> local branch ahead of `origin/main`, no
  dirty tracked or untracked baseline entries.

Generated package artifacts:

- `D:\devframe-control-plane\dist\devframe_control_plane-0.1.0-py3-none-any.whl`
- `D:\devframe-control-plane\dist\devframe_control_plane-0.1.0.tar.gz`

## Current Git State

Branch: `main`.

Local commits contain:

- Release and runtime fixes in code, tests, setup metadata, and `.gitignore`.
- `/rdinit` assets: `AGENTS.md`, `docs/agent-runtime/`, `rules/`,
  `templates/runtime-bootstrap/`, and governance schemas under `schemas/`.
- Package marker files: `pipelines/__init__.py`, `schemas/__init__.py`,
  `templates/__init__.py`.
- Baseline evidence records.

No tracked test-output drift remains in `artifacts/run_history.jsonl`; coverage,
build, dist, pytest cache, and CLI test artifacts are ignored.

## Release Gate

Not completed in this record:

1. Push local commits to remote.
2. Tag `v0.1.0`.
3. Publish release notes.
4. Decide whether to commit the external project registry update in
   `D:\agent-acceptance`.
5. Decide whether to initialize CodeGraph after explicit approval.

## Residual Risks

- Top-level resource packages `schemas`, `templates`, and `pipelines` preserve
  the current `ROOT / ...` lookup contract. This is intentionally minimal, but
  package-local resource loading would be cleaner for a later release.
- Live CDP depends on browser state and ChatGPT UI behavior. It remains a
  candidate capability, not a stable runtime guarantee.
- Historical docs and some source strings still show mojibake under the current
  Windows terminal/code-page view.

# Release v0.1.0 Checklist

- [x] G0-G8 all accepted
- [x] G8A Context Handoff Protocol accepted
- [x] H1-H6 all accepted
- [x] T1 dry-run context sync accepted
- [x] T2 live new conversation bootstrap accepted_with_evidence_limitation
- [x] T3 handoff file-attachment protocol accepted
- [x] 73/73 tests PASS
- [x] 9/9 doctor PASS
- [x] devframe init/doctor/run functional
- [x] wheel install smoke PASS
- [x] paper validator xfail debt removed
- [x] Live CDP pipeline verified (G8)
- [x] Context Handoff Protocol (G8A)
- [x] CI pipeline (.github/workflows/ci.yml)
- [x] INSTALL.md + QUICKSTART.md
- [x] Feature-complete declaration
- [x] Commit Route A baseline candidate changes
- [x] Clean worktree baseline record
- [ ] Tag v0.1.0
- [ ] Release notes

## Route A Baseline Candidate - 2026-06-14

Status: local_clean_baseline_candidate.

Current evidence:

- `python -m pytest tests -q` -> 73 passed.
- `python -m control_plane.cli doctor` -> Doctor: 9/9 checks passed.
- `python setup.py sdist bdist_wheel` -> wheel and sdist generated.
- Installed wheel smoke from a temp directory -> `devframe doctor` 9/9 and `devframe init paper_iteration` created template files.
- `git diff --check` -> exit 0, with Windows line-ending warnings only.
- `git status --short --branch` -> local branch ahead of `origin/main`, no dirty tracked or untracked baseline entries.

Remaining release blockers:

- Tag and release notes are not created yet.
- Changes have not been pushed to remote.
- Live CDP remains experimental and is not part of the stable v0.1 core freeze claim.
- Existing mojibake in historical docs/source strings remains a documentation-quality follow-up.

## Remaining Blocked Items

以下为安全门，不是未完成工作：

| 项目 | 值 | 说明 |
|------|-----|------|
| guard_removal_approved | false | permanently_blocked |
| evidence_cleanup_approved | false | permanently_blocked |

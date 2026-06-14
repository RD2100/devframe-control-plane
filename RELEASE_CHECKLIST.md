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
- [ ] Tag v0.1.0
- [ ] Release notes
- [ ] Commit Route A baseline candidate changes
- [ ] Clean worktree baseline record

## Route A Baseline Candidate - 2026-06-14

Status: candidate_not_frozen.

Current evidence:

- `python -m pytest tests -q` -> 73 passed.
- `python -m control_plane.cli doctor` -> Doctor: 9/9 checks passed.
- `python setup.py sdist bdist_wheel` -> wheel and sdist generated.
- Installed wheel smoke from a temp directory -> `devframe doctor` 9/9 and `devframe init paper_iteration` created template files.
- `git diff --check` -> exit 0, with Windows line-ending warnings only.

Freeze blockers:

- Worktree is intentionally dirty until reviewed and committed.
- Project `AGENTS.md` Phase 0-5 policy forbids commit/push/reset/clean/stash without human approval.
- Live CDP remains experimental and is not part of the stable v0.1 core freeze claim.
- Existing mojibake in historical docs/source strings remains a documentation-quality follow-up.

## Remaining Blocked Items

以下为安全门，不是未完成工作：

| 项目 | 值 | 说明 |
|------|-----|------|
| guard_removal_approved | false | permanently_blocked |
| evidence_cleanup_approved | false | permanently_blocked |

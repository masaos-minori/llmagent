## Goal
- `skills/git-commit-and-sync/workflow-edge.md` holds a parallel session section: when a session uses its own worktree and how it syncs back without destructive commands (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one new `###` section appended to `workflow-edge.md`.
- Out of scope: `workflow.md` (0 B of headroom), automatic session coordination, destructive worktree cleanup, the pointer in `SKILL.md` (row 3).

## Assumptions
- `workflow-edge.md` is 1056 B of a 20480 B ceiling (Plan Step 3 check); the section of about 1.5 KB fits.
- A new worktree's `.venv` builds in about 4.5 s with a warm `uv` cache (measured 2026-12-22).
- `.testmondata` is absent in a new worktree, so targeted test selection is wider (Plan Design).
- Section heading is the exact string the `SKILL.md` pointer cites: `### Parallel session worktree`.

## Design decisions
- Entry condition: another session has uncommitted changes in the main tree (seen in Phase 1 `git status --short` for files this session did not touch).
- No new forbidden command: the route uses only `worktree add`, `worktree remove` without `--force`, `pull --rebase`-equivalent sync that the skill allows. The skill forbids `pull` (Core rules), so the sync is `git fetch` then `git rebase @{u}`-style per Phase 7; the worktree branch tracks `origin/master`, so `git rebase origin/master` is the same operation as Phase 7's upstream rebase.

## Alternatives considered
N/A: a shared-tree lock was rejected (automatic coordination is out of scope).

## Implementation
### Target file
`skills/git-commit-and-sync/workflow-edge.md`

### Procedure
Append the section below at the end of the file (after the Phase 9 list).

### Method
`Edit` anchored on the last line of the file, `- stop conditions triggered, with explanation; warnings`, appending a blank line and the section.

### Details
Section text (English):

```text
### Parallel session worktree

Use when Phase 1 shows uncommitted changes in the main tree that this session did not make.

1. `git fetch`; `git worktree add -b <branch> <dir> origin/master` with `<dir>` outside the repository.
2. In `<dir>`: `uv sync --dev --system-certs` (a few seconds with a warm `uv` cache). `.testmondata` is absent there, so targeted test selection is wider.
3. Read `memo*.md` by its absolute path in the main tree; do not copy it.
4. Run Phases 1-6 in `<dir>`. Sync with `git fetch` and `git rebase origin/master` (Phase 7 rules, abort on conflict); push with `git push origin HEAD:master`.
5. `git worktree remove <dir>` without `--force`, then `git worktree list` to confirm none is left behind. If removal refuses, report it; do not force.
```

Check the wording against `SKILL.md` Core rules: no `pull`, no `--force`, no `reset`.

## Compatibility considerations
N/A: additive instruction text in a file loaded on demand.

## Security considerations
N/A: instruction text, no secrets, no runtime behavior.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "^### Parallel session worktree" skills/git-commit-and-sync/workflow-edge.md`: one hit.
- `uv run python tools/check_skill_size.py`: no Fail.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3` (`REQ-003`): the section names the entry condition, the sync commands, the memo file access, and the non-forced removal.
- Gates pass.

## Out of Scope
- `workflow.md` and the `SKILL.md` pointer.
## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | — | — | Docs-only row: no test step |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261222-225614_wfflow004_isolate-parallel-sessions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231237_wfflow004_isolate-parallel-sessions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093004
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`

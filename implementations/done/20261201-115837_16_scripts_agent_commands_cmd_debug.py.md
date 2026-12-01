## Goal
Add the Repository Context verbose counters to `/debug verbose`: candidate count, selected count, and
exclusion reasons (REQ-004).

## Scope
- Extend the verbose branch of `_cmd_debug` (`scripts/agent/commands/cmd_debug.py:35`).
- No change to the normal (non-verbose) output, which stays as the existing level-setting behavior.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The counters are read through row 10's read-only accessor; the command does not rebuild or inspect the
  snapshot itself.
- There is no Repository Context reference in this file today (plan row 16 evidence), so the output block is
  new rather than extended.

## Design decisions
- Exclusion reasons are reported as stage names and counts, never as content excerpts, so the verbose
  output keeps the `skills/DESIGN.md` No secrets in output rule.
- The verbose block is emitted only in verbose mode, keeping the existing argument handling
  (`tests/agent/commands/test_cmd_debug.py:76` pins the accepted argument wording) unchanged.

## Alternatives considered
- Reporting the counters in the normal level output. Rejected: REQ-004 names the verbose output as the
  owner, and the normal output has no aggregate-state contract.

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`

### Procedure
1. In the verbose branch after the level is set (`scripts/agent/commands/cmd_debug.py:35`), read the
   candidate count, selected count, and exclusion reasons through the row 10 accessor.
   - Correction (Step 3a, 2026-12-01): the block reads `ctx.repository_context` once after `_set_log_level`
     and lives at `scripts/agent/commands/cmd_debug.py:44-55`; the accessor is the guarded read, so no local
     try/except is added.
2. Print one block per counter group; skip the block when the snapshot reference is `None`.
   - Correction (Step 3a, 2026-12-01): the block is three lines, one per counter, using the labels
     `Repo context candidates`, `Repo context selected`, `Repo context exclusions` padded to the width the
     `/debug` output already uses. Exclusion reasons are joined with `, ` and render `none` when the tuple is
     empty, and each entry is the `stage:count` string row 11 records, so no content appears. The block is
     skipped when the accessor returns `None`, which is the state before the first turn.

### Method
- Keep the module's existing one-print-per-block shape so the diff stays inside the verbose branch.

### Details
- Module size stays under the 24576 B gate (2071 B now).

## Compatibility considerations
- Additive; existing verbose assertions (`tests/agent/commands/test_cmd_debug.py:97`, 93 before this cycle
  added cases above the file's helper comment) keep passing. The shared fixture `_make_mixin`
  (`tests/agent/commands/test_cmd_debug.py:16`) now carries `repository_context=None`, which keeps the existing
  cases asserting no Repository Context output.

## Security considerations
- Counts, stage names, and reasons only; no content, no secret, no path (REQ-004, Acceptance Criteria).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_debug.py -v` (Validation plan row 7 full suite; the
  companion row 24 adds the verbose Repository Context counters).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Verbose output reports candidate count, selected count, and exclusion reasons, and the existing verbose
  level behavior is unchanged.

## Out of Scope
- The `/stats` line (row 15), the `/context` line (row 14), selection internals (row 11).
- Any `docs/*.md` change (amem009).

### Companion test files
- `tests/agent/commands/test_cmd_debug.py`
  - Procedure: add the verbose Repository Context counter assertions beside the existing verbose cases at
    `tests/agent/commands/test_cmd_debug.py:93`.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_debug.py -v` (Validation plan row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the verbose counter block | Completed | 20261201-161533 | 20261201-161533 | three-line verbose block reads the accessor; skipped when the snapshot is None |
| 2 | Add or update tests per Validation plan (companion row 24) | Completed | 20261201-161533 | 20261201-161533 | row 24 has no generated procedure document, so the assertions were added here per this row's Companion test files section; run 11 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_cmd_debug.py`

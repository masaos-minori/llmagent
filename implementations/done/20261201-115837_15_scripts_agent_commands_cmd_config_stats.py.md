## Goal
Report the Repository Context aggregate state on `/stats`: source count and aggregate size (REQ-004).

## Scope
- Add one diagnostics line to `_cmd_stats` (`scripts/agent/commands/cmd_config_stats.py:106`).
- Counts and sizes only; no content, no path, no secret value.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The counters come from the aggregate surface exposed by row 10's read-only accessor, so this module does
  not read snapshot content or rebuild the snapshot.
- The section is inert (zero sources) before row 26's first turn, so the line must render a disabled or
  empty state without raising.

## Design decisions
- The line is added beside the existing memory counters (`scripts/agent/commands/cmd_config_stats.py:130-136`),
  following the same shape as `scripts/agent/commands/cmd_config_stats.py:92`'s guarded read, so a missing
  service does not break the report.
- No new field is added to the stats model: the value is computed in the command from the accessor, which
  keeps `scripts/agent/services/models.py` unmodified.

## Alternatives considered
- Printing the line from the loader directly. Rejected: `/stats` reads aggregate counters through the
  accessor only (Decision D1), and command handlers must not reach package internals.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_stats.py`

### Procedure
1. Read the aggregate counters through the row 10 accessor.
   - Correction (Step 3a, 2026-12-01, owner decision): the string is built by row 14's
     `format_repository_context_status`, not recomputed here, so `/stats` and `/context` report the same
     three forms and the handler interprets only a string, which is what Decision D1 requires. The accessor
     itself is the guarded read (it returns `None` when services is not initialized), so no local `_safe`
     wrapper is added; the design decision that the value is computed in the command is replaced by this.
2. Print one line with source count and aggregate size beside the existing memory counter lines at
   `scripts/agent/commands/cmd_config_stats.py:130-136`.
   - Correction (Step 3a, 2026-12-01): the line is `  Repo context  : <formatter value>`, placed after the
     memory counter block and before `Input tokens`, with the label padded to the width the block already
     uses; the line now sits at `scripts/agent/commands/cmd_config_stats.py:142`, immediately after that block.
3. Render a disabled or empty state when the snapshot reference is `None`.
   - Correction (Step 3a, 2026-12-01, owner decision): the three forms are `disabled` when the section is
     disabled, `enabled (not loaded)` when it is enabled but no turn has run, and
     `enabled (sources=N, chars=M)` once a snapshot is held. A disabled section reports `disabled` even when
     an earlier snapshot is still held, matching row 14.

### Method
- Follow the module's existing guarded-read shape so the new line cannot raise when services are not
  initialized.

### Details
- Module size stays under the 24576 B gate (6484 B now).
- The line names counts only; no source path is printed.

## Compatibility considerations
- Additive; `tests/agent/commands/test_cmd_config_char.py` is this row's Related Tests file and is not a
  target row, so the case is added by this document's own test step rather than by a companion document.

## Security considerations
- Counts and sizes only (REQ-004, Acceptance Criteria); no unsafe path is exposed.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_config_char.py -v` (row 15's Related Tests).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- `/stats` prints the source count and aggregate size, prints a safe empty state when disabled, and prints
  no content, secret, or path.

## Out of Scope
- The `/context` line (row 14), the `/debug verbose` counters (row 16), snapshot ownership (rows 9 and 10).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the aggregate line to `_cmd_stats` | Completed | 20261201-161224 | 20261201-161224 | prints the string built by row 14's formatter; accessor is the guarded read |
| 2 | Tests: `tests/agent/commands/test_cmd_config_char.py` (named by this row only) | Completed | 20261201-161224 | 20261201-161224 | three cases added in the Related Tests file (this row's own test step); run 13 passed |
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
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`

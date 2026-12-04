## Goal
- Add the aggregate Memory rows the requirement names (extraction, prune, search mode, retention, consistency) to the existing display model and its table (`REQ-009` aggregate Memory rows / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/commands/memory_status.py` only.

## Assumptions
- Search mode is already covered by `last_retrieval_mode` (`scripts/agent/commands/memory_status.py:27`) and by the degraded label in `build_status_table()` (`scripts/agent/commands/memory_status.py:42`); the row adds retention and consistency, which are absent (plan Evidence).
- Retention reads `MemoryConfig.memory_retention_days` (`scripts/agent/config_dataclasses.py:232`); consistency reads `MemoryStore.check_consistency()` (`scripts/agent/memory/store.py:195`) through the store accessor, so no direct DB query is added.
- Prune reads the maintenance outcome shape `MemoryMaintenanceResult` (`scripts/agent/memory/models.py:131`).
- Extraction has no session counter at HEAD: `MemoryInjectionService` tracks `stat_embed_skip` only (`scripts/agent/memory/ingestion.py:99`), and `store.prune()` returns `MemoryMaintenanceResult` without keeping it. Confirmed (20261204): no counter is added in `ingestion.py` (additional target file), and the rows for those two counters render "not tracked" rather than a fabricated zero. Until a counter exists the field stays `None`.

## Design decisions
- Add defaulted fields to `MemoryStatus` (`scripts/agent/commands/memory_status.py:14`) so the existing `build_memory_status()` construction sites are unchanged: `retention_days` (new), `consistency_mismatches` (new), `extraction_count` (new), `prune_count` (new).
- Every new field is a count or a configured number; no field may hold entry content, an entry ID, or a path (REQ-010).

## Alternatives considered
- Rendering the rows by querying the database from the command module: rejected, the display model reads through the store accessor, and `scripts/agent/memory/count_ops.py` is the existing aggregate path.

## Implementation
### Target file
`scripts/agent/commands/memory_status.py`

### Procedure
1. Add the four fields to `MemoryStatus` with defaults.
2. Populate them in `build_memory_status()` (`scripts/agent/commands/memory_status.py:77`) from the store accessor and the configuration, for both the embedding-disabled and embedding-enabled branches.
3. Add the rows to `build_status_table()` (`scripts/agent/commands/memory_status.py:35`), keeping one row per label and the existing indentation style for sub-rows.

### Method
- Add fields, reads and table rows; do not change the mode or circuit logic.

### Details
- FTS-only degraded mode must stay visible, since `REQ-009` names it and `/memory` no longer provides the operator view.

## Compatibility considerations
- `tests/agent/commands/test_memory_status.py` is this row's validation file per the plan row; `scripts/agent/services/context_view.py` (row 17) renders the aggregate string from this model, so field names must match what that row reads.

## Security considerations
- Counts and configured numbers only (REQ-010); no Episodic content, ID, secret or path reaches the table.

## Rollback considerations
- N/A: revert the commit; the row is four fields, two reads and four table rows.

## Validation plan
- `uv run pytest tests/agent/commands/test_memory_status.py` — the new rows render and no content or ID appears in the output (plan Tests, `REQ-009`, `REQ-010` / `AC-3`, `AC-4`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The display model and the table carry the extraction, prune, search mode, retention and consistency rows as aggregate values.
- No content, ID, path or secret appears in the rendered rows.

## Out of Scope
- Any counter added in `scripts/agent/memory/ingestion.py` (additional target file, must be reported first), the display in `/stats` (row 20), the view that renders the aggregate string (row 17), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four defaulted fields to `MemoryStatus` | Completed | — | 20261204-165000 | `retention_days` and `consistency_mismatches` are `int` with default 0; `extraction_count` and `prune_count` are `int | None = None`, because `None` is the "no counter to read" marker and a default 0 would present an unmeasured value as a measurement. Every existing construction site is unchanged. |
| 2 | Populate them in `build_memory_status()` for both branches | Completed | — | 20261204-165200 | Retention reads `cfg.memory.memory_retention_days` (at `config_dataclasses.py:250`, not `:232` as the procedure stated); consistency reads `mem.store.check_consistency()` through the store accessor and reports the counts that disagree with the `memories` row count. Confirmed by the user before implementing: no extraction or prune counter exists at HEAD (`ingestion.py` has `stat_embed_skip` only, `store.prune()` returns `MemoryMaintenanceResult` without keeping it), so those two fields stay `None` and `ingestion.py` is not touched — the row renders "not tracked". Both values are read once before the branch, so both branches carry them. |
| 3 | Add the table rows in `build_status_table()` | Completed | — | 20261204-165400 | Four rows appended after the `by_source` sub-rows, one row per label, so the Entries group keeps its sub-rows together: Extraction count, Prune count, Retention (days), Consistency mismatches. The existing Last retrieval mode row and its degraded label are unchanged, which is the search mode row REQ-009 names. |
| 4 | Extend `tests/agent/commands/test_memory_status.py` with the new rows and the no-content assertion | Completed | — | 20261204-165600 | Six cases in `TestAggregateMemoryRows`: the read values render, agreement renders 0, the degraded search-mode label still renders, counters with no source render "not tracked" instead of a fabricated zero, populated counters render the number, and the new field types hold ints only. `tests/agent/commands/test_cmd_memory.py` is caller fallout, not this row's validation file: the shared fixture supplies `memory_retention_days`, and the status stand-in supplies `check_consistency` through the store accessor, so the display path still opens no connection. |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-165800 | Targeted run: tests/agent/commands/test_memory_status.py 26 passed (20 existing + 6 new), tests/agent/commands 612 passed. Fast gates pass on the changed files: format, ruff, mypy, bandit, test taxonomy, docstring and frontmatter checks, reference table --check (no drift: the generated description reads the first docstring line). Prose documentation is amem009 and is out of this row's scope. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-009` (aggregate Memory rows), `REQ-010` (aggregate-only display) / `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/commands/memory_status.py`

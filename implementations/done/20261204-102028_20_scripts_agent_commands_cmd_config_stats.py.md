## Goal
- Render the aggregate Memory rows named by the requirement in `/stats` through the existing display model, so the operator view replaces what `/memory` no longer provides (`REQ-009` Memory aggregate rows / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/commands/cmd_config_stats.py` only.

## Assumptions
- The print block already reads through `StatsViewModel` (`scripts/agent/commands/models.py:27`) and `format_repository_context_status()` (`scripts/agent/services/context_view.py:146`), so the rows added here are new labels over fields supplied by rows 16 and 18.
- The plan's pinned-count record states that `tests/agent/commands/test_command_registry_consistency.py` pins mixin-class counts, not command counts, and no command is added here, so that test is `not affected`; no new helper module may be introduced either.
- `tests/agent/commands/test_command_modules_import.py` is the import guard for every module under `scripts/agent/commands/`, so the import block must stay import-time safe.
- The plan's Test Mapping names this row's coverage as `tests/agent/commands/test_agent_cmd_config.py`, which exercises `_cmd_stats()` through `_ConfigMixin` at HEAD.

## Design decisions
- Add the rows by printing the fields that row 18 populates; do not read `MemoryConfig` or the store from this file, since the display model is the only source the command reads.
- Keep the display behavior for a section that has not run yet: the existing block prints the disabled or empty form before the first turn, so no new raise path is introduced. Confirmed (20261204): the guard is the `None` the display model returns for a disabled layer. Reading the aggregate values through that model means `/stats` now reaches `check_consistency()`, which can raise `MemoryConsistencyError` when the FTS count cannot be determined; that surfaces as the command-boundary error in `scripts/agent/commands/registry.py`, which is the same surface `/memory status` already has.

## Alternatives considered
- Computing retention or consistency values inside the command: rejected, the display model and the store accessor already own those values, and computing here would duplicate the source.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_stats.py`

### Procedure
1. Print the Memory aggregate rows in `_collect_stats()`'s output block (`scripts/agent/commands/cmd_config_stats.py:71`), one label per value, using the fields added by row 18.
2. Keep the token lines reading `StatsViewModel.input_tokens` and `output_tokens`; the budget lines come from the view (row 17), not from a recomputation here.
3. Do not change the existing label alignment or the latency block.

### Method
- Add print statements over new model fields; no new function, no new import.

### Details
- `_collect_stats()` is radon A (6.0) at HEAD (`scripts/agent/commands/cmd_config_stats.py:71`); keep it inside the A/B/C gate (`rules/toolchain.md`) by reading fields rather than branching.

## Compatibility considerations
- `tests/agent/commands/test_command_registry_consistency.py` asserts handler shape and the mixin-class counts (`TestCommandRegistryMixinCount`); this row adds no new mixin and no command, so the counts are unchanged.
- Existing `/stats` tests that assert the current lines continue to pass because the new lines are additions.

## Security considerations
- Aggregate values only (REQ-010); the printed rows are counts and configured numbers, no content, ID, path or secret.

## Rollback considerations
- N/A: revert the commit; the row is the print block additions.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_config.py` — the new aggregate rows appear and no prohibited content appears (plan Tests, `REQ-009`, `REQ-010` / `AC-3`, `AC-4`).
- `uv run pytest tests/agent/commands/test_command_modules_import.py` — the module stays import-time safe with no new import.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- `/stats` shows the Memory aggregate rows from the display model fields, and the command contains no direct configuration or database read.

## Out of Scope
- The display model fields (row 18), the view that formats the aggregate string (row 17), the context command rows (row 21), the governance documentation (row 23), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Print the Memory aggregate rows from the row 18 fields | Completed | — | 20261204-171000 | Four rows, one label per value, printed after the existing Memory degraded lines. Confirmed with the user before implementing: `StatsViewModel` (`scripts/agent/commands/models.py`) has no aggregate fields and is not one of the plan's 23 target rows, so the command reads the values through row 18's display model, `build_memory_status()`, which owns the configuration read and the store access; the command itself reads no configuration and opens no connection, so the completion criterion holds. The "no new import" clause is relaxed by that one import, which follows the file's existing pattern of importing a helper from another module (`_int_safe`). `_cmd_stats()` moved from B (10) to C (11): the disabled form needs one guard for the `None` the model returns. |
| 2 | Extend `tests/agent/commands/test_agent_cmd_config.py` with the new rows and the no-content assertion | Completed | — | 20261204-171200 | Four cases in `TestStatsAggregateMemoryRows`: the values the model reads render, a populated counter renders the number, a disabled layer prints no aggregate rows (the empty form is unchanged, because the model returns `None`), and every row is a label plus a count or `not tracked` with no source name, path or content in the output. Caller fallout in the shared fixture, not this row's validation target: `_make_ctx()` now sets `services_required.memory` to `None` explicitly, so the aggregate rows take the disabled form; with the MagicMock service the model reached its embedding branch and formatted mock status values. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-171400 | Targeted run: tests/agent/commands/test_agent_cmd_config.py 55 passed (51 existing unchanged + 4 new), tests/agent/commands 616 passed. Fast gates pass on the changed files: format, ruff, test taxonomy (the module stays characterization, so no citation is added to it), docstring and frontmatter checks, mock patch targets, module size, reference table --check (no drift). `check_docs_consistency --domain agent` reports one pre-existing warning about `/db`, unrelated to this row. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-009` (Memory aggregate rows in `/stats`), `REQ-010` (aggregate-only display) / `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`

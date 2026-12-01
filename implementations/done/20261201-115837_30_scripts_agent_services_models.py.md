## Goal
Give the `/context` aggregate state a field to carry it, so row 14's formatter result reaches the command
handler (REQ-004; amendment row, 2026-12-01, owner decision).

## Scope
- Add one defaulted field to `ContextStateView` (`scripts/agent/services/models.py:180`).
- No logic, no formatting, and no printing in this module.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The field is `repo_status` (new), typed `str` with default `""`, matching the `mem_status` shape that
  `scripts/agent/services/context_view.py:130` already produces; it is placed after the existing defaulted
  fields so the frozen dataclass keeps its positional order for existing constructors
  (`scripts/agent/services/models.py:180`, built at `scripts/agent/services/context_view.py:155`).
  - Verified (Step 3a, 2026-12-01): the existing defaulted fields are `fallback_truncate_count` (`:196`) and
    `partial_completions` (`:197`), so the new field lands at `:198`. Both constructors pass keyword arguments
    (`scripts/agent/services/context_view.py:191`, `tests/agent/commands/test_cmd_context_refactor.py:27`), so
    neither exercises positional order; the placement rule still protects any positional caller.
    The `mem_status` producer is `_format_memory_status` at `scripts/agent/services/context_view.py:130`, the
    `repo_status` producer is `format_repository_context_status` at `:146`, both defined before
    `collect_context_state`.
    - Correction (batch end, 2026-12-01): the memory formatter is private, so the citation reads
      `_format_memory_status`; `tools/detect_stale_references.py` reported `symbol_missing` for the
      underscore-less name and for the `:131` line number, which is one past the definition.
- The value is an aggregate string, never content, so the module keeps its read-only view role.

## Design decisions
- A defaulted field rather than a required one: `ContextStateView` is constructed by `collect_context_state`
  and by test fixtures (`tests/agent/commands/test_cmd_context_refactor.py:27`), so a default keeps every
  existing construction passing without touching those files.
- The module stays a data holder; the formatting decision belongs to row 14 and the printing decision to
  row 31.

## Alternatives considered
- Returning the aggregate as a separate value from `collect_context_state`. Rejected: the command handler's
  output contract reads only `ContextStateView` fields (`scripts/agent/commands/cmd_context.py:93`), so a
  second return value would split the state contract.

## Implementation
### Target file
`scripts/agent/services/models.py`

### Procedure
1. Add `repo_status` (new) to `ContextStateView` (`scripts/agent/services/models.py:180`) as `str` with
   default `""`, after the existing defaulted fields.
   - Note (2026-12-01, owner decision): this cycle also executes row 14's deferred pass-through, since the
     field it writes into exists only from here — `collect_context_state` passes
     `format_repository_context_status(ctx)` into `repo_status`. Row 14's procedure records the deferral.
2. Leave every other dataclass in the module unchanged.

### Method
- One field and its default; no import or helper changes.

### Details
- Module size stays under the 24576 B gate (13414 B now).
- The dataclass stays frozen, so the field is read-only after construction.

## Compatibility considerations
- `ContextStateView` is read by 43 `scripts/` and 28 `tests/` files per the plan's Change-impact row; the
  change is additive with a default, so no consumer changes.
  - Correction (Step 3a, 2026-12-01): the counts in the plan's Change-impact row are stale against the current
    source. The readers are three `scripts/` modules (`services/models.py` the definition,
    `services/context_view.py`, `commands/token_display.py`) and two test modules
    (`tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py`). The
    conclusion is unchanged on the smaller actual set: the change is additive with a default and no consumer
    needed a change.
  - Note (2026-12-01): the pass-through line is written in `scripts/agent/services/context_view.py`, which is
    row 14's target file rather than this row's. It is recorded as a split landing: the field is defined here
    and written there, and both files are covered by this cycle's targeted run (77 passed).
- The assertion is added in `tests/agent/commands/test_agent_cmd_context.py` (row 25), which is this row's
  Related Tests file and a target row itself.

## Security considerations
- The field carries aggregate counts only; no content, path, or secret value
  (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -v`
  (Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- `collect_context_state` can set the field, existing constructions still pass with the default, and the
  printed line shows the aggregate state.

## Out of Scope
- The formatter (row 14), the printed line (row 31), the diagnostics rows (15 and 16).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `repo_status` (new) to `ContextStateView` | Completed | 2026-12-01T16:57:52+09:00 | 2026-12-01T16:57:52+09:00 | repo_status: str = "" added at scripts/agent/services/models.py:198 after the existing defaulted fields, and the deferred row 14 pass-through executed in scripts/agent/services/context_view.py next to mem_status. |
| 2 | Tests: asserted through row 25 (`tests/agent/commands/test_agent_cmd_context.py`) | Completed | 2026-12-01T16:57:52+09:00 | 2026-12-01T17:19:48+09:00 | closed by row 25's cycle, which ran after this row per the reordered batch. The case asserts collect_context_state carries the formatter result into repo_status; targeted run 79 passed, 0 failed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass on both files (ruff check/format, mypy, module size 13440 B, docstrings, test taxonomy, mock patch targets, comment length, workitem structure). The full sequence stays open until the batch-end run; the stale-manifest gate still needs the one regeneration for resolve_repo_root. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 2026-12-01T16:57:52+09:00 | — | N/A: no docs/ row in this Plan (amem009 owns it). The gate results are recorded under step 3. |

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
- **Related target files**: `scripts/agent/services/models.py`

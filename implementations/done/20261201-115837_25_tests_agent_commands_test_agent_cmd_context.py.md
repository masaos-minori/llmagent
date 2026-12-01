## Goal
Assert the `/context` Repository Context state line: the formatter output and the printed line (REQ-004,
REQ-005).

## Scope
- Add one formatter test class and one printed-line case to `tests/agent/commands/test_agent_cmd_context.py`.
- No production code change in this row.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The formatter cases follow the per-function pattern of `TestFormatMemoryStatus` at
  `tests/agent/commands/test_agent_cmd_context.py:558`; the new class is `TestFormatRepositoryContextStatus` (new)
  (new).
  - Correction (Step 3a, 2026-12-01, owner decision): this step is superseded. The formatter class already
    landed in row 14's cycle as `TestFormatRepositoryContextStatus` with three cases at
    `tests/agent/commands/test_cmd_context_refactor.py:107-142` (disabled, enabled before the first turn, and
    counts-and-sizes only with a path and content that must not appear in the output). Adding the same class here
    would duplicate those cases, so this row keeps steps 2 and 3.
- The printed-line case follows `TestCmdContext` at `tests/agent/commands/test_agent_cmd_context.py:734`,
  which captures stdout, and the state-view construction pattern at
  `tests/agent/commands/test_agent_cmd_context.py:672` (`TestCollectContextState`).
  - Verified (Step 3a, 2026-12-01): the captured line is `CliOutputPort.write_kv`'s
    `print(f"  {k:<{key_width}}: {v}")` (`scripts/agent/commands/output_port.py:163`), so the case selects the
    line by label and asserts the formatter value on it rather than matching the whole padded string, which
    depends on `key_width`.
- The fixture context (`_make_ctx`) has no repository-context service, so the disabled case is asserted
  through the fixture and the enabled case through a stub snapshot holding counters only.
  - Correction (Step 3a, 2026-12-01): `_make_ctx` is a `MagicMock`, so every read path is truthy unless it is set
    explicitly. The disabled cases set `ctx.cfg.repository_context.repository_context_enabled = False` in the
    fixture before calling the formatter or `collect_context_state`; without the explicit flag the mock returns a
    truthy object and the formatter reports the enabled form instead of the disabled one.
- Correction (Step 3a, 2026-12-01, owner decision): this row runs after rows 30 and 31, which the batch order
  was changed to run first, because step 2 reads the field row 30 adds and step 3 reads the printed pair row 31
  adds. Running this row in the plan's frozen order would have made both steps fail.

## Design decisions
- The assertion checks the aggregate string, not the counters object, because REQ-004's acceptance criterion
  is the operator-visible line; the aggregate surface itself is asserted in row 10's test path.
- No case asserts source content or a repository path, consistent with `skills/DESIGN.md` No secrets in
  output.

## Alternatives considered
- Asserting the line in `tests/agent/commands/test_cmd_context_refactor.py`. Rejected: that file covers the
  token-line refactor and is not a target row; the plan assigns the `/context` state line to this file.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_context.py`

### Procedure
1. Add `TestFormatRepositoryContextStatus` (new) after `TestFormatMemoryStatus` at
   `tests/agent/commands/test_agent_cmd_context.py:558`: the disabled case, and the enabled case with source
   count and aggregate size.
   - Superseded (Step 3a, 2026-12-01, owner decision): the class and its three cases already exist at
     `tests/agent/commands/test_cmd_context_refactor.py:107-142`, written in row 14's cycle. Nothing is added
     here.
2. Extend `TestCollectContextState` (`tests/agent/commands/test_agent_cmd_context.py:672`) with the case
   that the new field carries the formatter result.
3. Add the printed-line case in `TestCmdContext` (`tests/agent/commands/test_agent_cmd_context.py:734`) so
   the Repository Context line appears in the captured output.

### Method
- Keep the additions inside the existing classes for steps 2 and 3 and add exactly one new class, so the
  module's per-function grouping stays intact.

### Details
- No existing assertion changes.
  - Note (2026-12-01): the two additions land inside `TestCollectContextState` and `TestCmdContext`; the
    superseded formatter class means no new class is added to the module, so the module gains two cases and no
    existing assertion changed.

## Compatibility considerations
- Additive; the plan's Predictable fallout check records no pinned count in this file.

## Security considerations
N/A: fixtures hold synthetic counters, not content or paths.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -v`
  (Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The disabled, enabled, and printed-line cases pass, and the aggregate line cannot print content or a path.

## Out of Scope
- The formatter implementation (row 14), the `ContextStateView` field (row 30), the print statement
  (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `TestFormatRepositoryContextStatus` (new) and the state-view and printed-line cases | Completed | 2026-12-01T17:19:38+09:00 | 2026-12-01T17:19:38+09:00 | two cases landed — the state-view pass-through case in TestCollectContextState and the printed-line case in TestCmdContext. The formatter class is superseded (owner decision): the three cases already exist at tests/agent/commands/test_cmd_context_refactor.py:107-142 from row 14's cycle. The cases could only run after rows 30 and 31, which the batch order was changed to run first. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | targeted run 79 passed, 0 failed (two new cases plus the existing 77). Fast gates pass on the file (ruff check/format, test taxonomy, mock patch targets, docstrings, comment length, workitem structure). The full validation sequence stays open until the batch-end run; the stale-manifest gate still needs the one regeneration for resolve_repo_root. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 2026-12-01T17:19:38+09:00 | — | N/A: no docs/ row in this Plan (amem009 owns it). The gate results are recorded under step 2. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| Procedure 2, 3 | The two cases read code that lands in later plan rows: `ContextStateView.repo_status` (row 30) and the printed pair in `cmd_context.py` (row 31). In the plan's frozen order these cases could not pass, so the cycle could not close. | Yes — the owner reordered the batch so rows 30 and 31 run before this row; both landed and the cases pass. | 2026-12-01 |
| Procedure 1 | The formatter class the procedure assigns to this file was already written in row 14's cycle at `tests/agent/commands/test_cmd_context_refactor.py:107-142`, so executing it here would duplicate three existing cases. | Yes — the owner decided to supersede this step rather than duplicate the class; the cases in row 14's file are the assertion path for the formatter. | 2026-12-01 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/commands/test_agent_cmd_context.py`

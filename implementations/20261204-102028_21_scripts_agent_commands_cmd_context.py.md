## Goal
- Add the reserve and margin lines to `/context`, keeping the existing per-category percentage lines, so the operator sees the full budget as the requirement defines it (`REQ-009` per-category percentages plus reserve and margin / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/commands/cmd_context.py` only.

## Assumptions
- The percentage lines already print (`scripts/agent/commands/cmd_context.py:105` for characters and `:119` for tokens), so this row adds lines only and does not reimplement the percentage calculation (plan Evidence, re-verified in Step 3a).
- The command reads the view through `collect_context_state()` (`scripts/agent/services/context_view.py:173`), so the new values come from the view and the display model (rows 16, 17), not from a calculation in the command.
- Output is written through `self._out.write_kv()` and `self._out.write()`, which is the existing single-source pattern for this command.

## Design decisions
- Add two `write_kv` entries for reserve and margin after the existing breakdown block, using the fields added by row 16.
- Print the estimate label only when `state.token_is_exact` is false, matching the existing branch at `scripts/agent/commands/cmd_context.py:106`, so an estimate-derived percentage stays distinguishable (UNK-05).

## Alternatives considered
- Printing the values read directly from `AgentContext.config`: rejected, the command already delegates to the view, and reading configuration here would break the display model's single-source rule.

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure
1. Add the reserve and margin lines in `_cmd_context()` (`scripts/agent/commands/cmd_context.py:51`) from `state.breakdown.token_reserve` and `token_margin` (row 16).
2. Do not change the existing percentage lines or the label column width.
3. Keep the no-data path: the command returns the error string when `collect_context_state()` raises `ContextStateBuildError` (`scripts/agent/commands/cmd_context.py:55`), so the new lines must not introduce a second error path.

### Method
- Add two output lines; no calculation, no new import.

### Details
- Values that are `None` print as the existing empty form rather than as a computed zero, since the display model documents `None` for exact-but-unknown token fields.

## Compatibility considerations
- `tests/agent/commands/test_agent_cmd_context.py` is this row's validation file per the plan row; existing assertions on the printed lines continue to pass because the new lines are additions.

## Security considerations
- Aggregate values only (REQ-010); the command prints counts, percentages and configured numbers.

## Rollback considerations
- N/A: revert the commit; the row is two output lines.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_context.py` — the reserve and margin lines print and the percentage lines are unchanged (plan Tests, `REQ-009` / `AC-4`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- `/context` reports per-category percentages plus reserve and margin, and an estimate-derived percentage remains distinguishable from an exact one.
- Existing output assertions pass unchanged.

## Out of Scope
- The percentage calculation (row 17), the display model fields (row 16), the `/stats` block (row 20), the reason display in `/debug verbose` (row 22), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the reserve and margin lines from the extended display model | Pending | — | — | Needs rows 16 and 17 |
| 2 | Extend `tests/agent/commands/test_agent_cmd_context.py` with the new lines and the estimate-label case | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-009` (per-category percentages, reserve and margin in `/context`) / `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/commands/cmd_context.py`

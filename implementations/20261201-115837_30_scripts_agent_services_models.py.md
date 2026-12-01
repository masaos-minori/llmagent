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
2. Leave every other dataclass in the module unchanged.

### Method
- One field and its default; no import or helper changes.

### Details
- Module size stays under the 24576 B gate (13414 B now).
- The dataclass stays frozen, so the field is read-only after construction.

## Compatibility considerations
- `ContextStateView` is read by 43 `scripts/` and 28 `tests/` files per the plan's Change-impact row; the
  change is additive with a default, so no consumer changes.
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
| 1 | Add `repo_status` (new) to `ContextStateView` | Pending | — | — | — |
| 2 | Tests: asserted through row 25 (`tests/agent/commands/test_agent_cmd_context.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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

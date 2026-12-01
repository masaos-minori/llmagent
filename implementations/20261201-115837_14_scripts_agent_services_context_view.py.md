## Goal
Build the Repository Context aggregate state for `/context` as a formatted string, in the module that owns
the `/context` state assembly (REQ-004; Decision D1: the command handler prints, this module builds).

## Scope
- Add `format_repository_context_status` (new) beside `_format_memory_status`
  (`scripts/agent/services/context_view.py:130`) and pass its result into `collect_context_state`
  (`scripts/agent/services/context_view.py:155`).
- No printing here, and no field definition here: the field is row 30
  (`scripts/agent/services/models.py`), the print is row 31 (`scripts/agent/commands/cmd_context.py`).
- Counts only; no content, no path, no secret value.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The aggregate counters are read through row 10's read-only accessor on `AgentContext`; this module does
  not rebuild the snapshot or reach package internals.
- Before the first turn (row 26) the reference is `None`, so the formatter must return a disabled or empty
  status rather than raising.
- The formatter returns a string in the same shape as `mem_status`, because the print block in
  `scripts/agent/commands/cmd_context.py:93` writes one string value per label.

## Design decisions
- The state line is built in this module, not in the command handler, per the plan's Step 2 correction: the
  `/context` state is assembled by `collect_context_state` and the memory status line at
  `scripts/agent/services/context_view.py:130` is the pattern to follow.
- The formatter reports stage-level aggregate state (enabled or disabled, source count, aggregate size), so
  the value is stable for a turn and cannot expose content.

## Alternatives considered
- Returning a structured object instead of a string. Rejected: `ContextStateView` holds scalar fields, and a
  nested object would make the command handler interpret package types, which Decision D1 forbids.

## Implementation
### Target file
`scripts/agent/services/context_view.py`

### Procedure
1. Add `format_repository_context_status` (new) after `_format_memory_status` at
   `scripts/agent/services/context_view.py:130`; it reads the row 10 accessor and returns a string of
   aggregate counts, with a disabled or empty form when the reference is `None`.
2. In `collect_context_state` (`scripts/agent/services/context_view.py:155`), pass the result into the
   `repo_status` (new) field added by row 30.

### Method
- Follow the existing single-purpose formatter shape (`scripts/agent/services/context_view.py:130`) so the
  new function has no side effects and is testable without a command context.

### Details
- Module size stays under the 24576 B gate (7027 B now).
- The returned string contains counts and sizes only; no source path is included.

## Compatibility considerations
- Additive; `collect_context_state` callers do not change, since the new field carries a default (row 30).
- The Related Tests file `tests/agent/commands/test_cmd_context_refactor.py` is not a target row, so the
  formatter case is added by this document's own test step.

## Security considerations
- Counts only (REQ-004, Acceptance Criteria); no unsafe path or secret value is rendered.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_context_refactor.py tests/agent/commands/test_agent_cmd_context.py -v`
  (this row's Related Tests and row 25's file; Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- `collect_context_state` returns the aggregate string for a configured section and a safe empty state when
  the section is disabled, and no content or path appears in the value.

## Out of Scope
- The `ContextStateView` field definition (row 30), the printed line (row 31), selection internals
  (row 11).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `format_repository_context_status` (new) and pass its value through `collect_context_state` | Pending | — | — | — |
| 2 | Add the formatter case in `tests/agent/commands/test_cmd_context_refactor.py` | Pending | — | — | — |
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
- **Related target files**: `scripts/agent/services/context_view.py`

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
- The printed-line case follows `TestCmdContext` at `tests/agent/commands/test_agent_cmd_context.py:734`,
  which captures stdout, and the state-view construction pattern at
  `tests/agent/commands/test_agent_cmd_context.py:672` (`TestCollectContextState`).
- The fixture context (`_make_ctx`) has no repository-context service, so the disabled case is asserted
  through the fixture and the enabled case through a stub snapshot holding counters only.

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
2. Extend `TestCollectContextState` (`tests/agent/commands/test_agent_cmd_context.py:672`) with the case
   that the new field carries the formatter result.
3. Add the printed-line case in `TestCmdContext` (`tests/agent/commands/test_agent_cmd_context.py:734`) so
   the Repository Context line appears in the captured output.

### Method
- Keep the additions inside the existing classes for steps 2 and 3 and add exactly one new class, so the
  module's per-function grouping stays intact.

### Details
- No existing assertion changes.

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
| 1 | Add `TestFormatRepositoryContextStatus` (new) and the state-view and printed-line cases | Pending | — | — | — |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/commands/test_agent_cmd_context.py`

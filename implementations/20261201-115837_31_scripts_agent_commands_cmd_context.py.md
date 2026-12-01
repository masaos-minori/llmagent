## Goal
Print the Repository Context aggregate line on `/context` from the state view (REQ-004; amendment row,
2026-12-01, owner decision).

## Scope
- Add one label-value pair to the existing `write_kv` block in `scripts/agent/commands/cmd_context.py:91-94`.
- No formatting logic here: the value comes from row 14's formatter through the field added by row 30.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The new pair is added beside `("Memory layer    ", state.mem_status)` at `scripts/agent/commands/cmd_context.py:93`,
  so `/context` keeps one line per aggregate section and the label column width follows the block's existing
  padding style.
- The value is an empty or disabled string when the section is inert, so the line prints without raising.

## Design decisions
- The handler prints only, consistent with the plan's Step 2 correction that the state itself is built in
  `scripts/agent/services/context_view.py`; the handler stays free of aggregate computation.
- Label text uses the block's fixed-width label convention so the output alignment does not change for the
  existing lines.

## Alternatives considered
- Printing the aggregate inside the formatter. Rejected: `context_view.py` returns a state view and has no
  output contract; writing from a service module would split the CLI output owner.

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure
1. Add one label-value pair for the Repository Context aggregate to the `write_kv` block that already prints
   `state.mem_status` (`scripts/agent/commands/cmd_context.py:93`).
2. Keep the existing `Git` pair after it, so the order of the section lines is unchanged.

### Method
- One entry in the existing block; no new conditional, since the formatter already renders the disabled
  state.

### Details
- Module size stays under the 24576 B gate (9121 B now).
- Label width follows the block's existing padded labels.

## Compatibility considerations
- Additive; the printed output gains one line, so the assertion is added in
  `tests/agent/commands/test_agent_cmd_context.py` (row 25), this row's only Related Tests file and a target
  row itself.
- `tests/agent/commands/test_cmd_context_refactor.py` is row 14's Related Tests file and is not a target row;
  its token-line assertions do not read the new pair.

## Security considerations
- The printed value is the aggregate string built by row 14: counts and sizes only, no content, path, or
  secret (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -v`
  (Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- `/context` shows the Repository Context aggregate line, and the existing lines and their alignment are
  unchanged.

## Out of Scope
- The formatter (row 14), the state-view field (row 30), the `/stats` and `/debug verbose` rows (15 and 16).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Repository Context label-value pair to the existing `write_kv` block | Pending | — | — | — |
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
- **Related target files**: `scripts/agent/commands/cmd_context.py`

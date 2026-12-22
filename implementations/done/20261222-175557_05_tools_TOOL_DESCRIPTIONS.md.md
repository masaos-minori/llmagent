## Goal
- Update the `check_db_separation.py` row of `tools/TOOL_DESCRIPTIONS.md` so it names the connection-owner check (REQ-006; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Documentation-only row (lightweight fill); the gate is the `tools/`<->`TOOL_DESCRIPTIONS.md` drift check selected by `uv run python tools/run_validation_gates.py` (`rules/tool-gates.md`).
- Work order: executed after the checker (seq 03) so the description states behavior that exists.
- The current row (line 217 at evidence revision `becd373bf579`) lists six checked areas and says `six-store separation`; the store count is unchanged by this Plan, only a seventh checked area is added.

## Design decisions
- Add the new area at the end of the existing list, in the row's existing style (area names, one clause each), and keep the exit-code clause last.

## Alternatives considered
N/A: single-row documentation edit; the placement and wording are fixed by the Plan.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Read the row (`rg -n "check_db_separation.py" tools/TOOL_DESCRIPTIONS.md`).
2. Edit the tail of the description per Details.
3. Run the validation commands.

### Method
- Edit tool insertion/replacement only; no other line of the file changes.

### Details
In the `check_db_separation.py` row, change the end of the description

```text
..., sqlite-vec scope, and `ATTACH`/schema-qualified access in `scripts/` SQL strings (exit code 1 on violation)
```

to

```text
..., sqlite-vec scope, `ATTACH`/schema-qualified access in `scripts/` SQL strings, and `sqlite3.connect` call sites in `scripts/` outside each store's connection-owner module set or a recorded exception (exit code 1 on violation)
```

Re-read the row first and adapt to its exact current text; the tool name, type, and purpose clause at the start of the row do not change.

## Compatibility considerations
N/A: documentation-only; no reader of this file depends on the edited line's position.

## Security considerations
N/A: documentation-only change, no trust boundary involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` for the changed file (includes the `tools/`<->`TOOL_DESCRIPTIONS.md` drift row).
- Manual check: the row still has the same number of table columns and a single line.

## Completion criteria
- The `check_db_separation.py` row names the connection-owner check and keeps the exit-code clause (REQ-006).
- The documentation gates pass (AC-7).

## Out of Scope
- Any other tool row, the tool's code (seq 03), and the docs rows (seq 01, 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `check_db_separation.py` row per Implementation > Details | Completed | 20261222-1815 | 20261222-1815 | |
| 2 | Run `tools/run_validation_gates.py` for the changed file (drift row) | Completed | 20261222-1815 | 20261222-1815 | |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261222-092952_dbaccess002_sqlite-connection-owner-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-170208_dbaccess002_sqlite-connection-owner-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-175557
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

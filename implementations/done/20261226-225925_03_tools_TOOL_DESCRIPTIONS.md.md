## Goal
Remove the resolved deviation row and state the fixed contract in the detail row (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the deviation-table row (currently `:27`) and the detail-table row (currently `:269`).

## Assumptions
- The owner decision is FIX (Plan Design): a broken spec reporting success is the one failure mode a validation tool must not have, the docstring already documents exit `2` for input errors, and no caller distinguishes exit `1` from `2` (the checker is hand-run only).
- pytest exit codes: `0` pass, `1` tests failed, `2` interrupted, `3` internal error, `4` usage error, `5` no tests collected; only `1` means a mutation was caught.
- The required keys are exactly `file`, `edits`, `tests` — `name` stays optional (`check.get`) and `expect` is not read by the checker.

## Design decisions
- Delete the deviation row once the checker matches its documented contract (the row's own "Callers reviewed" column already notes the fix was pending an owner decision, now recorded FIX in the Plan Design).
- Extend the detail row's exit-code sentence to name the runner error, matching the updated docstring.

- Up-front validation pass (UNK-01): iterate every spec entry before the mutation loop and require `file`/`edits`/`tests`; on a violation print `environment_error: <name>: missing required key '<key>'` to stderr and return `2` without writing any file, reusing the existing `environment_error:` + exit-2 pattern.
- `caught` becomes three-way (UNK-02): pytest exit `1` is caught, exit `0` survived, any other exit appends a `runner_error: <name> (pytest exit <code>)` finding (checker exit `1`) inside the existing `try`, so the `finally` still restores the file.

## Alternatives considered
- Re-document the two weaknesses as intended instead of fixing them: rejected in the Plan Design (the docstring already states the fixed contract; a validation tool that reports success for a broken spec is untrustworthy).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Delete the `check_procedure_mutations.py` row from the exit-code deviation table (currently `:27`): after the fix neither weakness exists.
2. In the detail row (currently `:269`), extend the exit sentence to "Exit 0 every mutation caught, 1 a mutation survived, an edit did not match, or the test runner errored (non-test-failure pytest exits `2`/`3`/`4`/`5` reported as runner_error findings), 2 usage or input error (including a spec entry missing `file`, `edits`, or `tests`)".

### Method
- Row-level edits only; the sync gate compares the tables against the tool inventory.

### Details
N/A: one deletion, one row edit.

## Compatibility considerations
- The deviation table keeps its other rows; deleting one row does not change the table's framing paragraph.

## Security considerations
- The checker writes only the mutated source file and restores it in a `finally`; the new error paths preserve the restore guarantee (the validation path writes nothing).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` after the checker change lands: `No issues found.` (`REQ-005`).

## Completion criteria
- No `check_procedure_mutations.py` row remains in the deviation table; the detail row states the fixed exit contract; the sync check passes.

## Out of Scope
- The spec JSON schema beyond required-key validation (`name` optional, `expect` not read).
- Running the checker from a gate or hook: separate decision, no caller change.
- The `check_import_cycles.py` relative-import deviation: tracked in `impcyc001` (done).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the deviation row and extend the detail row's exit contract | Completed | 20261226-230234 | 20261226-230234 | deviation-table row deleted (both weaknesses fixed); detail row exit sentence extended: exit 1 also covers a runner error (pytest exit other than 0/1 reported as a runner_error finding) and exit 2 covers a spec entry missing a required key |
| 2 | Run the documentation checker (`check_tool_descriptions_sync.py`) | Completed | 20261226-230234 | 20261226-230234 | check_tool_descriptions_sync.py reports No issues found, exit 0 |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261225-124541_procmut001_check-procedure-mutations-exit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-100608_procmut001_check-procedure-mutations-exit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-225925
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

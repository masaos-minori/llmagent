## Goal
Replace the stale assertion that `/memory` is registered with one that it is not, so the test records the ADR-008 retirement and the full suite has no failure inherited from the memory-surface removal (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
`tests/docs/test_command_docs_sync.py` only.

## Assumptions
- `/memory` is not in the registered command set at HEAD, so `test_memory_commands_in_registry` fails today (Plan Step 3, ran the module: one failure).
- The retirement is decided by ADR-008 INV-20 to INV-22; `SHARED-003` keeps only the Episodic Vector enablement condition open. Reversing it needs an owner decision recorded in `SHARED-003`.
- The module already has the same pattern for a retired command: `test_db_commands_not_in_registry`.

## Design decisions
- Rename the test to `test_memory_commands_not_in_registry` (new) and invert the assertion, mirroring `test_db_commands_not_in_registry`.
- Cite ADR-008 INV-20 to INV-22 in the docstring so the test documents the decision.

## Alternatives considered
Deleting the test was rejected: it would drop the guard against re-registering a retired command.

## Implementation
### Target file
`tests/docs/test_command_docs_sync.py`
### Procedure
1. In `TestCommandDocsSync`, rename `test_memory_commands_in_registry` to `test_memory_commands_not_in_registry` (new).
2. Change its docstring to say `/memory` is no longer registered (retired by ADR-008 INV-20 to INV-22) and its assertion to `assert "/memory" not in registered, "/memory should not be registered"`.

### Method
One test rewritten in place, following the existing `/db` test.

### Details
- `get_registered_commands()` is the helper the neighbouring tests use; the new test calls it the same way.

## Compatibility considerations
N/A: test-only; no command is registered or removed.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on `tests/docs/test_command_docs_sync.py`.
- `uv run pytest tests/docs/test_command_docs_sync.py -q` with all five tests collected and passing.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module passes with no failure and states that `/memory` is not registered (REQ-005).
- No command registration changed (REQ-005).

## Out of Scope
- Re-registering `/memory` or any change to the command registry.
- `SHARED-003` and the Episodic Vector enablement condition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-103927 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: the test asserted /memory in the registry; ADR-008 INV-21 states Episodic Memory is the only persistent Agent memory with no user-facing CRUD contract, and the registry has no /memory command. Renamed and inverted per the procedure, mirroring test_db_commands_not_in_registry. No procedure correction needed. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-103927 | This row is itself the test row. pytest tests/docs/test_command_docs_sync.py: 5 passed (the previously failing module failure cleared). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-104001 | ruff format/check and mypy pass on the file. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A: this row is the test row; the docs rows are Plan rows 13-19. |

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
- **Requirement ID**: REQ-005 (the registry test states the approved retirement of `/memory`)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `tests/docs/test_command_docs_sync.py`

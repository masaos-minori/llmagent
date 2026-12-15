## Goal
Delete the module and its unused `_EPISODIC_INSERT_SQL` once nothing imports it (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the file deletion. Not in scope: any other module.

## Assumptions
- After the previous document no importer remains: `rg -n sql_constants scripts tests docs registry tools` must return no match before deleting.
- The module has no baseline entry in `tools/check_docstrings_baseline.txt`.

## Design decisions
- Single-file deletion.

## Alternatives considered
Keeping an empty module was rejected.

## Implementation
### Target file
`scripts/agent/memory/sql_constants.py`

### Procedure
1. Run the `rg` check above. 2. Delete the file. 3. Run `tools/check_docstrings.py` and the memory and db tests.

### Method
Use a single-file delete only.

### Details
`rg -n "sql_constants" scripts tests docs registry tools` returns no match afterwards; the deployed tree may keep a stale copy (inert).

## Compatibility considerations
N/A: no importer.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
Restore the file from git history.

## Validation plan
- `uv run pytest tests/db/test_db_store_impl.py tests/agent/memory`
- `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- `scripts/agent/memory/sql_constants.py` does not exist and the repository search returns no match (`REQ-003`).

## Out of Scope
- The text of `_EPISODIC_UPSERT_SQL`, the FTS delete-then-insert strategy, `mapper.py`, and the module merges.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify no importer remains and delete `scripts/agent/memory/sql_constants.py` | Completed | 20261215-123133 | 20261215-123142 | Files: scripts/agent/memory/sql_constants.py (deleted) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-123142 | 20261215-123928 | ruff, mypy, lint-imports, bandit, check_docstrings, module size clean; batch full suite 19717 passed, diff-cover 100% |
| 3 | Update documentation: N/A | Completed | 20261215-123928 | 20261215-123928 | N/A: no docs/00_index.md task-scope mapping for the changed files |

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
- **Requirement ID**: `REQ-003` (delete the module)
- **Source issue**: issues/20261214-192207_memrev007_unify-episodic-sql-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-104859_memrev007_unify-episodic-sql-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-111953
- **Related target files**: `scripts/agent/memory/sql_constants.py`

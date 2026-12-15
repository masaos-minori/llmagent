## Goal
Give the episodic write path one home for its SQL: define the five constants in `write_ops.py`, use them in `_insert_event` and `write_relation` (`REQ-001`), and point the DDL-shape test at them (`REQ-002`) with no change to the executed SQL (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: five module-level constants, the inline literals, the `sql_constants` import, and the companion test's imports and statement list. Not in scope: the upsert text, `mapper.py`.

## Assumptions
- The FTS and Vector literals are byte-identical to the constants in `sql_constants.py` (checked in Plan Step 3); `_EPISODIC_FTS_DELETE_SQL` (new) is new and covers `DELETE FROM episodic_events_fts WHERE event_id = ?`.
- `sql_constants.py` stays until the next document deletes it, so the package stays green after this one.

## Design decisions
- Define `_EPISODIC_UPSERT_SQL`, `_EPISODIC_FTS_INSERT_SQL`, `_EPISODIC_VEC_INSERT_SQL`, `_EPISODIC_FTS_DELETE_SQL` (new), `_RELATION_INSERT_SQL` (new) at module level and reference all by name.
- Copy the statement text verbatim from `sql_constants.py`.

## Alternatives considered
Keeping `sql_constants.py` authoritative (Issue Option B) was rejected: the lean and the Plan choose the consuming module as the single definition site.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`

### Procedure
1. Characterize: run `tests/db/test_db_store_impl.py` and `tests/agent/memory/test_memory_layer.py` green. 2. In `write_ops.py` define the five constants copied verbatim and replace the import and the three inline literals in `_insert_event` with names. 3. In the companion test import the constants from `agent.memory.write_ops` and add the delete statement to the DDL-shape list at `:605-616`. 4. Re-run.

### Method
If the test's table-name helper cannot parse the delete statement, report it instead of dropping the statement. Mutation check in a scratch copy: change one character of the FTS insert text and confirm a test fails.

### Details
After the edit `rg -n "INSERT INTO|DELETE FROM" scripts/agent/memory/write_ops.py` shows each statement only inside a named constant.

### Companion test files
- `tests/db/test_db_store_impl.py`
  - Procedure: Import the constants from `agent.memory.write_ops` and add the FTS delete statement to the shape list.
  - Validation: `uv run pytest tests/db/test_db_store_impl.py` passes.

## Compatibility considerations
N/A: private constants, identical SQL.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_store_impl.py tests/agent/memory/test_memory_layer.py tests/db/test_session_vector_mode.py`
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`

## Completion criteria
- No inline SQL literal remains in `_insert_event` (`REQ-001`).
- The DDL-shape test covers the five statements the write path runs (`REQ-002`).
- The write-path tests pass unchanged (`REQ-004`).

## Out of Scope
- The text of `_EPISODIC_UPSERT_SQL`, the FTS delete-then-insert strategy, `mapper.py`, and the module merges.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define the five constants and use them in `scripts/agent/memory/write_ops.py` | Completed | 20261215-123106 | 20261215-123133 | Step2 clean; Files: scripts/agent/memory/write_ops.py, tests/db/test_db_store_impl.py targeted 90 passed; mutation check (FTS table name) fails the shape test, restored |
| 2 | Re-point the DDL-shape test imports and statement list (companion test file) | Completed | — | 20261215-123133 | targeted 90 passed; mutation check (FTS table name) fails the shape test, restored |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-123133 | 20261215-123928 | ruff, mypy, lint-imports, bandit, check_docstrings, module size clean; batch full suite 19717 passed, diff-cover 100% |
| 4 | Update documentation: N/A, no document names the constants | Completed | 20261215-123928 | 20261215-123928 | N/A: no docs/00_index.md task-scope mapping for the changed files |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (single SQL home and its guard)
- **Source issue**: issues/20261214-192207_memrev007_unify-episodic-sql-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-104859_memrev007_unify-episodic-sql-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-111953
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/db/test_db_store_impl.py`

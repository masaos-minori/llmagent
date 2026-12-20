## Goal
- Give the episodic write path one home for its SQL: move the statement constants into `scripts/agent/memory/write_ops.py`, make `_insert_event` use them by name (including the FTS delete literal), delete `scripts/agent/memory/sql_constants.py` and its unused statement, and point the DDL-shape test at the constants production executes.

## Priority
Medium

## Scope
- **In-Scope**: define five module-level constants in `write_ops.py` and use them in `_insert_event` and `write_relation`; switch the DDL-shape test imports; delete `sql_constants.py`.
- **Out-of-Scope**: the text of `_EPISODIC_UPSERT_SQL` (its column list and `ON CONFLICT` set are the shape the DDL tests compare), the FTS delete-then-insert strategy, `mapper.py` and the embedding packer, and the module merges.
- **Dependencies**: Sequencing-only: per the owner's decision to wire the layer (`memrev001`, Option A, 2026-12-15) `write_ops.py` becomes a production write path, so this lands before the construction site; it also lands before the module-merge Issue (`memrev009`), which must not move `sql_constants.py`. The embedding byte-order change (`memrev004`) calls from `write_ops.py:129`; land in either order but not in one commit. No blocking dependency.

## Background
`scripts/agent/memory/sql_constants.py` declares five statements; `write_ops.py` imports two (`_EPISODIC_UPSERT_SQL`, `_RELATION_INSERT_SQL`) and re-types two others as inline literals inside `_insert_event` (`episodic_events_fts` insert and `episodic_events_vec` insert), plus a third inline literal, the FTS delete. `_EPISODIC_INSERT_SQL` is used by nobody. `tests/db/test_db_store_impl.py:23-27,605-616` imports four constants from the module and asserts their table names exist in the DDL.

## Problem
The one test that checks statement table names validates `sql_constants` text, while the statements the write path actually executes for FTS and Vector are separate literals that nothing checks. Verification against the tree confirmed the Issue and added: the two inline literals are byte-identical to their constants (a Python check against `write_ops.py` returned true for both), no document, manifest, or tool names `sql_constants` (`rg` finds only its own docstring, `write_ops.py`, and the test), and no other package has such a module.

## Reason for Change
One definition site per statement and a guard over the SQL that runs, before the layer is wired into production.

## Implementation Intent
Option A, the Issue's lean: keep `write_ops.py` as the single definition site with `_EPISODIC_UPSERT_SQL`, `_EPISODIC_FTS_INSERT_SQL`, `_EPISODIC_VEC_INSERT_SQL`, `_EPISODIC_FTS_DELETE_SQL` (new, the `DELETE FROM episodic_events_fts WHERE event_id = ?` literal), and `_RELATION_INSERT_SQL`; delete `_EPISODIC_INSERT_SQL` and the module. The test imports from `agent.memory.write_ops` and its list gains the delete statement.

## Requirements
- `REQ-001`: `write_ops.py` defines the five constants (the upsert text unchanged) and `_insert_event` references all four of its statements by name, with no inline SQL literal left in the write path.
- `REQ-002`: `tests/db/test_db_store_impl.py` imports the constants from `agent.memory.write_ops`, and its DDL-shape assertion covers the four statements `_insert_event` executes plus the relation statement.
- `REQ-003`: `scripts/agent/memory/sql_constants.py` is deleted together with the unused `_EPISODIC_INSERT_SQL`; `rg -n sql_constants scripts tests docs registry tools` returns no match.
- `REQ-004`: No behavior change: the executed SQL text and parameter order are identical, and the write path tests pass unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify | Define the five SQL constants and use them in `_insert_event` and `write_relation`; drop the `sql_constants` import | REQ-001, REQ-004; AC-1, AC-4 | `scripts/agent/memory/write_ops.py:20` imports two constants; `:120-130` hold the three inline literals; the FTS and Vector literals equal the module's constants (checked in Step 3) | `tests/db/test_db_store_impl.py`, `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/db/test_db_store_impl.py` | Modify | Import the constants from `agent.memory.write_ops` and add the delete statement to the DDL-shape list | REQ-002; AC-2 | `tests/db/test_db_store_impl.py:23-27` imports from `agent.memory.sql_constants`; `:605-616` lists four statements (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/sql_constants.py` | Delete | Delete the module and its unused statement | REQ-003; AC-3 | `scripts/agent/memory/sql_constants.py` (2050 B) has `_EPISODIC_INSERT_SQL` with no user; after the previous rows no importer remains (checked in Step 3) | N/A: deleted file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/store.py` | The canonical store reading the same tables; confirms the table names the DDL test checks | REQ-002 |
| `scripts/db/schema_sql.py` | The session DDL the shape test compares against (`build_session_schema_sql`) | REQ-002 |
| `tests/agent/memory/test_memory_layer.py` | Exercises `save_event` through the write path end to end | REQ-004 |

## Acceptance Criteria
- AC-1: `rg -n "INSERT INTO|DELETE FROM" scripts/agent/memory/write_ops.py` shows each statement only inside a named module-level constant (REQ-001).
- AC-2: the DDL-shape test imports from `agent.memory.write_ops` and its statement list contains the upsert, FTS insert, FTS delete, Vector insert, and relation statements (REQ-002).
- AC-3: `scripts/agent/memory/sql_constants.py` does not exist and `rg -n "sql_constants" scripts tests docs registry tools` returns no match (REQ-003).
- AC-4: `uv run pytest tests/db/test_db_store_impl.py tests/agent/memory tests/db/test_session_vector_mode.py -q`, `uv run ruff check scripts tests`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` pass (REQ-001, REQ-004).

## Tests
- Characterization first: run `tests/db/test_db_store_impl.py` and `tests/agent/memory/test_memory_layer.py` green before the edit (REQ-004).
- Mutation check: change one character of `_EPISODIC_FTS_INSERT_SQL` in a scratch copy and confirm the executed write path or the shape test fails, proving the guard covers live SQL (REQ-002).
- The shape test's `_statement_table_names` must parse the delete statement; if it cannot, report it instead of dropping the statement from the list (REQ-002).

## Documentation Impact
N/A: no document or manifest names `sql_constants` or the private constants; `docs/23_agent/agent_11_03` names `write_ops.save_event` only. `uv run python tools/generate_reference_table.py --check` confirms no drift (REQ-003).

## Assumptions
- The module has no baseline entry in `tools/check_docstrings_baseline.txt` (its docstring already carries the separator), so deleting it needs no baseline edit; verify with `uv run python tools/check_docstrings.py` after the deletion.
- Importing private names from `write_ops` in the test matches the current practice of importing private constants from `sql_constants`.
- Overlap: none with another Frozen Plan on these files at planning time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the FTS delete-then-insert pair is the permanent FTS5 sync strategy | The comment only states FTS5 has no upsert | Out of scope; the Plan keeps the strategy and names the delete statement | False |
| UNK-02 | Whether the repository wants per-package SQL constant modules at all | No other package has one | Plan removes this one; revisit only on maintainer objection | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/sql_constants.py` | Delete | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (3 files, no public interface or schema change). Evidence from Step 3: `sql_constants` has two importers (`write_ops.py`, `tests/db/test_db_store_impl.py`); `write_ops.py` has its statements in `_insert_event` and `write_relation`; no manifest, doc, or tool names the module. The import contract is unaffected.

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `radon cc -s` `_insert_event` A (4); `vulture --min-confidence 80` exit 0 for the target files; module sizes 7447 B and 2050 B, far under 32768 B. diff-cover: changed `scripts/` lines are constant definitions and name references covered by the write-path tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Own the statements in `write_ops.py`**
   - [ ] Define the five constants, replace the inline literals and the import (REQ-001, REQ-004; `scripts/agent/memory/write_ops.py`)
2. **Phase 2: Guard the live SQL**
   - [ ] Switch the test imports to `agent.memory.write_ops` and add the delete statement to the DDL-shape list (REQ-002; `tests/db/test_db_store_impl.py`)
3. **Phase 3: Delete the module**
   - [ ] Delete `sql_constants.py` and run the docstring gate (REQ-003; `scripts/agent/memory/sql_constants.py`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Unit | `uv run pytest tests/db/test_db_store_impl.py tests/agent/memory/test_memory_layer.py tests/db/test_session_vector_mode.py` | Pass unchanged in behavior |
| `scripts/` | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run python tools/check_docstrings.py` | No new finding |
| `scripts/agent/memory/` | Contract | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |
| repository | Claim sweep | `rg -n "sql_constants" scripts tests docs registry tools` | No match |

## Risks
- **Risk**: a typo while moving a statement changes executed SQL → **Mitigation**: copy the text verbatim and run the write-path and DDL tests; the mutation check proves the guard sees it.
- **Risk**: the shape helper cannot parse the delete statement → **Mitigation**: stop and report instead of dropping it.
- **Risk**: the deleted file persists in the deployed tree → **Mitigation**: nothing imports it after this change, so a leftover is inert; the deploy hand-off asks the user to check deletion handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: move the constants into `write_ops.py` (row 1) | Completed | — | 20261215-123949 |  |
| 2 | Phase 2: re-point the DDL-shape test (row 2) | Completed | — | 20261215-123949 |  |
| 3 | Phase 3: delete `sql_constants.py` (row 3) | Completed | — | 20261215-123949 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-111953_01_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-111953_03_scripts_agent_memory_sql_constants.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192207_memrev007_unify-episodic-sql-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-104859
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/db/test_db_store_impl.py`, `scripts/agent/memory/sql_constants.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (Option A); `write_ops.py:117-130` | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-4 | `tests/db/test_db_store_impl.py`, `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-4 | `tests/db/test_db_store_impl.py`, `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Issue Required Changes; `test_db_store_impl.py:23-27,605-616` | `tests/db/test_db_store_impl.py` | 2 | AC-2 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent; no importer remains | `scripts/agent/memory/sql_constants.py` | 3 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-111953 -->

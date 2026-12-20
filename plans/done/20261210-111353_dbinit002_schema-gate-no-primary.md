## Goal
- Make the validate-first gate of `scripts/db/create_schema.py` treat any database file that already holds a schema object as an existing database and fingerprint it before any DDL, so a file that has other tables but not the domain's primary table is refused unchanged instead of receiving the schema; keep empty and missing files fresh.

## Priority
Medium

## Scope
- **In-Scope**: the existing-database test in `_refuse_existing_drift` for the three domains (rag, session, workflow); removal of the primary-table map it no longer needs; per-domain tests for a foreign-only file, a view-only file, an empty file, and a missing path.
- **Out-of-Scope**: the fingerprint algorithm and its shadow-table prefix limitation (`scripts/shared/schema_fingerprint.py`); the canonical DDL; the EventBus creation path; `mdq.sqlite` and the audit store; recovery staging; any `docs/*.md` change.
- **Dependencies**: N/A: none. Independent of the sibling deployment issues (the EventBus owner issue touches `deploy/init_db.sh`, a different file).

## Background
- `_refuse_existing_drift` looks up the domain's primary table (`documents`, `sessions`, `tasks`) in `sqlite_master` and returns without a check when it is absent: "A fresh file (no primary table) returns without a check" (`scripts/db/create_schema.py:42-71`). `create_rag_schema`, `create_session_schema`, and `create_workflow_schema` call it before `_execute_schema_ddl` (`:89-136`).
- Reproduced again in this cycle at HEAD `b9efb3e8a` on a scratch file holding only `unrelated_table`, with the module's test fixtures (`_make_db_config`, the vec0-free rag DDL, vec extension load patched out): `create_rag_schema` returned without error and the file then held `unrelated_table` with `documents`, `chunks`, and the FTS tables.
- The deploy flow refuses that shape only after the DDL ran: `deploy/init_db.sh` fingerprints the three databases after `create_schema.py` (`deploy/init_db.sh:34`, `:56-`), and the fingerprint rejects any extra or missing table.
- The primary table is the first statement of each canonical DDL (`CREATE TABLE IF NOT EXISTS documents` at `scripts/db/schema_sql.py:22`, `sessions` at `:85`, `tasks` at `:195`), so a DDL that fails part-way always leaves the primary table behind; the signal does not misclassify a half-created file.
- Probed on in-memory databases: `shared.schema_fingerprint.assert_matches` raises `RuntimeError` (`workflow.sqlite: missing table 'artifacts' defined by the canonical schema ...`) for a database holding only a table, only a view, and nothing at all. An empty file therefore MUST NOT reach the fingerprint, which is why fresh must stay a separate case.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md:53` already states the contract ("An existing database is accepted only when its shape matches the canonical DDL by the shared fingerprint"); no document names the primary-table signal.
- `_PRIMARY_TABLES` and `_refuse_existing_drift` have no user outside `scripts/db/create_schema.py` (`rg`); the three `create_*` functions are called only from the module's own entry point (run by `deploy/init_db.sh`) and from tests.

## Problem
- The check that is meant to run before any write misses a non-empty file without the primary table, which then receives the schema and keeps its foreign content; the refusal comes from a later gate after the file was changed.

## Reason for Change
- The deployment guide says every database is create-only and a mismatching shape is refused and recreated, not migrated. Altering a file that should have been refused weakens that. No data is lost in the reproduced case, which keeps the priority at Medium.

## Implementation Intent
- Classify an existing file by what it contains: a file with no non-internal schema object is fresh; any other file is existing and must equal the canonical shape or is refused before any write. Apply it through the one shared helper for all three domains, keep the fingerprint, the error message shape, and the no-write refusal, and drop the primary-table map that becomes unused.

## Requirements
- `REQ-001`: `_refuse_existing_drift` treats a database holding any schema object whose name does not start with `sqlite_` as existing and runs the fingerprint comparison before any DDL; a mismatch raises `RuntimeError` and adds no schema object to the file.
- `REQ-002`: A database file with no such object (empty file or missing path) stays fresh and is initialized as before, and a database that equals the canonical shape is accepted and stays idempotent.
- `REQ-003`: The fingerprint logic, the canonical DDL, the refusal message shape, and the three `create_*` signatures are unchanged; the helper's unused `domain` argument and the `_PRIMARY_TABLES` map are removed.
- `REQ-004`: Tests for each domain pin the foreign-only refusal (no schema object added), the view-only refusal, and the fresh cases.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/create_schema.py` | Replace the primary-table lookup with an "any non-internal schema object" lookup, drop the `domain` argument and `_PRIMARY_TABLES`, update the helper docstring | The gate returns early for a non-empty file without the primary table; reproduced (checked in Step 2 and Step 3) | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `_refuse_existing_drift` at `scripts/db/create_schema.py:51-71`, `_PRIMARY_TABLES` at `:44-48`, three callers at `:98`, `:116`, `:136`; no other user by `rg` (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `tests/db/test_create_schema.py` | Add per-domain tests for a foreign-only file, a view-only file, an empty file, and a missing path, in `TestValidateFirstGate` | The class covers a present primary table only (`:1367-1516`) (checked in Step 3) | REQ-004; AC-4 | `tests/db/test_create_schema.py:1367-1516` (`TestValidateFirstGate`, six tests) (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `assert_matches` raises for an empty database too, so fresh must be decided before it; MUST NOT change | REQ-001, REQ-002 |
| `scripts/db/schema_sql.py` | The primary table is the first statement of each canonical DDL; MUST NOT change | REQ-001 |
| `deploy/init_db.sh` | Runs `create_schema.py` first and fingerprints afterwards; its behavior for a refused file changes only by refusing earlier; MUST NOT change | REQ-001 |
| `tests/deploy/test_init_db_schema_gate.py` | Existing sandboxed init test that must stay green | REQ-003 |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | States the contract the change makes true (`:53`); no edit needed | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): for each of the three domains, a file holding only an unrelated table, and a file holding only a view, make `create_*_schema` raise `RuntimeError` naming the file label, and the set of schema objects in `sqlite_master` is identical before and after (a byte comparison is not used: opening a database in write mode rewrites header state such as the journal mode even before any DDL, verified in Step 3a).
- AC-2 (REQ-002): an empty file and a missing path are initialized as before, and `test_matching_existing_database_is_accepted` and the idempotency tests pass unchanged.
- AC-3 (REQ-003): `uv run pytest tests/db/test_create_schema.py tests/deploy -q` passes with no existing assertion changed, and `_PRIMARY_TABLES` no longer exists.
- AC-4 (REQ-004): the new tests fail before the change (the foreign-only and view-only cases) and pass after it.

## Tests
- REQ-001, REQ-004: per-domain foreign-only and view-only tests in `tests/db/test_create_schema.py`, comparing the `sqlite_master` rows (type and name) before and after the refused call.
- REQ-002: per-domain empty-file and missing-path cases, plus the existing accepted-database tests.
- Mutation check: restore the primary-table lookup and confirm the new refusal tests fail.

## Documentation Impact
N/A: no `docs/*.md` change. `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md:53` already states the contract the change makes true, and no document names the primary-table signal.

## Assumptions
- `deploy/init_db.sh` runs `create_schema.py` before anything else touches the three files, and the recovery path restores whole databases, so no supported flow pre-creates foreign objects in them; the stricter rule therefore changes no supported flow.
- Names starting with `sqlite_` (`sqlite_sequence`, `sqlite_stat*`, auto indexes) are internal and do not count; the filter is written with an explicit escape for the underscore, because an unescaped `LIKE` treats it as a wildcard.
- The Issue's open question about a file holding only views or triggers is closed by the rule: any non-internal schema object makes the file existing, and the fingerprint then refuses it for its missing canonical tables.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `mdq.sqlite` and the audit store need the same rule | Out of this module's three domains; their creation paths were not traced | Decide separately; not part of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/create_schema.py` | Modify | Low: private helper; callers are the module's entry point and tests | 6 | High | not applicable (rsynced) |
| `tests/db/test_create_schema.py` | Modify | Low | 14 | High | not applicable (rsynced) |

## Design
- Findings (Step 2 and Step 3, checked by command): the defect reproduces; the primary table is the first DDL statement, so partial DDL never looks fresh; the fingerprint rejects an empty database, so the fresh case must be decided before it; the helper and its map have no user outside the module; the documentation already states the target contract.
- Shape of the change: one `sqlite_master` lookup for any row whose name does not start with `sqlite_` (escaped), returning early when none exists, otherwise `assert_matches` as today. The `domain` parameter and `_PRIMARY_TABLES` are removed and the three call sites drop the argument.
- Consumer scan and predictable fallout: private names with no outside user; `tools/check_docstrings_baseline.txt` lists the module (`empty description` for its module docstring) and stays valid because the module docstring is not edited; no inventory, count, or generated block is affected.
- Quality baseline (Step 5): `radon cc` for the module: every function A (highest `_refuse_existing_drift` 3); `vulture --min-confidence 80`: none; `bandit` on the file: 0 findings. The diff-cover baseline is N/A before the change (no diff against master); the change MUST reach the threshold in `rules/toolchain.md` section 7 on its changed lines.

## Implementation steps
1. **Phase 1: Classify existing files by content**
   - [ ] Replace the primary-table lookup in `_refuse_existing_drift`, remove `_PRIMARY_TABLES` and the `domain` argument, and update the three call sites and the helper docstring (REQ-001, REQ-002, REQ-003; `scripts/db/create_schema.py`)
2. **Phase 2: Pin the behavior**
   - [ ] Add the per-domain foreign-only, view-only, empty-file, and missing-path tests (REQ-001, REQ-002, REQ-004; `tests/db/test_create_schema.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted tests, the deploy tests, the mutation check, and `uv run python tools/run_validation_gates.py --full`; commit and push first, then hand off to `skills/deploy/SKILL.md` because `scripts/` changed, and deploying is the user's decision (REQ-001 to REQ-004; `scripts/db/create_schema.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/create_schema.py` | Unit | `uv run pytest tests/db/test_create_schema.py -q` | all pass; new tests included |
| `scripts/db/create_schema.py` | Sandboxed integration | `uv run pytest tests/deploy -q` | all pass (skips when `/opt/llm` has no `pyproject.toml`) |
| `scripts/db/create_schema.py` | Mutation | restore the primary-table lookup, run the new refusal tests | they fail; undo the mutation |
| `scripts/db/create_schema.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit scripts/db/create_schema.py -c pyproject.toml`, `PYTHONPATH=scripts uv run lint-imports` | clean |
| all targets | Full | `uv run python tools/run_validation_gates.py --full` | pass |

## Risks
- **Risk**: a supported flow creates objects in a database file before `create_schema` runs and is now refused → **Mitigation**: the assumption above (checked in Step 3); the refusal names the file and the archive-then-recreate recovery already documented applies.
- **Risk**: an unescaped `LIKE` treats `_` as a wildcard and skips real objects such as `sqliteX...` → **Mitigation**: write the filter with an explicit escape and test a name that starts with `sqlite` without the underscore.
- **Risk**: removing the `domain` argument misses a call site → **Mitigation**: the three call sites are the only ones (`rg`), and mypy and the tests fail on a stale call.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classify existing files by content in `scripts/db/create_schema.py` | Completed | — | 20261210-113613 |  |
| 2 | Add the per-domain tests in `tests/db/test_create_schema.py` | Completed | — | 20261210-113613 |  |
| 3 | Deployment and verification (tests, mutation check, gates, commit, push, deploy hand-off) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-112141_01_scripts_db_create_schema.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261210-112141_02_tests_db_test_create_schema.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095507_dbinit002_schema-gate-no-primary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-111353
- **Evidence revision**: b9efb3e8ad1cfae2b6bb7724298b78a01e9894fa
- **Related target files**: `scripts/db/create_schema.py`, `tests/db/test_create_schema.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; reproduction at `scripts/db/create_schema.py:51-71` | `scripts/db/create_schema.py` | 1 | AC-1 | per-domain refusal tests | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (per-domain tests) | `tests/db/test_create_schema.py` | 2 | AC-1 | per-domain refusal tests | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria (empty file and missing path) | `scripts/db/create_schema.py` | 1 | AC-2 | existing accepted and idempotency tests | Explicit in issue |
| REQ-002 | Issue Required Changes | `tests/db/test_create_schema.py` | 2 | AC-2 | fresh-case tests | Explicit in issue |
| REQ-003 | Issue Constraints; helper has no user outside the module | `scripts/db/create_schema.py` | 1 | AC-3 | existing tests, mypy | Derived from confirmed evidence |
| REQ-004 | Issue Testing Expectations | `tests/db/test_create_schema.py` | 2 | AC-4 | mutation check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-112141 -->

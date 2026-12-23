## Goal
- One function, `db.schema_sql.canonical_ddl`, maps a database domain to its canonical DDL, and the three `create_*_schema` functions share one create sequence.

## Priority
Low

## Scope
- **In-Scope**: Adding `canonical_ddl`, using it at every parameterized selection site, factoring the create sequence, dropping the workflow-only `commit()`, and repointing test patches.
- **Out-of-Scope**: Any DDL text or schema change, and the workflow-only sites that take no parameter (`agent/services/workflow_schema.py`, `deploy/setup_services.sh`).
- **Dependencies**: Runs after the dbref006 Plan; the dbref013 Plan also edits `rag_consistency_queries.py` and follows this one.
  - **Depends on**: plans/20261223-022722_dbref006_drill-reuse-logical-verification.md | phase all | both edit `scripts/db/recovery_drill.py`; the dbref004 rename of the same files precedes it

## Background
`create_schema`, `recovery_drill._canonical_ddl`, `session_consistency`, `rag_consistency_queries`, the RAG health probe and the heredoc in `deploy/init_db.sh` each choose a `build_*_schema_sql` builder and its arguments.

## Problem
The choice of builder and arguments is repeated in six places, and the three create functions are the same open, drift check and execute sequence.

## Reason for Change
A new DDL parameter must be added at every site or the fingerprint gates disagree.

## Implementation Intent
Add `canonical_ddl(domain, vector_enabled=...)` next to the builders, use it everywhere, and share the create sequence.

## Requirements
- `REQ-001`: `schema_sql.canonical_ddl(domain, *, vector_enabled=True)` returns the DDL of `rag`, `session` or `workflow` with `get_embedding_dims()` applied, and raises `ValueError` for any other domain.
- `REQ-002`: Every parameterized selection site uses it, and the DDL text is byte-identical.
- `REQ-003`: The public `create_*` functions keep their names and behavior through one shared sequence; the workflow-only `commit()` is removed.
- `REQ-004`: Tests patch the builders where they are now looked up.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify: add `canonical_ddl` below the builders, importing `get_embedding_dims`. | One owner for the selection. | REQ-001 / AC-3 | `build_rag_schema_sql`, `build_session_schema_sql(dims, *, vector_enabled=True)`, `build_workflow_schema_sql()`; `db.store_protocols` imports no `db` module (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/db/create_schema.py` | Modify: build each domain's DDL with `canonical_ddl` through one shared create helper, and remove the workflow `commit()`. | Three copies of one sequence. | REQ-002, REQ-003 / AC-1, AC-2 | `create_rag_schema`, `create_session_schema`, `create_workflow_schema`; `SQLiteHelper.commit` acts only inside an open transaction and `executescript` leaves none (checked in Step 3) | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Verified |
| `scripts/db/recovery_drill.py` | Modify: replace the body of `_canonical_ddl` with a `canonical_ddl` call at its call site, or delete it. | Copy of the selection. | REQ-002 / AC-1 | `def _canonical_ddl`, used by `_schema_drift_error` only (checked in Step 3) | `tests/db/test_recovery_drill.py` | Verified |
| `scripts/db/session_consistency.py` | Modify: use `canonical_ddl` in `_check_schema_fingerprint`. | Copy of the selection. | REQ-002 / AC-1 | `build_session_schema_sql(get_embedding_dims(), vector_enabled=vector_enabled)` (checked in Step 3) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/rag_consistency_queries.py` | Modify: use `canonical_ddl` in the schema recognition check. | Copy of the selection. | REQ-002 / AC-1 | `build_rag_schema_sql(get_embedding_dims())` passed to `assert_matches` (checked in Step 3) | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Modify: build `REQUIRED_RAG_TABLES` from `canonical_ddl("rag")`. | Copy of the selection. | REQ-002 / AC-1 | `REQUIRED_RAG_TABLES` calls `build_rag_schema_sql(get_embedding_dims())` (checked in Step 3) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Verified |
| `deploy/init_db.sh` | Modify: build the gate `targets` in the heredoc with `canonical_ddl`. | Copy of the selection. | REQ-002 / AC-1 | `targets = {` mapping of three builders in the pre-flight heredoc (checked in Step 3) | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `tests/db/test_create_schema.py` | Modify: repoint `db.create_schema.build_*_schema_sql` patches to `db.schema_sql`, and add a `canonical_ddl` test. | The patched names leave `create_schema`. | REQ-001, REQ-004 / AC-3, AC-4 | Patch strings and `f"db.create_schema.{builder}"` (checked in Step 3) | itself | Verified |
| `tests/db/test_schema_validation_per_database.py` | Modify: repoint the two `db.create_schema.build_*` patches to `db.schema_sql`. | The patched names leave `create_schema`. | REQ-004 / AC-4 | `patch("db.create_schema.build_rag_schema_sql"` and the session one (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/store_protocols.py` | Source of `get_embedding_dims`; must not import `schema_sql`. | REQ-001 |
| `deploy/setup_services.sh` | Workflow-only site left unchanged. | REQ-002 |
| `scripts/agent/services/workflow_schema.py` | Workflow-only site left unchanged. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002): `rg -ln 'build_(rag|session|workflow)_schema_sql' scripts deploy` lists only `scripts/db/schema_sql.py`, `scripts/agent/services/workflow_schema.py` and `deploy/setup_services.sh`.
- `AC-2` (REQ-003): `rg -n 'db\.commit\(\)' scripts/db/create_schema.py` returns nothing.
- `AC-3` (REQ-001): `uv run pytest tests/db tests/deploy tests/shared/test_schema_fingerprint.py tests/mcp_servers/rag_pipeline` passes, with no change to a fingerprint or DDL assertion.
- `AC-4` (REQ-004): `rg -n 'db\.create_schema\.(build_|\{builder)' tests` returns nothing.

## Tests
- `REQ-001`: for each domain and both vector modes, `canonical_ddl` equals the builder output; an unknown domain raises `ValueError`.
- `REQ-002`-`REQ-004`: existing create, fingerprint, gate and probe tests; only patch targets change.

## Documentation Impact
N/A: `db_03` and `db_08` name the builders as the schema authority, which stays true.

## Assumptions
- `canonical_ddl` calls the builders through module globals, so a patch of `db.schema_sql.build_*` still controls what `create_schema` executes.
- `tests/deploy` and `tools/check_db_separation.py` call builders directly and need no change.
- Overlap judgment: the dbref004 and dbref006 Plans also target `recovery_drill.py` and `init_db.sh`; sequencing dependency, they rename helpers and move the pass rule without touching DDL selection.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | Medium | 5 | High (97% single author) | not applicable (rsynced) |
| `scripts/db/create_schema.py` | Modify | Medium | 2 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/recovery_drill.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/session_consistency.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/rag_consistency_queries.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `deploy/init_db.sh` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `tests/db/test_create_schema.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_schema_validation_per_database.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (new public function, more than 3 files). Consumers of the three builders (`rg`, checked in Step 3): the seven `scripts/` and `deploy/` sites above are target rows; `agent/services/workflow_schema.py` and `deploy/setup_services.sh` are reference rows; `tools/check_db_separation.py` and direct builder calls in tests are not affected.

- Architecture: `schema_sql -> store_protocols -> shared`; no cycle.
- Persisted schema (`rules/persisted-schema-change.md`): no DDL text, version or migration changes, so fingerprints and existing databases are unaffected.
- Shared sequence: `_create(db_config, target, ddl, label)` opens with `write_mode=True`, runs `_refuse_existing_drift`, then `_execute_schema_ddl`; each public function keeps its own success log line.
- Deploy: `init_db.sh` imports from the rsynced `scripts/`; ship both from one commit.

## Implementation steps
1. **Phase 1: Add the selector**
   - [ ] Add `canonical_ddl` to `scripts/db/schema_sql.py` (REQ-001).
2. **Phase 2: Replace the sites**
   - [ ] Change `scripts/db/create_schema.py` (REQ-002, REQ-003).
   - [ ] Change `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py` and `scripts/db/rag_consistency_queries.py` (REQ-002).
   - [ ] Change `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` and `deploy/init_db.sh` (REQ-002).
3. **Phase 3: Update tests**
   - [ ] Update `tests/db/test_create_schema.py` and `tests/db/test_schema_validation_per_database.py` (REQ-004, REQ-001).
4. **Phase 4: Verification**
   - [ ] Run the Validation plan, including `bash -n deploy/init_db.sh`, for `scripts/db/schema_sql.py` (REQ-001, REQ-002).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `deploy/init_db.sh` after commit and push; deploying is the user's decision.

### Release units
**Unit**: selector-and-patches | **Phases**: 2, 3 | **Reason**: create_schema tests patch names that leave the module

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Repository | Static | `rg -ln 'build_(rag\|session\|workflow)_schema_sql' scripts deploy` | Three files | Lists more files (the sites to change) |
| `tests/` | Unit | `uv run pytest tests/db tests/deploy tests/shared/test_schema_fingerprint.py tests/mcp_servers/rag_pipeline -q` | Pass | 1120 passed |
| `scripts/db/` | Static | `uv run python tools/check_db_separation.py` | No violations | No violations found |
| `deploy/init_db.sh` | Static | `bash -n deploy/init_db.sh` | Exit 0 | Exit 0 |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A DDL string changes and existing databases are refused. → **Mitigation**: `canonical_ddl` only calls the builders; fingerprint tests run unchanged and the new test compares outputs.
- **Risk**: A test keeps patching a name that is no longer used and silently runs the real DDL. → **Mitigation**: `patch` on a missing attribute raises; AC-4 searches.
- **Risk**: The `init_db.sh` gate is not covered by lint. → **Mitigation**: `tests/deploy` runs the gate, plus `bash -n`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add canonical_ddl | Completed | — | 20261223-165357 |  |
| 2 | Use it everywhere | Completed | — | 20261223-165357 |  |
| 3 | Repoint patches | Completed | — | 20261223-165357 |  |
| 4 | Run the checks | Completed | — | 20261223-165357 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163832_01_scripts_db_schema_sql.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-163832_02_scripts_db_create_schema.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163832_03_scripts_db_recovery_drill.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163832_04_scripts_db_session_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163832_05_scripts_db_rag_consistency_queries.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163832_06_scripts_mcp_servers_rag_pipeline_rag_pipeline_health_probe.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163832_07_deploy_init_db.sh.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-163832_08_tests_db_test_create_schema.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004406_dbref007_canonical-ddl-selection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022912
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/db/create_schema.py`, `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py`, `scripts/db/rag_consistency_queries.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `deploy/init_db.sh`, `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/db/schema_sql.py` | 1, 4 | AC-3 | `tests/db/test_create_schema.py` | Explicit in issue |
| REQ-002 | Issue Required Changes, Constraints | `scripts/db/create_schema.py` | 2 | AC-1, AC-2 | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes, Background | `scripts/db/create_schema.py` | 2 | AC-1, AC-2 | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `scripts/db/recovery_drill.py` | 2 | AC-1 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `scripts/db/session_consistency.py` | 2 | AC-1 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `scripts/db/rag_consistency_queries.py` | 2 | AC-1 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | 2 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `deploy/init_db.sh` | 2, 4 | AC-1 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `tests/db/test_create_schema.py` | 3 | AC-3, AC-4 | `tests/db/test_create_schema.py` | Explicit in issue |
| REQ-004 | Issue Required Changes | `tests/db/test_create_schema.py` | 3 | AC-3, AC-4 | `tests/db/test_create_schema.py` | Explicit in issue |
| REQ-004 | Issue Required Changes | `tests/db/test_schema_validation_per_database.py` | 3 | AC-4 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163832 -->

## Goal

Align this document with the canonical model defined by the plan's inventory row: state its own responsibility, remove the duplicated per-store inventory and the duplicated identity-stamp value, correct the stale `PRAGMA user_version` claim, and qualify its count statement (`REQ-001` single maintained inventory, `REQ-003` per-document responsibility statement, `REQ-004` duplicates reduced to links, `REQ-005` scoped counts, `REQ-006` role term for `mcp_dedup.sqlite`, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the overview section that carries the per-store inventory detail and the two derived/disposable stores paragraph.

## Assumptions

- Step 3a verification (2026-12-01): the statement at line 36 that the identity stamp carries `PRAGMA user_version = 1` contradicts `scripts/shared/mcp_dedup_schema.py` (`_USER_VERSION = 2`) and contradicts `docs/41_db/db_08_active_databases.md` line 72. Removing the restatement is the fix, because `REQ-004` keeps the value in one place.
- `scripts/db/create_schema.py` validates by shared fingerprint and reads no `user_version`; the Plan's claim about that is confirmed, so no code change is implied here.
- The role term for `mcp_dedup.sqlite` stays ADR-008's term (plan decision D2); the sentence is qualified with the operational-status and evidence attributes.

## Design decisions

- The responsibility statement names this document's own concern only: the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior.
- The count sentence keeps the scoped term `platform database` defined by `docs/41_db/db_08_active_databases.md` instead of restating the store list.

## Alternatives considered

N/A: docs-only single-file change; keeping the duplicated inventory would reproduce the drift the Plan reports.

## Implementation
### Target file
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior.
2. Replace the per-store inventory detail at line 34 (the store list with purposes) with a link to `docs/41_db/db_08_active_databases.md`, and qualify the count statement with the scoped term.
3. Remove the identity-stamp value from line 36, leaving the link to the canonical inventory for the value, and qualify the `mcp_dedup.sqlite` description with the operational-status and reconciliation-evidence attributes.
4. Keep the separation rationale sentence (access patterns and WAL contention), which is this document's own concern.

### Method

- Documentation-only change; no code, schema, or configuration reference is removed, so `tools/check_docs_consistency.py --domain db` continues to cross-check the same config keys.
- The import-boundary paragraph and the schema-validation paragraph are not edited; `tools/check_db_separation.py` must still pass.

### Details

- Config-key names (`rag_db_path`, `session_db_path`, `workflow_db_path`, `db_path`) remain in place where this document states them; only the inventory purposes are delegated.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit line 36 stated the identity stamp as
  `PRAGMA user_version = 1`, which contradicts `scripts/shared/mcp_dedup_schema.py` (`_USER_VERSION = 2`) and
  contradicted `docs/41_db/db_08_active_databases.md`; the restatement was removed and the value is now stated only
  in `db_08`, so the completion criterion for the stale claim is met for documentation. Assumption confirmed:
  `scripts/db/create_schema.py` contains no `user_version` reference (it validates by the shared fingerprint), so no
  code change is implied.
- Recorded, not a finding of this cycle: `PRAGMA user_version = 1` still occurs at
  `tests/shared/test_mcp_dedup_identity.py:227` and `:248`, where the test sets a legacy stamp to drive the
  `schema_mismatch` refusal. Those are fixture statements, not documentation claims, and are outside this row's scope.
- Role term: `mcp_dedup.sqlite` keeps ADR-008's term `disposable cache` (Plan decision D2) and is qualified with the
  operational-state (owner leases) and reconciliation-evidence (`call_attempt_history`) attributes that `db_08` and
  `db_09` record, with its archive-only nature stated so the term is not read as rebuildable data.
- Count statements in this document now name their scope: the four-platform-database statement is qualified by the
  term `platform database` as `db_08` defines it, and the two-store statement names its scope as the stores outside
  those platform databases. The store list with purposes was replaced by the link to `db_08`; the separation
  rationale (access patterns and WAL contention), the path-key facts, and the import-boundary and schema-validation
  paragraphs were not edited.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 9906 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_canonical_document_prose.py`, `check_db_separation.py`, `check_metadata_field_policy.py`,
  `check_docs_quality.py`, `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`,
  `run_validation_gates.py`, and `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports
  one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its
  scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/db/test_schema_validation_per_database.py` passes unchanged (33 passed); no test file was added.
- Front matter `related:` is unchanged: it does not list `db_08` and the structure checker reports no finding for the
  links added by this cycle, which resolve.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | `PRAGMA user_version = 1` | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 36 | Removed; the value is stated once in `db_08` |
  | per-store inventory detail (store list with purposes) | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 34 | Replaced with the link to `db_08` |
  | count statement | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 34, 36 | Qualified with the scoped term `platform database` |
  | `disposable cache` | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 36 | Qualified with the operational-status and reconciliation-evidence attributes |
  | responsibility statement | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 24 | Added in `## 1. Purpose`, naming this document's own concern only |

## Compatibility considerations

N/A: no test asserts this document's wording; `tests/db/test_schema_validation_per_database.py` is run unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_01_architecture_and_schema-overview-and-config.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.
- `uv run pytest tests/db/test_schema_validation_per_database.py` — pass unchanged.

## Completion criteria

- The document carries its own responsibility statement and reaches the shared facts by link (`AC-003`).
- No five-attribute detail and no identity-stamp value remains in this document (`AC-004`, `AC-006`).
- Its count statement names its scope (`AC-005`), and the `mcp_dedup.sqlite` description carries the status and evidence qualification (`AC-006`).
- The stale `PRAGMA user_version = 1` claim no longer appears in the repository.

## Out of Scope

- Editing `docs/40_shared/shared_02_03_types_and_protocols-reference.md` line 19, which the Plan records as an implementation-time decision; any code change; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-093135 | 20261202-093135 | responsibility statement added in Purpose, the store list with purposes replaced by the link to db_08, the stale identity-stamp value removed, the count statement scoped, and the disposable-cache description qualified; the separation rationale and import-boundary paragraphs are unchanged |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-093135 | 20261202-093135 | named checkers pass at 9906 bytes within the default ceiling; the two remaining user_version = 1 occurrences are fixture statements in tests/shared/test_mcp_dedup_identity.py, not documentation claims; test_schema_validation_per_database.py passes unchanged (33 passed); coverage gate N/A |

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
- **Requirement ID**: `REQ-001` (single maintained inventory), `REQ-003` (responsibility statement), `REQ-004` (duplicate detail reduced to links), `REQ-005` (scoped counts), `REQ-006` (role term), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

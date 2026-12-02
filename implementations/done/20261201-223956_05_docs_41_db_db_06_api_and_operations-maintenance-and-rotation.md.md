## Goal

State this document's canonical responsibility for maintenance and rotation, qualify its database-count statement, and correct the `rotate_all_dbs()` coverage wording so it matches `scripts/db/rotation.py` (`REQ-003` responsibility statement, `REQ-005` scoped counts, `REQ-008` rotation coverage, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit section 7 (`DB Rotation`), line 38, and the count wording around it.

## Assumptions

- Step 3a verification (2026-12-01): `scripts/db/rotation.py::rotate_all_dbs()` archives rag, session, and workflow only; `eventbus.sqlite` is archived by `python -m eventbus.db_tools rotate`, which is outside `rotation.py`. The sentence also attributes per-database rotation to eventbus, so the correction covers the whole line, not only the "all four databases" clause.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 11 step 1 states the same split, so the corrected wording matches that document instead of contradicting it.

## Design decisions

- The corrected sentence states the code scope explicitly: the three DB-layer stores that `scripts/db/rotation.py` archives, and the EventBus store rotated by its own tool.
- The scope term for the count is the one defined in `docs/41_db/db_08_active_databases.md`; this document reaches the inventory by link rather than restating it.

## Alternatives considered

N/A: docs-only single-line change; the alternative reading (all six stores rotated by `rotate_all_dbs()`) is contradicted by the code.

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for maintenance and rotation operations.
2. Correct line 38: state which databases `rotate_all_dbs()` archives, name the EventBus tool that archives `eventbus.sqlite`, and remove the claim that per-database rotation covers eventbus.
3. Qualify the count statement with the scoped term defined by `docs/41_db/db_08_active_databases.md` and add the link to it.

### Method

- Documentation-only change; no rotation behavior, archive path, or configuration key is changed, so `tests/db/test_db_maintenance.py` must pass unchanged.
- `DbMaintenanceConfig`, `CorruptArchiveRetentionConfig`, and the archive-directory fallback sentences are not edited.

### Details

- The ADR-008 citation on that line stays; only the coverage claim changes.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit line 38 attributed per-database rotation to
  session, workflow, and eventbus and stated `rotate_all_dbs()` covers all four databases, while
  `scripts/db/rotation.py::rotate_all_dbs()` archives rag, session, and workflow only (its docstring names those three)
  and the module has no per-database rotate function for eventbus. Positions recorded at procedure generation are
  pre-change positions; they are replaced by this cycle.
- Assumptions confirmed: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` sections 11 and 12 state the
  same split (`rotate_all_dbs()` for rag, session, workflow; the EventBus-owned tool for `eventbus.sqlite`), so the
  corrected wording agrees with that document rather than contradicting it. The ADR-008 citation was kept on the line.
- The corrected sentence names the scope explicitly as three of the four platform databases in the scope `db_08`
  defines, which satisfies `AC-005` without restating the inventory; the link to `db_08` is the internal link the
  internal-link check resolves.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 11891 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_canonical_document_prose.py`, `check_db_separation.py`, `check_metadata_field_policy.py`,
  `check_docs_quality.py`, `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`,
  `run_validation_gates.py`, and `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports
  one warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its
  scope. Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/db/test_db_maintenance.py` passes unchanged (123 passed); no test file was added and no rotation, archive,
  or configuration code was changed. `DbMaintenanceConfig`, `CorruptArchiveRetentionConfig`, and the
  archive-directory fallback sentences were not edited.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | per-database rotation coverage | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 38 | Corrected: per-database rotation covers `session.sqlite` and `workflow.sqlite`; `eventbus.sqlite` is archived by `python -m eventbus.db_tools rotate` |
  | `all four databases` | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 38 | Replaced by the code scope (rag, session, workflow) with the count statement scoped as `db_08` defines `platform database` |
  | responsibility statement | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 38 (section 7 head) | Added at the head of section 7, naming this document's own concern only, with the link to `db_08` |
  | ADR-008 citation | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 38 | Kept unchanged |

## Compatibility considerations

N/A: the wording describes behavior that the existing test asserts; no assertion depends on the removed wording.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/db/test_db_maintenance.py` — pass unchanged; the corrected wording matches what it asserts.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The maintenance statement matches `scripts/db/rotation.py` (`AC-008`).
- The document carries its responsibility statement and reaches the inventory by link (`AC-003`).
- Its count statement names its scope (`AC-005`).

## Out of Scope

- Any rotation, maintenance, or configuration code change; `DbMaintenanceService` and `RagMaintenanceService`, which this document does not document and which `dbdocs002` keeps in the Agent document; new tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-093750 | 20261202-093750 | responsibility statement at the head of section 7, line 38 corrected to rotate_all_dbs() code scope with the EventBus tool named, per-database rotation scoped to session and workflow, count statement scoped as db_08 defines platform database, ADR-008 citation kept |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-093750 | 20261202-093750 | named checkers pass at 11891 bytes within the default ceiling; the one content-policy warning is in a file outside this row's scope; test_db_maintenance.py passes unchanged (123 passed); wording agrees with db_07 section 11; coverage gate N/A |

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
- **Requirement ID**: `REQ-003` (responsibility statement), `REQ-005` (scoped counts), `REQ-008` (rotation coverage matches `scripts/db/rotation.py`), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

## Goal
- Make `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` describe the remaining `db` surface, dropping the deleted `store_impl` module (REQ-003).

## Scope
**Release unit**: Documentation and decision record

- In scope: the module list sentence at `:30` (section 3) and the Import Boundaries sentence at `:38`.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 8.
- `docs/00_index.md` task-scope mapping: the `41_db` task row for db architecture/overview applies to this change per the Plan's Documentation Impact (the row covers `db_01`).

## Assumptions
- The `store_impl` module is deleted by Plan row 1 before this document is written; the text describes the post-deletion state.
- After Plan row 3, `db.store_protocols` holds only the embedding helpers, so the "import contracts from `db.store_protocols`" wording at `:38` no longer holds either; `:38` is reworded to helpers only (the storage contract's live owner is `scripts/rag/ingestion/`, per Plan Design).

## Design decisions
- Reword in place rather than deleting the sentences, so `db_01` still documents the module split and the no-facade rule (`db_04` section 1a).
- State the remaining surface as helpers from `db.store_protocols`; do not name a replacement implementation module.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Procedure
- At `:30`, drop `store_impl` from the module list so the sentence lists `helper.py`, `create_schema.py`, `store_protocols.py` (embedding helpers), and `maintenance.py`; state that the documents/chunks storage path lives in `scripts/rag/ingestion/` only if the sentence still needs a storage clause after the drop.
- At `:38`, drop "and SQLite implementations from `db.store_impl`" and reword the remaining clause to helpers from `db.store_protocols`; keep the rule that there is no `db.store` re-export module and must not be added.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- No tests pin these sentences; prose claim verified by `tools/check_docs_consistency.py --domain db` (Plan row 8 Related Tests).

## Compatibility considerations
- N/A: prose only.

## Security considerations
- N/A: prose only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` — no issues (AC-003).
- `uv run python tools/check_docs_structure.py` — Pass.
- `uv run python tools/check_docs_quality.py` — Pass.
- `uv run python tools/check_docs_content_policy.py --strict` — Pass.
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- `db_01` contains no reference to `db.store_impl` and its import-boundary sentence matches the remaining surface, consistent with `db_04` and `db_05` (AC-003).

## Out of Scope
- `db_04` section 1a (Plan row 9), `db_05` sections 3 and 4 (Plan row 10); archived ADR bodies and archived records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: docs/41_db/db_01 (:30 module list reworded to embedding helpers, storage clause states the path lives in scripts/rag/ingestion/; :38 reworded to helpers from db.store_protocols, no-db.store rule kept). Implemented after Plan rows 1 and 3 per the procedure assumption (post-deletion state) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | check_docs_consistency --domain db, check_docs_structure, check_docs_quality, check_docs_content_policy --strict Pass; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-003` (import-rule text matches the remaining surface)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

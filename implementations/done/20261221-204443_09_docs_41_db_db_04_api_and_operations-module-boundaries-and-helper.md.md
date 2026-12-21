## Goal
- Align `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` section 1a with the remaining `db` store surface (REQ-003).

## Scope
**Release unit**: Documentation and decision record

- In scope: the section 1a paragraph at `:25` (split description and the `**Rule:**` sentence) and the add-a-store guidance at `:29`.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 9.
- `docs/00_index.md` task-scope mapping: the `41_db` task row at `docs/00_index.md:124` maps `db_04`, so this change is on the mapped task scope.

## Assumptions
- The `store_impl` module and the two protocol bodies are deleted by Plan rows 1 and 3 before this document is written; the rule survives only for the remaining helpers.
- After Plan row 3, `db.store_protocols` holds only the embedding helpers, so "import contracts from `db.store_protocols`" no longer holds; the section is reworded to helpers only.
- The storage-contract ownership statement reflects the Plan's Design boundary: the live documents/chunks contract has one owner, `scripts/rag/ingestion/` (`document_manager.py` plus `transaction_commit.py`).

## Design decisions
- Reword the `**Rule:**` sentence to helpers from `db.store_protocols`; keep the deleted-facade rule (no `db/store.py` re-export, must not be reintroduced).
- In the add-a-store guidance, replace the "add a Protocol and implement it in `db/store_impl.py`" route with the remaining surface: the documents/chunks storage path stays in `scripts/rag/ingestion/`; add embedding helpers to `db/store_protocols.py` only, without recreating a protocol/implementation pair.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

### Procedure
- At `:25`, drop the "`db/store_impl.py` provides the concrete SQLite implementations — import implementations from here" clause; reword the first clause so `db/store_protocols.py` is described as holding the embedding helpers; reword the `**Rule:**` sentence to helpers from `db.store_protocols` and drop the implementation half of the rule; keep the no-facade rule sentence unchanged.
- At `:29`, drop the `db/store_impl.py` implementation route and state the remaining surface per the Design decision above.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- No tests pin these sentences; prose claim verified by `tools/check_docs_consistency.py --domain db` (Plan row 9 Related Tests).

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
- `db_04` section 1a states one import rule (helpers from `db.store_protocols`), keeps the no-facade rule, and names no deleted module (AC-003).

## Out of Scope
- `db_01` (Plan row 8) and `db_05` (Plan row 10); the `shared/vector_validation` delegation paragraph inside `:25` stays as written.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: docs/41_db/db_04 (:25 split description and **Rule:** reworded to helpers only; shared/vector_validation delegation paragraph kept as written; no-facade rule sentence unchanged; :29 add-a-store guidance replaced with the remaining surface per the Design decision). Implemented after Plan rows 1 and 3 |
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
- **Related target files**: `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

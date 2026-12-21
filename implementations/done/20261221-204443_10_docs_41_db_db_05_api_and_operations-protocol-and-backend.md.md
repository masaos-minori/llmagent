## Goal
- Make `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` document only the remaining `db.store_protocols` surface (REQ-003).

## Scope
**Release unit**: Documentation and decision record

- In scope: the protocol-section sentences at `:22` and the backend-section sentence at `:28`; plus the `All protocols are @runtime_checkable` clause at `:20`, which becomes false once the protocol bodies are removed (not cited by the Plan; flagged at procedure generation 2026-12-21 as part of the same paragraph's claim set).
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 10.
- `docs/00_index.md` task-scope mapping: no task row maps `41_db/db_05*` at HEAD (corrected in the Plan at verification 2026-12-21); the change is on this Plan's own task scope, so no index row is touched.

## Assumptions
- The protocol bodies and the implementation module are deleted by Plan rows 3 and 1 before this document is written; section 3 keeps only the embedding-helpers content and section 4 keeps only the memory-store sentences.
- The `SQLiteMemoryDeleteStore`/`MemoryDeleteStore`/`prune_old_memories()` sentences inside `:28` stay untouched: they are the Plan's UNK-02 out-of-scope finding (no such symbols exist in `scripts/`; a separate docs-drift issue is recommended).
- The `QWEN3_EMBEDDING_DIMS` constant claim at `:20` stays true after row 3 (the constant at `scripts/db/store_protocols.py:24` is used by the helpers).

## Design decisions
- Drop the two protocol coverage paragraphs' claims about the deleted classes and the manual-sync sentence inside `:22`; keep the helper paragraph `:20` with its error-type claims, only removing the `@runtime_checkable` clause that no longer applies.
- In `:28`, delete only the first sentence (the deleted classes' implementation claim); the remaining memory-store sentences are left as recorded in UNK-02, so no new claim is invented for them.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

### Procedure
- At `:20`, remove the opening clause "All protocols are `@runtime_checkable`." and start the sentence with the embedding-helpers claim; keep the dimension-constant and error-type claims.
- At `:22`, remove the `VectorStore`/`DocumentStore` coverage claims and the `chunk_insert` manual-sync sentence; keep nothing from the paragraph about the deleted classes. If the paragraph becomes empty, delete it and reword the section 3 heading to the remaining helper content only.
- At `:28`, delete the first sentence ("`SQLiteVectorStore` and `SQLiteDocumentStore` implement the protocols above..."); keep the `SQLiteMemoryDeleteStore` sentences as written (UNK-02, out of scope) and the `Method signatures` reference only if it still names a live surface after the deletion.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- No tests pin these sentences; prose claim verified by `tools/check_docs_consistency.py --domain db` (Plan row 10 Related Tests).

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
- `db_05` sections 3 and 4 name no deleted class, contain no manual-sync instruction, and agree with `db_01` and `db_04`; the docs checkers report no issues (AC-003).

## Out of Scope
- The UNK-02 `MemoryDeleteStore` claim inside `:28`; `db_01` (Plan row 8), `db_04` (Plan row 9); the code deletions themselves (Plan rows 1, 3, 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: docs/41_db/db_05 (:20 @runtime_checkable clause removed, helper claims kept; :22 paragraph about the deleted classes fully removed and section 3 heading reworded to '## 3. Storage Layer Helpers (`db.store_protocols`)'; :28 first sentence deleted, UNK-02 MemoryDeleteStore sentences kept as written, the Method signatures reference removed with the paragraph). Implemented after Plan rows 1 and 3 |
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
- **Requirement ID**: `REQ-003` (protocol/backend text matches the remaining surface)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

## Goal
- Create `tests/rag/test_removed_rag_names.py` carrying one `hasattr` reintroduction guard per affected module, each function added in the same commit as the deletion it guards (REQ-008).

## Scope
**Release unit**: dead result-DTO removal

## Assumptions
- The file is created in the Plan Phase 2 commit with `test_dead_result_dtos_not_reintroduced`, and the remaining four functions are appended in the Phase 3, 4, 5, and 6 commits respectively (REQ-008: "Add each function in the same commit as the deletion it guards"), so this document spans release units 1-3 while its creation belongs to unit 1 (Plan Release units).
- Verified at HEAD 146f02001: `tests/agent/test_rag_get_cfg.py:161-165` is the `hasattr` guard form (import the module, assert `not hasattr`), `tests/audit_store/test_removed_audit_names.py:1-11` is the module-docstring-records-the-removal precedent, and `ls tests/rag` shows no `test_removed_*` file today. All match the Plan's recorded evidence exactly.
- The five function names are fixed by the Plan's Tests section: `test_dead_result_dtos_not_reintroduced`, `test_dead_data_dtos_not_reintroduced`, `test_dead_pipeline_type_not_reintroduced`, `test_dead_enums_not_reintroduced`, `test_dead_exception_classes_not_reintroduced`.
- Overlap judgment (textual mention, not a shared file): the piprev005 and piprev006 Plans mention this file only in exclusion rules - their REQ-006 lines forbid adding their names here because this module is a frozen target row of this Plan; piprev005 creates its own `tests/rag/test_removed_repository_api.py` and piprev006 creates its own `tests/rag/test_removed_utils_names.py`, so no later Plan appends to this module.
- `tools/check_compat_shims.py:341-345,359` show why a `_REMOVED_NAME_PATTERNS` registration is not used: its entries are bare name regexes with no owning-file context, so `ChunkRecord` would flag any page documenting the mdq type (Plan Design decision 3).

## Design decisions
- One file, one function per module, `pytestmark = pytest.mark.contract` with the REQ citation (Plan Design decision 3 and REQ-008): a failure names the module, satisfying the Issue's "one guard test per affected module rather than one global test".
- The module docstring names the Plan, the REQs, and the removed names (REQ-008, following `tests/audit_store/test_removed_audit_names.py:1-11`), because the docs pages carry no removal notes (Plan Design decision 4).

## Alternatives considered
- Registering the 14 names in `_REMOVED_NAME_PATTERNS` - rejected by the Plan: bare regexes without owning-file context collide on the mdq homonym.
- A regex scan over `scripts/` like the audit-store precedent - rejected by the Plan: it collides on the same homonym; `hasattr` assertions test the module surface instead of text.

## Implementation
### Target file
`tests/rag/test_removed_rag_names.py` (new)

### Procedure
1. Create the file in the Plan Phase 2 commit with the module docstring (Plan name, REQ list, removed-name list), `pytestmark = pytest.mark.contract`, and `test_dead_result_dtos_not_reintroduced` asserting `not hasattr` for the five result DTOs against `rag.models_result` (REQ-002, REQ-008).
2. Append `test_dead_data_dtos_not_reintroduced` in the Phase 3 commit (`rag.models_data`: `EmbeddingResponse`, `ChunkRecord`), `test_dead_pipeline_type_not_reintroduced` in Phase 4 (`rag.types`: `RagQuery`), `test_dead_enums_not_reintroduced` in Phase 5 (`rag.enums`: the three enums), and `test_dead_exception_classes_not_reintroduced` in Phase 6 (`rag.exceptions`: the three classes) (REQ-003 to REQ-008).
3. Keep `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py:11-20` untouched - it guards a different module and is the only existing test text naming a deleted name (AC-4).

### Method
- Each function imports its module directly (`from rag import models_result` style) and asserts absence per name, following the `test_rag_get_cfg.py:161-165` form.

### Details
- The docstring must not use change-history phrasing beyond recording the removal itself - the precedent file's docstring shape is the model (Plan Design decision 4; `check_docs_quality.py` rules apply to `docs/`, not tests, but the convention keeps the record in one place).
- If a future rag symbol manifest (UNK-02) lands, this module remains as the module-level assertion the agent and memory domains already pair with their manifests (Plan Risk 6 mitigation).

## Compatibility considerations
- No existing test reads `rag.types.__all__` and no gate names these 14 names today, so this is new enforcement, not relocation (Plan Design decision 3 compatibility impact).
- The `contract` marker places the guards in the contract-test slice the full gate run selects (REQ-008; AC-7).

## Security considerations
- N/A: assertion-only module; it enforces that removed vocabulary cannot return silently (Plan Goal).

## Rollback considerations
- One file, deletable as a unit (Plan Design decision 3 reversibility); each function is edited in the same commit as the deletion or restore it tracks.

## Validation plan
- `uv run pytest tests/rag/test_removed_rag_names.py -q`: five guards pass, each naming its module (Plan Validation plan; AC-4).
- `rg -n "search|ChunkRecord" tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` diff check: the file is unchanged (AC-4).
- Full gate: `uv run python tools/run_validation_gates.py --full` stays green with the new contract tests included (AC-7).
- Executed 2026-12-16: the file was created in commit 140ae54f7 with `test_dead_result_dtos_not_reintroduced`, and the four later functions were appended in the commits that performed their deletions - a5f303ad5 (data DTOs), a3fc47e42 (`RagQuery`), ea58baa8f (enums), 93bd97228 (exception classes) - so AC-4's same-commit rule holds for all five. Full-suite gate: 19794 passed, 1 skipped, 0 failed; `tools/compare_test_baseline.py` reported 0 known failures; the cited-ADR run passed all 137 tests.

## Completion criteria
- The file exists with five contract-marked guard functions, each asserting absence of exactly the names its module lost, each landed in the commit that performed the deletion, and `test_mcp_rag_pipeline.py` untouched (REQ-008; AC-4).

## Out of Scope
- The deletions themselves (seq 01-06), the guards for the piprev005 and piprev006 names (their own Plans create separate guard modules), `_REMOVED_NAME_PATTERNS` registration (Plan Out-of-Scope), and creating a rag symbol manifest (Plan UNK-02: rejected for this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the docstring, contract marker, and the result-DTO guard in the Phase 2 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; created with seq 01 |
| 2 | Append the data-DTO guard in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; lands with seq 02/03 |
| 3 | Append the pipeline-type guard in the Phase 4 commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; lands with seq 04 |
| 4 | Append the enum guard in the Phase 5 commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; lands with seq 05 |
| 5 | Append the exception guard in the Phase 6 commit (Plan Phase 6) | Completed | 2026-12-16 | 2026-12-16 | REQ-008; lands with seq 06/09 |
| 6 | Run the guard suite and confirm the AC-4 untouched file (Plan Phase 9) | Completed | 2026-12-16 | 2026-12-16 | AC-4, AC-7 |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `tests/rag/test_removed_rag_names.py`

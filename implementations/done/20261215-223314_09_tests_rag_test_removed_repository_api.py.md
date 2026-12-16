## Goal
- Create `tests/rag/test_removed_repository_api.py`, the reintroduction guard that asserts the three deleted names are absent from the `rag.repository` module object while the `RagRepository` methods stay present, each assertion added in the commit that performs the deletion it guards (REQ-006).

## Scope
**Release unit**: unconsumed retrieval delegates

## Assumptions
- Style templates verified at HEAD 146f02001: `tests/agent/test_rag_get_cfg.py:161-165` is the `hasattr` assertion form and `tests/audit_store/test_removed_audit_names.py:1-11` is the module-docstring-records-the-removal convention (Plan REQ-006). `tests/rag/test_removed_rag_names.py` does not exist yet at HEAD - the Frozen piprev004 Plan creates it - and this Plan's REQ-006 forbids adding these three names there or to `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py`.
- The guard must target the module object: `assert not hasattr(rag.repository, "vector_search")` while `assert hasattr(RagRepository, "vector_search")` and `assert hasattr(RagRepository, "fts_search")` stay intact (REQ-006; AC-5). This is what distinguishes the guard from a naive "name gone everywhere" check.
- `pytestmark = pytest.mark.contract` marks the file as a contract test so `tools/check_contract_drift.py` sees it (AC-5; Plan Validation plan runs `check_contract_drift.py` at Phase 7).
- The single test function `test_removed_repository_names_not_reintroduced` (new) carries the assertions for whichever names have been deleted; it grows across the three deletion commits (Plan Phases 3-5).

## Design decisions
- One module, one test function, three module-object assertions - the Plan fixes this shape (REQ-006: "one `hasattr` guard for the three deleted module-level names"); the module-object targeting is the Plan's boundary between the deleted entry points and the kept class API.
- Growing the file across commits instead of writing it all at once in Phase 3 - chosen because each assertion must land in the same commit as its deletion so no intermediate commit carries an assertion for a still-present name (Plan REQ-006 landing rule).

## Alternatives considered
- Adding the names to `tests/rag/test_removed_rag_names.py` (piprev004's guard) or to `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py` - both explicitly forbidden by REQ-006; piprev004's REQ-006 mirrors the exclusion in the other direction.
- Asserting on the class instead of the module - rejected by REQ-006: the finding is the unconsumed module-level entry points, and the class methods must survive (REQ-008).

## Implementation
### Target file
`tests/rag/test_removed_repository_api.py` (new)

### Procedure
1. In the Plan Phase 3 commit, create the file with the module docstring naming this Plan and REQ-003/REQ-006 (removal-records convention), `pytestmark = pytest.mark.contract`, imports `rag.repository` and `from rag.repository import RagRepository`, and the `not hasattr(rag.repository, "vector_search")` assertion (Plan Phase 3).
2. In the Plan Phase 4 commit, add the `not hasattr(rag.repository, "fts_search")` assertion to the same test function (Plan Phase 4).
3. In the Plan Phase 5 commit, add the `not hasattr(rag.repository, "fetch_full_document")` assertion (Plan Phase 5).
4. Keep the `hasattr(RagRepository, "vector_search")` and `hasattr(RagRepository, "fts_search")` assertions present from creation, so every intermediate commit already pins the kept methods (AC-5; REQ-008).

### Method
- Plain `hasattr`/`not hasattr` assertions on the imported module object and class, matching the `test_rag_get_cfg.py:161-165` form; no fixtures or database needed because the guard inspects declarations, not behavior.

### Details
- The docstring records each removal in the past tense per the `test_removed_audit_names.py` convention but adds no annotation to any live documentation page (Plan `docs/00_governance/governance_04_documentation-checks.md:42-43` row: the `history_phrasing_in_active_doc` rule applies to docs pages, not test docstrings).

## Compatibility considerations
- The file must not import any deleted name and adds no `rag.repository` production coupling - it is a test-tree-only module (REQ-006).
- `tools/check_compat_shims.py` is not edited: `_REMOVED_NAME_PATTERNS` stays as piprev004 and earlier Plans left it (REQ-006).

## Security considerations
- N/A: the guard is a regression assertion with no runtime path.

## Rollback considerations
- If a deletion is reverted, the matching assertion is removed in the same revert commit; the guard file itself stays as the enforcement record for the remaining names (Plan Risk 2 mitigation: "the guard is the explicit ask").

## Validation plan
- `uv run pytest tests/rag/test_removed_repository_api.py -q` passes after each of the three commits (AC-5).
- `rg -n "pytestmark" tests/rag/test_removed_repository_api.py` shows the contract marker (AC-5).
- `uv run python tools/check_contract_drift.py` reports no new violation at Plan Phase 7 (AC-7).
- `rg -n "vector_search|fts_search|fetch_full_document" tests/rag/test_removed_repository_api.py` shows the three module-object assertions plus the two kept-method assertions (AC-5).
- Executed 2026-12-16: created in e05c843c7 (Phase 3) with the `vector_search` assertion and both kept-method assertions, `fts_search` assertion added in bcff7a560, `fetch_full_document` assertion in 92843cfae - each assertion in its deletion commit per AC-5. ruff isort merged the `import rag.repository` line into one block with the `from rag.repository import RagRepository` line. The guard ran green inside every later suite run and `check_contract_drift.py` reported no drift at the final gate.

## Completion criteria
- The module exists with the contract marker, the three `not hasattr` module-object assertions (added commit-by-commit), the two kept-method assertions, a docstring naming the Plan and REQs, and its own pytest run passes (REQ-006; AC-5).

## Out of Scope
- The deletions themselves (seq 01), the `_REMOVED_NAME_PATTERNS` registry (untouched, REQ-006), `tests/rag/test_removed_rag_names.py` (piprev004's own guard file), and any `tools/` baseline edit (REQ-008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the guard file with the `vector_search` assertions in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-006 |
| 2 | Add the `fts_search` assertion in the Phase 4 commit (Plan Phase 4) | Completed | 2026-12-16 | 2026-12-16 | REQ-006 |
| 3 | Add the `fetch_full_document` assertion in the Phase 5 commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-006; lands with the owner-gated deletion |
| 4 | Run the guard suite and `check_contract_drift.py` (Plan Phases 3-5, 7) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `tests/rag/test_removed_repository_api.py`

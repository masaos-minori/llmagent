## Goal
- Create `tests/rag/test_removed_utils_names.py` as the contract-marked reintroduction guard for the six deleted `rag.utils` names, adding each guard function in the commit whose deletion it guards (REQ-006).

## Scope
**Release unit**: logging-key vocabulary removal

## Assumptions
- Verified at HEAD 146f02001: `ls tests/rag` contains no `test_removed_utils_names.py`; `rg -n "LOG_KEY" tools` returns no match, so no existing gate covers these names (Plan target-row evidence); the guard is therefore new enforcement, not a duplicate of an existing check.
- `tests/agent/test_rag_get_cfg.py:161-165` is the `hasattr` assertion form this module copies and `tests/audit_store/test_removed_audit_names.py:1-11` is the docstring convention for recording a removal in the guard itself (Plan Related-files rows).
- The row spans release units: `test_log_key_constants_removed` (new) and `test_live_utils_surface_present` (new) land in the Phase 2 constants commit (unit "logging-key vocabulary removal") and `test_cosine_sim_removed` (new) in the Phase 3 helper commit (unit "unconsumed vector helper removal").
- The textual ACs are scoped to `scripts` and `docs` rather than "scripts tests docs": a guard asserting a name is absent necessarily contains that name, so the guard's own mentions are the intended `rg -n "cosine_sim" tests` / `rg -n "LOG_KEY_" tests` matches (AC-1, AC-2; Plan Assumptions).

## Design decisions
- A new module instead of extending an existing one (Plan Design decision 3): `tests/rag/test_removed_rag_names.py` is a Frozen target row of the `piprev004` Plan and `tests/rag/test_rag_utils.py` is a Frozen target row of the `piprev002` Plan, so this Plan adds nothing to either and does not add the six names to `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py:359` (REQ-006).
- `hasattr` assertions on the module object rather than a text scan in the style of `tests/audit_store/test_removed_audit_names.py`: the deletion must be invisible to text scans running on done-plan files, and `hasattr` tests the fact that matters (Plan Design decision 3).
- `pytestmark = pytest.mark.contract` marks the module as contract enforcement, matching `tests/rag/test_removed_rag_names.py` created by the piprev004 Plan (REQ-005; AC-5).

## Alternatives considered
- Appending the six names to `tests/rag/test_removed_rag_names.py` - rejected: frozen target of the `piprev004` Plan (REQ-006).
- Adding assertions to `tests/rag/test_rag_utils.py` as the Issue suggests - rejected: frozen target of the `piprev002` Plan (REQ-006).
- Adding the names to `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py` - rejected by REQ-006: that list is kept to names with a verified external origin (`:341-345` `_HISTORICAL_CONTEXT_MARKERS` is deliberately minimal).

## Implementation
### Target file
`tests/rag/test_removed_utils_names.py` (new)

### Procedure
1. Plan Phase 2 commit (constants deletion): create the module with `pytestmark = pytest.mark.contract`, a module docstring naming this Plan and REQ-002 and REQ-006 and listing the removed names in the `tests/audit_store/test_removed_audit_names.py:1-11` style, `test_log_key_constants_removed` (new) asserting `not hasattr` on `rag.utils` for each of `LOG_KEY_URL`, `LOG_KEY_DOC_ID`, `LOG_KEY_CHUNK_ID`, `LOG_KEY_SOURCE_TYPE`, `LOG_KEY_STAGE_NAME`, and `test_live_utils_surface_present` (new) asserting `hasattr` for the nine live names (`sanitize_document`, `sanitize_field`, `sanitize_document_full`, `normalize_unicode`, `floats_to_blob`, `validate_url`, `MIN_TEXT_LENGTH_FOR_DETECTION`, `RAG_BLOCK_START`, `RAG_BLOCK_END`) (REQ-002, REQ-006; AC-1, AC-5).
2. Plan Phase 3 commit (helper deletion): add `test_cosine_sim_removed` (new) asserting `not hasattr(rag.utils, "cosine_sim")` in the same commit as the helper, suite, and documentation deletions (REQ-003, REQ-004, REQ-006; AC-2, AC-5).
3. Import the guarded module as `import rag.utils` and assert against the module object, so an `__all__` or re-export trick could not hide a reintroduction; add no `noqa` and no fixtures (REQ-006).

### Method
- Commit-by-commit growth: each guard function appears exactly when its deletion lands, so the guard never asserts the absence of a name that is still present in that commit (Plan Design decision 3; Plan Phase 2-3 checklists).

### Details
- The nine live-name assertions also protect REQ-007 against an over-broad edit of `scripts/rag/utils.py`: any accidental deletion of a kept helper fails this module (Plan Design decision 3, Compatibility impact).
- No `TestCosineSim`-style behavior tests in this module: it asserts absence and presence only (Plan Design decision 3).

## Compatibility considerations
- `uv run pytest tests/rag/test_removed_utils_names.py -q` must pass from the Phase 2 commit onward (AC-5), and the module is included in `uv run pytest tests/rag tests/rag/ingestion tests/agent/services -q` from Phase 5 (AC-7).
- `rg -n "LOG_KEY_" tests` and `rg -n "cosine_sim" tests` must match only this module (AC-1, AC-2).
- The module lives under `tests/rag/` and inherits the existing `contract` marker registration used by `tests/rag/test_removed_rag_names.py`; no new pytest configuration is added.

## Security considerations
- N/A: a presence/absence assertion module; it imports no production behavior beyond the guarded module object.

## Rollback considerations
- One file, deletable as a unit (Plan Design decision 3, Reversibility): reverting the Phase 2 or Phase 3 commits removes the guard functions that those commits added, and deleting the file alone restores no enforcement silently as long as the corresponding deletions are also reverted (seq 01, 02, 04, 05).

## Validation plan
- `uv run pytest tests/rag/test_removed_utils_names.py -q` passes: six names absent, nine live names present (AC-5).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` stays clean with the new module in the tree (REQ-001 baselines).
- `rg -n "LOG_KEY_" tests` and `rg -n "cosine_sim" tests` return only this file after the Phase 3 commit (AC-1, AC-2).
- Executed 2026-12-16: created in the Phase 2 commit with `test_log_key_constants_removed` and `test_live_utils_surface_present`; `test_cosine_sim_removed` added in Phase 3 commit deff26f6b - each function in its deletion commit per AC-5. ruff isort merged `import pytest` and `import rag.utils` into one block (same as the piprev005 guard). The module run passes 3 tests; `rg LOG_KEY_ tests` and `rg cosine_sim tests` match only this file after Phase 3; `tests/rag tests/rag/ingestion` 1066 after Phase 2 and `tests/rag` 1060 after Phase 3.

## Completion criteria
- The module exists with the `contract` marker, the Plan-naming docstring, `test_log_key_constants_removed` (new), `test_cosine_sim_removed` (new), and `test_live_utils_surface_present` (new), each added in the commit whose deletion it guards, its own run passes, and no other test file or `tools/` gate carries the six names (REQ-006; AC-1, AC-2, AC-5).

## Out of Scope
- The deletions themselves (seq 01, 02, 04, 05), `tests/rag/test_removed_rag_names.py` (`piprev004`), `tests/rag/test_rag_utils.py` (`piprev002`), `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py` (REQ-006 forbids touching it), and the structured-logging feature that would give the deleted keys observable value (out of the Plan's Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module in the Phase 2 commit with the constants guard and the live-surface assertions (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-006; Gated: plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md phase 4 - the module is created against the tree after test_rag_utils.py grows |
| 2 | Add `test_cosine_sim_removed` (new) in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-003, REQ-004, REQ-006; owner gate shared with seq 01 |
| 3 | Run the module and the regression suites; confirm the rg scoping (Plan Phases 2, 3, 4) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-2, AC-5 |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-004, REQ-006
- **Source issue**: issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-090628_piprev006_delete-dead-utils-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-230915
- **Related target files**: `tests/rag/test_removed_utils_names.py`

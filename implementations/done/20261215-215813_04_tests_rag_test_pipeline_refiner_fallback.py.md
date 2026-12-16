## Goal
- Rename the imported refiner function, pass explicit distinguishable budgets at the seven call sites, and add the keyword pass-through assertion in `tests/rag/test_pipeline_refiner_fallback.py` (REQ-006, REQ-007).

## Scope
**Release unit**: refiner function rename and budget-default removal

## Assumptions
- Verified at HEAD 146f02001: `:12` is `from rag.pipeline_refiner import refine_context`; the seven calls at `:33,41,50,60,69,78,91` are each `await refine_context(llm, _noop_status, [], "query")` relying on the deleted defaults; `rg -n "assert_called|call_args|max_tokens|per_chunk_chars|timeout" tests/rag/test_pipeline_refiner_fallback.py` returns no match, so no test today pins which values reach the transport (Plan row evidence, re-confirmed at HEAD).
- The rename and the signature change land in the same commit as seq 01 and seq 02 (Plan Release unit 2): landing the `TypeError`-causing signature without these seven calls would break the suite in the intermediate state.
- The budget values 123/456/7.5 are deliberately unmatched to any config value so no reader takes them as configured numbers (Plan Risk 4 mitigation); production values stay pinned elsewhere.

## Design decisions
- N/A (test row): the Plan fixes the case set (`REQ-007`, `Tests`); the pass-through test replaces the only observable behavior the deleted defaults had (Plan Design decision 3).

## Alternatives considered
- N/A: the Plan fixes the regression set; alternatives belong to a Plan revision.

## Implementation
### Target file
`tests/rag/test_pipeline_refiner_fallback.py`

### Procedure
1. Rename the import at `:12` to `refine_reranked_chunks` and update the seven calls at `:33,41,50,60,69,78,91` to pass `max_tokens=123`, `per_chunk_chars=456`, `timeout=7.5` explicitly.
2. Add one test asserting the mocked `RagLLM.refine_context` received exactly those three keyword values (for example via `call_args.kwargs` on the mocked method), pinning the pass-through end (REQ-007; AC-3).
3. Keep every existing fallback, marker, and wrap assertion in the file unchanged (AC-5 cites `:35,79,94-98` as preserved assertions).

### Method
- Edit in place with the same mock fixtures the file already uses (`llm` is a mock `RagLLM`); the new test reads the recorded kwargs of `llm.refine_context`.

### Details
- `rg -n "refine_reranked_chunks(" tests` after the edit enumerates every call site (Plan Risk 1 mitigation): this file plus the counters-test helper path.
- The `_noop_status` helper and the module-level fixture code stay untouched.

## Compatibility considerations
- This file is a shared gate with the piprev002 Plan (both sides touch the refiner transport), but piprev002 does not edit this file, so no ordering edge applies here (Plan Assumptions, compatible judgment).
- The added test changes the file's test count; the Plan expects exactly "two added tests and six removed" for the whole `tests/rag` structure (Validation plan) - this document contributes one addition.

## Security considerations
- N/A: no security-adjacent assertion is touched; the marker and wrap cases stay as-is (AC-5).

## Rollback considerations
- N/A: revert the commit; the test additions are inert without the source change.

## Validation plan
- `uv run pytest tests/rag/test_pipeline_refiner_fallback.py -q`: all fallback and marker cases pass with explicit budgets and the new pass-through test passes (Plan Validation plan; AC-3).
- `rg -n "assert_called|call_args" tests/rag/test_pipeline_refiner_fallback.py`: the new assertion exists (AC-3).
- Executed 2026-12-16: the seven calls now carry `max_tokens=123`, `per_chunk_chars=456`, `timeout=7.5`; `test_budgets_pass_through_to_the_transport` asserts `call.args == ([], "query")` and the exact kwargs; the file docstring header was renamed to `refine_reranked_chunks()`.

## Completion criteria
- The seven calls use explicit distinguishable budgets, the pass-through assertion pins the exact kwargs reaching the transport, and no existing assertion was removed or weakened (REQ-006, REQ-007; AC-3, AC-6).

## Out of Scope
- The signature change itself (seq 01), the counters-test edits (seq 05), the end-to-end exception test (seq 05), and the docs pages (seq 08-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the import and the seven calls, add the pass-through test (Plan Phase 4-5) | Completed | 2026-12-16 | 2026-12-16 | REQ-006, REQ-007; same commit as seq 01/02/05 rename updates |
| 2 | Run `tests/rag/test_pipeline_refiner_fallback.py` and the call-site enumeration (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-6 |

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
- **Requirement ID**: REQ-006, REQ-007
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `tests/rag/test_pipeline_refiner_fallback.py`

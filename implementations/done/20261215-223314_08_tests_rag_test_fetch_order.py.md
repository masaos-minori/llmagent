## Goal
- Delete the whole `tests/rag/test_fetch_order.py` suite in the single Plan Phase 5 commit that deletes `fetch_full_document`, the documentation clause, and adds the guard assertion, after explicit owner approval (REQ-005).

## Scope
**Release unit**: unreachable expansion capability removal

## Assumptions
- Verified at HEAD 146f02001: the file's 9 `fetch_full_document` calls are at `:78,87,92,99,107,116,125,131,140` (import at `:12`), and they are the only consumers of the function anywhere (`rg` count 9 of 9, Plan REQ-001). Deleting the file is therefore total consumer removal, not test silencing.
- Owner gate: the Issue's AI Implementation Instruction forbids deleting a regression suite on inference, so the Plan adopts Option A as the recommended option with an explicit owner approval required at execution time; the commit message must record that approval (Plan Assumptions; REQ-005). Plan Phases 3 and 4 proceed regardless of the answer.
- Option B (production expansion) is out of the Plan's scope and belongs to piprev009 with its own config-key requirement; nothing in this repository's documentation reserves the surround-window behavior (Plan Assumptions: `rg -n -i "surround..."` evidence).
- No other test, doc, or script references these 9 cases: the only surviving mention of the name after Phase 5 is the guard assertion (AC-3).

## Design decisions
- N/A (mechanical row): the Plan fixes the one-commit landing (function + suite + docs clause + guard assertion) so the documented contract and its SQL vanish together under `--check-doc-symbols` (Plan `tools/_docs_consistency_lib.py:622-634` row).

## Alternatives considered
- Keeping the suite while moving the SQL onto `RagRepository` - rejected by the Plan (Out-of-Scope and Design decision 1): it preserves unconsumed code and only changes its shape.
- Marking the tests `xfail` instead of deleting - rejected: an `xfail` suite for a deleted function would fail `--check-doc-symbols`-adjacent scans for the name and preserve the finding the Issue records.

## Implementation
### Target file
`tests/rag/test_fetch_order.py` (deleted)

### Procedure
1. Obtain the owner's approval for the suite deletion and record it in the Phase 5 commit message before making any edit (REQ-005 gate; Plan Assumptions Option A).
2. In the one Phase 5 commit, delete this file together with `fetch_full_document` (seq 01 step 4), the `fetch_full_document` clause of `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:42` (seq 10 step 1), and the guard assertion (seq 09 step 3) (REQ-005, REQ-006).
3. Run `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` and `uv run pytest tests/rag tests/agent/services -q` expecting 1809 passed in that commit (Plan Phase 5).

### Method
- Whole-file deletion with `git rm`; the commit is the capability removal unit listed in the Plan's release-units table (`tests/rag/test_fetch_order.py`, `scripts/rag/repository.py`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`).

### Details
- The 9 deleted cases are the exact delta between the 42-test four-file baseline and the 33-test three-file baseline, and between 1818 and 1809 (Plan Tests).

## Compatibility considerations
- After the commit, `rg -n "fetch_full_document" tests` matches only `tests/rag/test_removed_repository_api.py` by design (AC-3).
- No production path reaches the deleted capability, so no runtime behavior changes (Plan Problem record: "no production path can reach it").

## Security considerations
- N/A: the deleted SQL is a read-only expansion query with zero consumers; removing it reduces surface (REQ-005).

## Rollback considerations
- One restore commit brings back the function, this suite, its guard assertion, and its documentation clause (Plan Design decision 1 reversibility; the Plan's release-unit table names this exact three-file unit).

## Validation plan
- `tests/rag/test_fetch_order.py` does not exist and `uv run pytest tests/rag tests/agent/services -q` reports 1809 passed (AC-3, AC-7).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding for the name (AC-3).
- The Phase 5 commit message contains the recorded owner approval (REQ-005).
- Executed 2026-12-16 (commit 92843cfae): Option A approved per the work instruction's pre-authorization of the Plan's recommended option for owner-confirmation items (memo3 line 6, UNK-01) and recorded in that commit message; the file was removed with `git rm` in the same commit as the function, docs clause, and guard assertion; `--check-removed-names --check-doc-symbols` clean; `tests/rag tests/agent/services` 1839 passed (1809 + recorded test drift).

## Completion criteria
- The suite is deleted in the same commit as the function, docs clause, and guard assertion, with the owner approval recorded in the commit message, and the post-commit scans and 1809-test run are clean (REQ-005; AC-3, AC-7).

## Out of Scope
- The function deletion itself (seq 01), the docs clause deletion (seq 10), the guard assertion (seq 09), and any production expansion capability (piprev009, Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Obtain and record the owner's approval for the suite deletion (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-005 owner gate; Plan Assumptions Option A; UNK-01 |
| 2 | Delete the file in the one Phase 5 capability-removal commit (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; lands with seq 01 step 4, seq 09 step 3, seq 10 step 1 |
| 3 | Run `--check-removed-names --check-doc-symbols` and the 1809-case run (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-7 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261214-204005_piprev005_unconsumed-repository-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-085053_piprev005_unconsumed-repository-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-223314
- **Related target files**: `tests/rag/test_fetch_order.py`

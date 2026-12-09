## Goal
Document the all-row stored-vector check, the element rule, and the bounded sample in diagnostics.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- The consistency task-scope row in `docs/00_index.md` was added by the structured-probes plan (now implemented); this row adds only text.
- Depends on the code rows of the same release unit being settled; write the text from the final behavior, not from this Plan's draft wording.
- Written in English per `rules/skill-runtime.md` Output language.

## Design decisions
- In `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`, describe the all-row length probe with observed dimensions, the Python-side non-finite scan (count of rows of correct length holding non-finite elements, no double count), the sample bound of 10 `chunk_id` values, the fail-closed `embedding_unverified` rule, and that no vector contents appear in diagnostics.
- Add the recovery summary entries dim_mismatch and invalid_vec_elements (counts only) where the doc lists the recovery detail entries, if it does; otherwise state them in the consistency section.

## Alternatives considered
N/A: documentation-only row.

## Implementation
### Target file
`docs/21_rag/rag_05_07-rag-index-consistency-checks.md`
### Procedure
- In `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`, describe the all-row length probe with observed dimensions, the Python-side non-finite scan (count of rows of correct length holding non-finite elements, no double count), the sample bound of 10 `chunk_id` values, the fail-closed `embedding_unverified` rule, and that no vector contents appear in diagnostics.
- Add the recovery summary entries dim_mismatch and invalid_vec_elements (counts only) where the doc lists the recovery detail entries, if it does; otherwise state them in the consistency section.
### Method
- Edit only the named section; keep neighbouring rows and tables intact.
### Details
- Run the docs gate after `git add -N` for any new file: `uv run python tools/run_validation_gates.py`.

## Compatibility considerations
N/A: documentation-only row.

## Security considerations
N/A: documentation-only row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (docs consistency gate, stale-claim and Needs-Confirmation checks)

## Completion criteria
- The cited claim names the shared helper and matches the final code; the docs gate reports no new finding.

## Out of Scope
Code and test changes; other sections of the same file owned by sibling plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the documentation section described in Implementation > Procedure | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Run the docs gate: `uv run python tools/run_validation_gates.py` after `git add -N` for new files | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only.; full suite 18525 passed 4 skipped; diff-cover 99% (changed file listed in each document's Target file); targeted tests, ruff, mypy, lint-imports 10 kept, docs gates passed 20261209 |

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
- **Requirement ID**: REQ-005, REQ-007, REQ-009, AC-3, AC-5
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`

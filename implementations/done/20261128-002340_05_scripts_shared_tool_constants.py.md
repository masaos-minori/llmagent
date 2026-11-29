# Implementation Procedure — scripts/shared/tool_constants.py

## Goal

Remove `index_paths` and `refresh_index` from `RETRYABLE_TOOLS` so the reference data matches the new
`never` declarations (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-005. Acceptance criterion: AC-3.

## Assumptions
- Lightweight fill: reference data only, one constant, no public-contract, persistence, or security
  impact.
- The declared `retry_policy` field is the authority (the comment at lines 177-184); this set only
  detects drift, so removing the two entries is the whole change.
- Overlap: this file is not targeted by another Frozen Plan.

## Design decisions
- No new reference set and no comment rewrite: the existing comment already states the set is
  reference data.

## Alternatives considered
- N/A: single-constant change; the alternative (keeping the entries) would leave the drift check failing.

## Implementation
### Target file
`scripts/shared/tool_constants.py`

### Procedure
- Delete the `"index_paths"` and `"refresh_index"` entries (lines 202-203) from `RETRYABLE_TOOLS`.

### Method
- N/A: no logic change.

### Details
- The `# mdq server (mdq)` comment block becomes empty and is removed with the entries.

## Compatibility considerations
- Consumers are `scripts/shared/tool_metadata.py` (unchanged), `tests/shared/test_tool_constants.py`
  (this Plan's row 11), and the generated reference table checked by
  `uv run python tools/generate_reference_table.py --check`.

## Security considerations
- N/A: reference data only.

## Rollback considerations
- N/A: revert the commit; must roll back together with row 4.

## Validation plan
- `uv run pytest tests/shared/test_tool_constants.py`
- `uv run python tools/generate_reference_table.py --check`, then `uv run pytest`.

## Completion criteria
- The declarations and the reference data agree (AC-3).

## Out of Scope
- The declarations (row 4); the drift test (row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-083920 | 20261129-083920 | Applied: the two entries and the `# mdq server (mdq)` comment are gone; `RETRYABLE_TOOLS` has no mdq member. Comment block citation verified at 175-186. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test change needed — the drift assertion is row 11's own document (14 passed, 20261129). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-100316 | 20261129-100316 | Tests are row 11's own document Fast gates pass, `uv run python tools/generate_reference_table.py --check` reports no drift, `tests/shared/test_tool_constants.py` 13 passed (the row 4 intermediate red is resolved here). Full-suite pass deferred to the batch end per plan batch mode. Fast gates pass; generate_reference_table.py --check reports no drift; tests/shared/test_tool_constants.py 13 passed at this step, 14 after row 11's added case (the row 4 intermediate red is resolved here). End of batch 20261129: run_validation_gates.py --full pass; full suite 16468 passed, 4 skipped; diff-cover 95% (gate 90%). check_procedure_pass.py: pass for this document. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `docs/22_mcp/mcp_04_04_mdq.md` (row 13) N/A: docs task-scope mapping handled by the plan's doc procedure (row 13). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
|  | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261119-142127_mdqmcp005_mdq-transaction-atomicity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-171503_mdqmcp005_mdq-transaction-atomicity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-002340
- **Related target files**: `scripts/shared/tool_constants.py`
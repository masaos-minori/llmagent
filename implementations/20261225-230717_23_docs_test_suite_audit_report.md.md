## Goal
- Update the F-006 and T-007 status rows and the stale gating note.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-007 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
Record implementation-observed outcomes only (`REQ-007`).

## Alternatives considered

## Implementation
### Target file
`docs/test_suite_audit_report.md`

### Procedure
- Update the `F-006` row (line 75 area) and `T-007` rows (lines 104, 124, 138 area) to record that the posture/auth/endpoint/registry/policy/startup surfaces are consolidated by this Plan, and fix the stale "open `mcpsrv001`-`mcpsrv007`" gating note (all seven Plans archived in `plans/done/`) (`REQ-007`).

### Method
- Status text only; no re-audit numbers invented — report what this Plan's Phases 1-2 actually consolidated.

### Details
- Docs-only row; lightweight fill applies.

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run python tools/run_validation_gates.py` (docs gate row); manual read-back of the two rows.

## Completion criteria
- F-006/T-007 rows state the post-consolidation state and no longer claim the mcpsrv Plans are open.

## Out of Scope
- No change under `scripts/`; other test files named in the Plan's rows are handled by their own documents (one file per document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Verify pinned test contracts unchanged (Validation plan) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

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
- **Requirement ID**: `REQ-007` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `docs/test_suite_audit_report.md`

## Goal
- Absorb the 23 shared-name registry tests as the canonical home.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-004 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
Union rather than keep-two: this file is the canonical home per the Plan.

## Alternatives considered

## Implementation
### Target file
`tests/shared/test_runtime_tool_registry.py`

### Procedure
- Move in the 23 shared-name tests from `tests/shared/test_tool_routing_validation.py`; merge the 2 bodies that differ (the routing copies add the `INV-005` docstring and, for 2 tests, extra assertions) as assertion unions keeping the `INV-005` citation text.

### Method
- Canonical-home merge (`REQ-004`): registry file keeps its existing version where bodies are equal; where the routing copy is richer, union the assertions into one test.

### Details
- 62 defs today; 23 shared names (23 with matching statement bodies except 2 divergent, docstring-only differences elsewhere).

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/shared/test_runtime_tool_registry.py -q`; collected count grows by the moved tests minus merged duplicates.

## Completion criteria
- All 23 shared contracts asserted here; `INV-005` citation present.

## Out of Scope
- No change under `scripts/`; other test files named in the Plan's rows are handled by their own documents (one file per document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-020754 | 20261226-020754 |  |
| 2 | Verify pinned test contracts unchanged (Validation plan) | Completed | 20261226-020754 | 20261226-020754 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-020920 | 20261226-020920 | full suite 2026-12-26: 20829 passed, 12 skipped; primary mypy Success (700 files); touched-slice mypy not increased vs HEAD (tests/shared 175=175, tests/mcp_servers 558<559, tests/agent 1080<1085); docs/tools gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-004` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/shared/test_runtime_tool_registry.py`

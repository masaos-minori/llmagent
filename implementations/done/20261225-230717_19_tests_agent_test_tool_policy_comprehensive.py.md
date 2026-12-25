## Goal
- Remove the shared-name policy tests subsumed by test_tool_policy.py.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-005 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
Behavioral subsumption, not name identity, decides removal (Plan UNK-01 resolution path).

## Alternatives considered

## Implementation
### Target file
`tests/agent/test_tool_policy_comprehensive.py`

### Procedure
- Per-pair AST assertion comparison of the 22 shared-name tests against `tests/agent/test_tool_policy.py`; remove only fully subsumed copies; annotate keeps with a keep-reason comment (`REQ-005`; UNK-01).

### Method
- Subsumption test: every assertion of the copy appears (modulo the class-based shapes the Plan noted) in the `test_tool_policy.py` counterpart. The 2026-12-25 re-verification confirmed 0 textual copies, so per-pair comparison is required.

### Details
- 22 shared names; 0 identical bodies today.

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/agent/test_tool_policy.py tests/agent/test_tool_policy_comprehensive.py -q` unchanged behavioral coverage.

## Completion criteria
- No kept test here duplicates an assertion already made in `tests/agent/test_tool_policy.py`; keeps carry reason comments.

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
- **Requirement ID**: `REQ-005` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/agent/test_tool_policy_comprehensive.py`

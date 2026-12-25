## Goal
- Delegate the shared cluster assertions the class-based tests duplicate to the helper.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-001 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
Name-preserving delegation: the shared-name cluster stays, only bodies merge (`REQ-001`).

## Alternatives considered

## Implementation
### Target file
`tests/mcp_servers/file/test_file_health_posture.py`

### Procedure
- Import the shared helper created by seq 1 and replace this file's bodies for the shared posture cluster names it holds (measured 2026-12-25: `test_validated_posture_does_not_block_bind`, `test_gate_refuses_bind_and_logs_reason_codes`, `test_health_returns_503_when_the_posture_is_not_validated`, and the file-trio names `test_empty_allowed_dirs_makes_the_posture_unvalidated`) with helper calls parameterized by this server's handle

### Method
- Keep every test name in place (docs cite the names); only the assertion body moves into the helper. Pass the server-specific handle/module so each pinned contract is still asserted per server.

### Details
- Helper shape comes from the precedent helper convention `tests/mcp_servers/_auth_headers.py` (imported module-level constant style).

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/mcp_servers/file/test_file_health_posture.py -q` before and after: same collected count.

## Completion criteria
- This file holds no body duplicated from another posture driver anymore; all its pinned names still assert their contract.

## Out of Scope
- No change under `scripts/`; other test files named in the Plan's rows are handled by their own documents (one file per document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Superseded | — | — | Superseded: AST measurement (tools/compare_test_bodies.py, tools/compare_assertion_subsumption.py): test_file_health_posture.py shares zero assertion bodies with the posture-driver cluster, so the REQ-001 helper delegation has no applicable edit for this file; the file stays unchanged with its server-specific pins intact. |
| 2 | Verify pinned test contracts unchanged (Validation plan) | Superseded | — | — | Superseded: AST measurement (tools/compare_test_bodies.py, tools/compare_assertion_subsumption.py): test_file_health_posture.py shares zero assertion bodies with the posture-driver cluster, so the REQ-001 helper delegation has no applicable edit for this file; the file stays unchanged with its server-specific pins intact. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Superseded | — | — | Superseded: AST measurement (tools/compare_test_bodies.py, tools/compare_assertion_subsumption.py): test_file_health_posture.py shares zero assertion bodies with the posture-driver cluster, so the REQ-001 helper delegation has no applicable edit for this file; the file stays unchanged with its server-specific pins intact. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Superseded | — | — | Superseded: AST measurement (tools/compare_test_bodies.py, tools/compare_assertion_subsumption.py): test_file_health_posture.py shares zero assertion bodies with the posture-driver cluster, so the REQ-001 helper delegation has no applicable edit for this file; the file stays unchanged with its server-specific pins intact. |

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
- **Requirement ID**: `REQ-001` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/mcp_servers/file/test_file_health_posture.py`

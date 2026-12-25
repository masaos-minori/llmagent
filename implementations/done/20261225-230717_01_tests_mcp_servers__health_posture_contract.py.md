## Goal
- Create the shared posture contract-assertion helper module (new file).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-001 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
- Helper API takes the server handle so the helpers stay test-only fixtures, not production code (Plan `REQ-001` / `AC-1`).
- Assert union semantics: helpers must assert everything the deleted bodies asserted, since docs cite these contract names (`REQ-001`).

## Alternatives considered

## Implementation
### Target file
`tests/mcp_servers/_health_posture_contract.py` (new)

### Procedure
- Create the module holding the posture contract assertions shared across the 11 `tests/mcp_servers/**/test_*_health_posture.py` drivers, parameterized by the server handle/module so each driver still asserts its own server's contract.

### Method
- Expose one helper per shared contract family (validated/unvalidated posture, 503 reason code, bind refusal reason codes); each driver passes its module path and fixture handle.

### Details
- Follow the precedent helper convention `tests/mcp_servers/_auth_headers.py` (module-level import in drivers).
- Annotate the module fully: `tests/mcp_servers` is gated as a directory by the frozen tmmcp003 slice implemented later.

### Companion test files
- `tests/mcp_servers/file/test_file_read_health_posture.py`
  - Procedure: after the helper exists, replace its shared cluster bodies with helper calls (same pattern as rows 3-12).
  - Validation: `uv run pytest tests/mcp_servers/file/test_file_read_health_posture.py -q` passes with unchanged test count.
- `tests/mcp_servers/shell/test_shell_health_posture.py`
  - Procedure: same delegation pattern; keep the shell-specific posture pins introduced by the 2026-12 refactor commits.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_health_posture.py -q` passes with unchanged test count.

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/mcp_servers -q` before and after: same collected count; plus `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Helpers exist, are fully annotated, and expose the shared families; every shared body removed from the driver files is asserted via a helper call in that driver.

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
- **Requirement ID**: `REQ-001` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/mcp_servers/_health_posture_contract.py`, `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`

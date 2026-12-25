## Goal
- Create the shared server-auth contract-assertion helper module (new file).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-002 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
- Parameterize on (module, env var, token) only; the Plan measured the pair as module-constant-driven.

## Alternatives considered

## Implementation
### Target file
`tests/mcp_servers/_server_auth_contract.py` (new)

### Procedure
- Create the module holding the 3 auth contract bodies (`test_non_empty_token_imports`, `test_requests_require_the_token`, `test_unset_variable_fails_fast`) parameterized by module name, env-var name, and token fixture value.

### Method
- The two drivers keep thin test functions that pass their module-level constants (github/shell `_MODULE`/`_ENV_VAR` shapes) into the helper bodies.

### Details
- The 3 bodies are currently byte-identical across the pair (hash-verified 2026-12-25).
- Annotate fully: covered later by the tmmcp003 directory gate.



## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_github_server_auth.py tests/mcp_servers/shell/test_shell_server_auth.py -q` unchanged counts.

## Completion criteria
- Helper exists; both drivers assert the 3 contracts through it; no auth behavior change.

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
- **Requirement ID**: `REQ-002` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/mcp_servers/_server_auth_contract.py`, `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/shell/test_shell_server_auth.py`

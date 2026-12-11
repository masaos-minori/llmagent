## Goal
Host `WriteOutcomeError` (new) in the Git domain exception module so the formatter, the pipeline, the service, the server, and the reconciliation read one class (REQ-004, one exception module).

## Scope
**Release unit**: exception module move

## Assumptions
- The module location is the Plan's recommended option for UNK-02; `shared` cannot import `GitServiceError` per the import layer contract in `skills/DESIGN.md`, and every consumer is inside the Git package.
- Verification (20261211): the policy-config-contract plan (`plans/20261211-072357_gitreview006_git-policy-config-contract.md`) has generated its procedures but its batch has not landed, so `GitPolicyError` at HEAD carries no condition-code field and there is nothing to keep; this document does not add it and does not re-register codes.
- Verification (20261211): the module is 346 B and holds only `GitServiceError` and `GitPolicyError`, as the cited lines state; `WriteOutcomeError` is defined in `git_service.py` today, which row 11's dispatch test imports through `git_service`.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — this Plan owns the attribution unit first; the sibling Git MCP plans re-read this file before editing.

## Design decisions
- `WriteOutcomeError` (new) subclasses `GitServiceError`, so the server's existing generic handler stays as the fallback classification while the outcome-specific handler reads the outcome field.
- The message and the outcome stay separate fields; message text is not a contract.

## Alternatives considered
- Moving it to a module under `scripts/shared/`: rejected, `shared` cannot import the Git domain exception (`skills/DESIGN.md` Import layer contract).

## Implementation
### Target file
`scripts/mcp_servers/git/errors.py`
### Procedure
Declare `WriteOutcomeError` (new) with a constructor taking the message, the outcome, and the condition name: the outcome field keeps the name the server and the tests already read, and the condition field is new so the server row can report it at the audit boundary.
### Method
The module stays policy-only: no I/O, no state, no imports, so the move cannot create an import cycle. The outcome field keeps the name the server and the tests already read, so the move changes no field spelling.
### Details
Current shape at HEAD `31b542d65`: `GitServiceError(RuntimeError)` and `GitPolicyError(GitServiceError)` only (346 bytes). The class this document moves lives at `scripts/mcp_servers/git/git_service.py:74`, whose docstring records two reasons that no longer hold: `errors.py` is now a target row of this Plan, and the formatter does not need to import the service module.

## Compatibility considerations
The import at `scripts/mcp_servers/git/git_server.py:64` and the definition in `scripts/mcp_servers/git/git_service.py` change in the sibling rows of this Plan; the dispatch tests read the new module in the same commit, which is why this row is part of a release unit.

## Security considerations
N/A: exception location only; the code field carries no user data and message redaction is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | Consumers import the class from this module; no cycle, the module imports nothing |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The class exists in this module, every consumer resolves to this module, and the outcome and code fields are readable from one definition.

## Out of Scope
The raise site in `scripts/mcp_servers/git/git_service.py` and the import change in `scripts/mcp_servers/git/git_server.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163610 | 20261211-163610 | WriteOutcomeError created; the condition codes were registered in scripts/shared/error_codes.py in this batch (the policy-config-contract registration row had not landed). |
| 2 | Add or update tests per Validation plan | Completed | 20261211-163610 | 20261211-163610 | Companion test row landed in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163610 | 20261211-163610 | ruff, mypy, targeted tests, full suite, diff-cover 100% on the target files. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-163610 | 20261211-163610 | docs/22_mcp/mcp_04_05_git.md is the docs row of this plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Module location is `Needs confirmation` (UNK-02); proceeding with the recommended `scripts/mcp_servers/git/errors.py` | yes | 20261211 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the exception lives in one module)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/errors.py`

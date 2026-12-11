## Goal
Raise the moved exception from the dispatch path with the outcome the postcondition check attributed (REQ-004, one exception module; REQ-005, the outcome decided once at the attribution point).

## Scope
**Release unit**: exception module move

## Assumptions
- The class is declared by the earlier row of this Plan (`scripts/mcp_servers/git/errors.py`); this document only imports it.
- `PipelineResult` carries the outcome unchanged, so this file adds no decision of its own.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit-exactly-once plan reads the same exception path after this Plan.

## Design decisions
- This module keeps only the raise; the attribution decision stays in the postcondition check, so no outcome logic is duplicated here.

## Alternatives considered
N/A: the module decision is recorded in the earlier row of this Plan.

## Implementation
### Target file
`scripts/mcp_servers/git/git_service.py`
### Procedure
Remove the local class definition at `scripts/mcp_servers/git/git_service.py:74` and read the class from `scripts/mcp_servers/git/errors.py`; the raise at `:197` passes the message, the outcome, and the condition name the pipeline result carries (the new field the pipeline row of this Plan adds).
### Method
The docstring reasons recorded at `:74` are deleted with the class, because `errors.py` is now a target row of this Plan and the formatter never imports this module.
### Details
Current shape at HEAD `31b542d65`: the class is defined here and caught in `scripts/mcp_servers/git/git_server.py:418`; `build_service` and the write handlers are the only readers of the name inside this file.

## Compatibility considerations
The dispatch tests that import the class from this module change in the same commit, which is why this row is part of a release unit.

## Security considerations
N/A: no behaviour change, only the definition site.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | Dispatch raises the moved class with the attributed outcome |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
This file defines no exception class, and every raised write-outcome error reaches the server with the outcome the pipeline result carried.

## Out of Scope
The class declaration (another row of this Plan) and the server-side handler in `scripts/mcp_servers/git/git_server.py` (another row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163906 | 20261211-163906 | Local WriteOutcomeError deleted; the service re-raises the pipeline's rejection with the outcome and condition the pipeline attributed. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-163906 | 20261211-163906 | Companion test row landed in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163906 | 20261211-163906 | Targeted pytest, ruff, mypy, full suite, coverage xml, diff-cover --fail-under=90 (100% on the git target files), check_module_size. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-163906 | 20261211-163906 | docs/22_mcp/mcp_04_05_git.md is the documentation row of this plan. |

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
- **Requirement ID**: `REQ-004` (one exception module), `REQ-005` (same outcome value through the propagation)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/git_service.py`

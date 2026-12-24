## Goal
- MCP server startup code uses Python idiom with named constants.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them).
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_launcher.py` | Refactor mcp_launcher.py | Name the constant. Split class attribute literal resolution. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/cicd/cicd_models.py` | Refactor cicd_models.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/delete_models.py` | Refactor delete_models.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/git_models.py` | Refactor git_models.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/server.py` | Refactor server.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_launcher.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/mcp_servers` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/mcp_servers`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: os.path calls stay where pathlib behaves differently.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_launcher.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/delete_models.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/git_models.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them).

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor mcp_launcher.py (`scripts/mcp_launcher.py`; REQ-001)
   - [x] Refactor cicd_models.py (`scripts/mcp_servers/cicd/cicd_models.py`; REQ-001)
   - [x] Refactor delete_models.py (`scripts/mcp_servers/file/delete_models.py`; REQ-001)
   - [x] Refactor git_models.py (`scripts/mcp_servers/git/git_models.py`; REQ-001)
   - [x] Refactor server.py (`scripts/mcp_servers/server.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212042_01_scripts_mcp_launcher.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212042_02_scripts_mcp_servers_cicd_cicd_models.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212042_03_scripts_mcp_servers_file_delete_models.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212042_04_scripts_mcp_servers_git_git_models.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212042_05_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205526_r2mcpboot001_mcpboot-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212041
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/mcp_launcher.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_launcher.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_models.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/delete_models.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_models.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212042 -->

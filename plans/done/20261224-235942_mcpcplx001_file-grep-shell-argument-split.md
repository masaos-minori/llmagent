## Goal
- Separate traversal limits from matching in grep, and flag, count and subcommand rules in the shell argument check.

## Priority
Medium

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The shell contract table and file limits.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_collect_grep_matches` (complexity 13) and `check_argument_shape` (complexity 16) mix several rules in one body. Neither is covered by the open mcpsrv Plans.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Extract helpers without changing the order of checks.

## Requirements
- `REQ-001`: Both functions pass the C901 and PLR0912 checks.
- `REQ-002`: Denial order, messages and truncation reasons are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_business.py` | Modify: extract per-file matching from `_collect_grep_matches`. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff C901 13 in `scripts/mcp_servers/file/read_business.py` (checked in Step 3) | existing tests of the module | Verified |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Modify: extract rule helpers from `check_argument_shape`. | The behaviour or structure is here. | REQ-001, REQ-002 | ruff C901 16 in `scripts/mcp_servers/shell/shell_execution_plan.py` (checked in Step 3) | existing tests of the module | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Both functions pass the C901 and PLR0912 checks.
- `AC-2` (`REQ-002`): Denial order, messages and truncation reasons are unchanged.

## Tests
Full test run; ruff, mypy. (REQ-001, REQ-002)

## Documentation Impact
Regenerate references and manifests with `tools/generate_reference_table.py` when a documented symbol changes; otherwise no document change.

## Assumptions
- N/A: none

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | none | none | none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_business.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Private helpers in the same module.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/mcp_servers/file/read_business.py` (REQ-001)
   - [ ] Edit `scripts/mcp_servers/shell/shell_execution_plan.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/file/read_business.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

## Risks
- **Risk**: a refactor changes check order or a message → **Mitigation**: existing tests stay unchanged and pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change | In Progress | — | — |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000123_01_scripts_mcp_servers_file_read_business.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000123_02_scripts_mcp_servers_shell_shell_execution_plan.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235807_mcpcplx001_file-grep-shell-argument-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235942
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/mcp_servers/file/read_business.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/file/read_business.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/file/read_business.py` | 1 | AC-2 | N/A | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/shell/shell_execution_plan.py` | 1 | AC-1 | N/A | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/mcp_servers/shell/shell_execution_plan.py` | 1 | AC-2 | N/A | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000123 -->

## Goal
- shell_run auto-approval is decided from the request working directory and resolved paths.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Widening any command or prefix; shell server policy; check_allowed_root.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Path candidates are resolved against the Agent process directory, protected paths are matched on raw text, and a pathless command checks no directory.

## Reason for Change
See the source Issue.

## Implementation Intent
Require a confined absolute cwd, resolve candidates against it, and compare resolved paths.

## Requirements
- `REQ-001`: shell_run is auto-approved only with an absolute, existing cwd inside allowed_root and unprotected, and with every path candidate resolved against it meeting the same checks.
- `REQ-002`: Protected paths also match the resolved form of declared path arguments of other tools.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify the shell_run path checks to use the request cwd and resolved paths. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/agent/tool_policy.py` (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |
| `tests/agent/test_tool_policy.py` | Modify tests to pass a cwd and add the reproduced cases. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/agent/test_tool_policy.py` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_approval_risk.py` | Modify shell_run calls to pass a cwd. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/test_tool_approval_risk.py` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_policy_comprehensive.py` | Modify shell_run calls to pass a cwd. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/test_tool_policy_comprehensive.py` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify the approval text to state the directory and resolution rules. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_execution_plan.py` | How the server resolves cwd. | REQ-001 |
| `config/agent.toml` | Shipped protected paths and allowed_root. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): shell_run is auto-approved only with an absolute, existing cwd inside allowed_root and unprotected, and with every path candidate resolved against it meeting the same checks.
- `AC-2` (`REQ-002`): Protected paths also match the resolved form of declared path arguments of other tools.

## Tests
- `REQ-001`: `uv run pytest tests/agent -q -n logical`.
- `REQ-002`: `uv run pytest tests/agent -q -n logical`.

## Documentation Impact
Update the approval document for REQ-001 and REQ-002.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_tool_policy.py` | Modify | Low | N/A | N/A | not applicable |
| `tests/agent/test_tool_approval_risk.py` | Modify | Low | N/A | N/A | not applicable |
| `tests/agent/test_tool_policy_comprehensive.py` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- `_effective_cwd`, `_resolve_confined` and `_is_protected` in tool_policy.py; only tightens.
- Owner decision (recommended option): an omitted or relative cwd prompts.
- Sibling flaw: `_escalate_for_path` matched raw text only; it now also matches the resolved path.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/tool_policy.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `tests/agent/test_tool_policy.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [ ] Change `tests/agent/test_tool_approval_risk.py` (REQ-001).
4. **Phase 4**
   - [ ] Change `tests/agent/test_tool_policy_comprehensive.py` (REQ-001).
5. **Phase 5**
   - [ ] Change `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` (REQ-001, REQ-002).
6. **Phase 6**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: With the shipped config every shell_run now prompts. → **Mitigation**: Intended by the issue (protected cwd prompts); stated in the document and reported to the user.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-001149 | 20261226-001149 |  |
| 2 | Phase 2 | Completed | 20261226-001149 | 20261226-001149 |  |
| 3 | Phase 3 | Completed | 20261226-001149 | 20261226-001149 |  |
| 4 | Phase 4 | Completed | 20261226-001149 | 20261226-001149 |  |
| 5 | Phase 5 | Completed | 20261226-001149 | 20261226-001149 |  |
| 6 | Phase 6 | Completed | 20261226-001149 | 20261226-001149 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001117_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001117_05_docs_23_agent_agent_06_02_tool-execution-and-approval-approval.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-235850_shellcwd001_check-shell-run-auto.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-001111
- **Evidence revision**: 00bb6abc302f1bd29add9bbfe8db0f06d78bcb0d
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_approval_risk.py`, `tests/agent/test_tool_policy_comprehensive.py`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_policy.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_tool_policy.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_risk.py` | 3 | AC-1 | `tests/agent/test_tool_approval_risk.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_policy_comprehensive.py` | 4 | AC-1 | `tests/agent/test_tool_policy_comprehensive.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | 5 | AC-1, AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | 5 | AC-1, AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001117 -->

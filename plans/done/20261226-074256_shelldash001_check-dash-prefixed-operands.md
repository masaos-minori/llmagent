## Goal
- Route every `shell_run` operand after `--` through the path checks, so a dash-prefixed operand is never auto-approved unchecked.

## Priority
Medium

## Scope
- **In-Scope**: `_iter_path_candidates()` and its tests.
- **Out-of-Scope**: Shape rules for other executables; attached short-flag values and `key=value` operands.
- **Dependencies**: N/A: none

## Background
Commit `cdb033c32` resolves path candidates against the request `cwd`; the candidate extraction itself did not change.

## Problem
`_iter_path_candidates()` skips every token that starts with `-`. After `--`, `cat` and `ls` treat such a token as a file name. With a symlink `ws/-link` pointing outside `allowed_root`, `_shell_run_risk()` returns `none` for `["cat","--","-link"]` (the same target written as `../outside.txt` returns `high`), and `cat` prints the outside file. `_is_allowed_flag()` also accepts `--` because `cat` and `ls` accept every flag.

## Reason for Change
Auto-approval must not read a path that was never checked. The precondition is a dash-prefixed symlink or directory inside the workspace, which checked-out repository content can supply.

## Implementation Intent
Additionally treat every dash-prefixed token after the first `--` as a path candidate; keep all existing candidates, so the candidate set only grows.

## Requirements
- `REQ-001`: every token after the first `--` is a path candidate.
- `REQ-002`: the decision for a command without `--` is unchanged.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify `_iter_path_candidates` to add tokens after the first `--`. | A dash-prefixed operand is skipped. | REQ-001, REQ-002 | `_iter_path_candidates` skips `-` tokens (checked in Step 3) | `tests/agent/test_tool_policy.py` | Verified |
| `tests/agent/test_tool_policy.py` | Add tests of both acceptance cases. | No test covers operands after `--`. | REQ-001, REQ-002 | `TestShellRunWorkingDirectory` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | States that every path candidate is checked. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `cat -- -link` with a link leaving `allowed_root` is `high`, also for `ls`.
- `AC-2` (`REQ-002`): `cat -- file` inside `allowed_root` stays `none`.

## Tests
Unit tests for `REQ-001` (outside link, `ls`, a second `--`) and `REQ-002` (inside file).

## Documentation Impact
N/A: the approval document already states that every path candidate is checked.

## Assumptions
- `--` consumed as a flag value (`grep -e --`) may add candidates that are not operands; this only adds prompts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | N/A | N/A | copied by deploy.sh; restart the service |
| `tests/agent/test_tool_policy.py` | Modify | Low | N/A | N/A | none |

## Design
A flag after `--` keeps its `--name=value` value candidate and additionally contributes the whole token; replacing the extraction would loosen a case where `--` is a flag value.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Update `_iter_path_candidates` (REQ-001, REQ-002; `scripts/agent/tool_policy.py`).
2. **Phase 2: Tests**
   - [ ] Add the acceptance tests and run them (REQ-001, REQ-002; `tests/agent/test_tool_policy.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Unit | `uv run pytest tests/agent/test_tool_policy.py` | pass | 1196 passed (`tests/agent/test_tool_policy.py`, github security, mdq) at plan time |

## Risks
- **Risk**: more prompts for dash-prefixed operands after `--` → **Mitigation**: only operands outside `allowed_root` or protected escalate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic | Completed | — | — |  |
| 2 | Tests | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-074638_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074111_shelldash001_check-dash-prefixed-operands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-074256
- **Evidence revision**: b2408629236243c1e64d928e33ebfe58dc703cdf
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/tool_policy.py` | 1 | AC-2 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_tool_policy.py` | 2 | AC-1 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-002 | Constraints | `tests/agent/test_tool_policy.py` | 2 | AC-2 | `tests/agent/test_tool_policy.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-074638 -->

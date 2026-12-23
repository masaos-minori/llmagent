## Goal
- `cmd_context` no longer defines a diff-header pattern that nothing uses.

## Priority
Low

## Scope
- **In-Scope**: `_DIFF_HEADER_RE`, its four comment lines and `import re` in `cmd_context.py`.
- **Out-of-Scope**: Other `cmd_context` code; the token-display module merge.
- **Dependencies**: N/A: none. The cmdref009 module merge edits the same file and is coordinated by sequencing.

## Background
- The constant and its comment describe parsing per-file unified-diff headers.

## Problem
- `_DIFF_HEADER_RE` appears only at its definition; it is the only use of `re` in the module.

## Reason for Change
Dead code suggests a diff feature that does not exist.

## Implementation Intent
Delete the constant, its comment and the import.

## Requirements
- `REQ-001`: `cmd_context.py` defines no `_DIFF_HEADER_RE`, comment for it, or `import re`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_context.py` | Modify: remove `_DIFF_HEADER_RE`, its comment and `import re`. | They are unused. | REQ-001 / AC-1, AC-2 | `_DIFF_HEADER_RE = re.compile(` is the only `re.` use; no reference in `scripts/` or `tests/` (checked in Step 3). | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_cmd_context_refactor.py` | Existing coverage of the module. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n '_DIFF_HEADER_RE|^import re' scripts/agent/commands/cmd_context.py` returns nothing.
- `AC-2` (REQ-001): `ruff`, `mypy` and the two `cmd_context` test files pass.

## Tests
- `REQ-001`: run the two existing test files; no new test, since no behavior exists to test.

## Documentation Impact
N/A: no document mentions the constant.

## Assumptions
- The overlaps with the cmdref003 and sessref001 Plans are compatible: they change or read other parts of the file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_context.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A. Consumer scan: `rg` finds no other reference in `scripts/` or `tests/`. Fallout check: the file shrinks; nothing pins its content.

## Implementation steps
1. **Phase 1: Delete the dead code and verify**
   - [ ] Remove the constant, comment and import in `scripts/agent/commands/cmd_context.py` (REQ-001)
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the two test files and `tools/run_validation_gates.py` (REQ-001)
   - [ ] Hand off the deploy of `scripts/agent/commands/cmd_context.py` to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `cmd_context` tests | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -q` | All pass | Pass (85 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n '_DIFF_HEADER_RE\|^import re' scripts/agent/commands/cmd_context.py` | No match after the change | 2 matching lines before the change (fails as expected) |

## Risks
- **Risk**: Another Plan adds a use of `re` before this lands → **Mitigation**: Run `ruff` after rebasing; keep the import only if it is used.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete and verify | Completed | — | 20261223-153029 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151336_01_scripts_agent_commands_cmd_context.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003826_cmdref006_unused-diff-header-regex.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021505
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/commands/cmd_context.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_context.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151336 -->

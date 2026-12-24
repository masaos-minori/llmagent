## Goal
- Health detail summaries truncate every payload the same way and the unknown fallback exists once.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: Probe and startup validation DTOs.
- **Dependencies**: N/A: none

## Background
`scripts/agent/shared/health_models.py` formats `/health` bodies for startup, `/mcp`, and the watchdog.

## Problem
`summarize_details()` slices non-string payloads before `_truncate()`, losing the ellipsis; `interpret_health_body()` builds the same fallback twice.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Pass the whole string to `_truncate()`; add one private constructor for the unknown interpretation.

## Requirements
- `REQ-001`: A long non-string detail is truncated like a long string detail.
- `REQ-002`: Both unknown-status paths come from one constructor with unchanged field values.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify `summarize_details()` and `interpret_health_body()` | Truncation differs by payload type and the fallback is duplicated | REQ-001, REQ-002 | `str(extra)[:_MAX_DETAIL_SUMMARY_LEN]` and two `HealthInterpretation(` fallbacks (checked in Step 3) | `tests/agent/shared/test_mcp_health_interpretation.py` | Verified |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Modify by adding a truncation test | The long non-string case is uncovered | REQ-001 | no test passes a long dict detail (checked in Step 3) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/health_models.py` | Current fallback construction | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A long dict detail ends with the ellipsis.
- `AC-2` (`REQ-002`): Existing interpretation tests pass unchanged.

## Tests
- `REQ-001`: A new test with a long dict payload.
- `REQ-002`: Existing empty-body and parse-failure tests.

## Documentation Impact
N/A: no document states the truncation form.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Modify | Low | N/A | N/A | None |

## Design
Private helper only; no public name changes.

## Implementation steps
1. **Phase 1: Model helpers**
   - [ ] Modify `summarize_details()` and `interpret_health_body()` (`scripts/agent/shared/health_models.py`; REQ-001, REQ-002)
2. **Phase 2: Test**
   - [ ] Modify by adding a truncation test (`tests/agent/shared/test_mcp_health_interpretation.py`; REQ-001)
3. **Phase 3: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent/shared/test_mcp_health_interpretation.py tests/agent/commands/test_cmd_mcp.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A fallback field value drifts → **Mitigation**: existing tests assert the fallback fields.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Model helpers | Pending | — | — | |
| 2 | Test | Pending | — | — | |
| 3 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192115_01_scripts_agent_shared_health_models.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192115_02_tests_agent_shared_test_mcp_health_interpretation.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191427_agentshared002_fix-health-detail-truncation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191733
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/agent/shared/health_models.py`, `tests/agent/shared/test_mcp_health_interpretation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/shared/health_models.py` | 1 | AC-1 | `tests/agent/shared/test_mcp_health_interpretation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/shared/health_models.py` | 1 | AC-2 | `tests/agent/shared/test_mcp_health_interpretation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/shared/test_mcp_health_interpretation.py` | 2 | AC-1 | `tests/agent/shared/test_mcp_health_interpretation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192115 -->

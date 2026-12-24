## Goal
- Agent startup code is split into smaller functions and uses Python idiom, unchanged in behavior.

## Priority
Medium

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `_build_model(**fields: Any)` (arbitrary model fields); `client_kwargs: Any` (passed through to httpx); `validate_section_fields(section: Any)` (validators accept different section types).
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
| `scripts/agent/http_lifecycle.py` | Refactor http_lifecycle.py | Use `contextlib.suppress` when closing the stderr handle. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_command_validator.py` | Refactor http_lifecycle_command_validator.py | Use `pathlib` for the file, name, and stat checks. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_launch_spec.py` | Refactor http_lifecycle_launch_spec.py | Use `pathlib` for the stat and absolute-path checks. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_process_terminator.py` | Refactor http_lifecycle_process_terminator.py | Split `terminate_with_timeout` into the no-pgid, SIGTERM, wait, and SIGKILL steps. Use `contextlib.suppress` around `poll()`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Refactor http_lifecycle_shutdown_coordinator.py | Use `contextlib.suppress` when restoring SIGINT. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Refactor http_lifecycle_stderr_log_manager.py | Use `pathlib` for directory, size, open, remove, and listing operations. Chain the `OSError` cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Refactor http_lifecycle_health_checker.py | Use `HTTPStatus.OK`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/production_config_validator.py` | Refactor production_config_validator.py | Split `validate` into one check function per rule group. Name the range bounds. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/config_outcome_classification.py` | Refactor config_outcome_classification.py | Use comprehensions for the two accumulation loops. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/config_reload.py` | Refactor config_reload.py | Split the candidate and prepare phases of `apply_config_dict` into helpers. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/config_section_reload.py` | Refactor config_section_reload.py | Split `prepare_validated_section` into field collection and validation helpers. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/config_validators.py` | Refactor config_validators.py | Use `PurePath.is_absolute` for the two absolute-path checks. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/workflow_schema.py` | Refactor workflow_schema.py | Use `pathlib` for the existence check. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/startup.py` | Refactor startup.py | Use `contextlib.suppress` around the cancelled task. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/startup_mcp_starter.py` | Refactor startup_mcp_starter.py | Split `start_servers` into stagger and retry helpers. Chain the start failure cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/startup_reporter.py` | Refactor startup_reporter.py | Use a generator in `lines.extend`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/agent` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/agent`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: os.stat for ownership checks and os.makedirs stay because tests replace them; os.path.realpath stays. The three Any annotations listed under Out-of-Scope stay.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_command_validator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_launch_spec.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_process_terminator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/production_config_validator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/config_outcome_classification.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/config_reload.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/config_section_reload.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/config_validators.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/workflow_schema.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/startup.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/startup_reporter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: `_build_model(**fields: Any)` (arbitrary model fields); `client_kwargs: Any` (passed through to httpx); `validate_section_fields(section: Any)` (validators accept different section types).

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor http_lifecycle.py (`scripts/agent/http_lifecycle.py`; REQ-001)
   - [x] Refactor http_lifecycle_command_validator.py (`scripts/agent/http_lifecycle_command_validator.py`; REQ-001)
   - [x] Refactor http_lifecycle_launch_spec.py (`scripts/agent/http_lifecycle_launch_spec.py`; REQ-001)
   - [x] Refactor http_lifecycle_process_terminator.py (`scripts/agent/http_lifecycle_process_terminator.py`; REQ-001)
   - [x] Refactor http_lifecycle_shutdown_coordinator.py (`scripts/agent/http_lifecycle_shutdown_coordinator.py`; REQ-001)
   - [x] Refactor http_lifecycle_stderr_log_manager.py (`scripts/agent/http_lifecycle_stderr_log_manager.py`; REQ-001)
   - [x] Refactor http_lifecycle_health_checker.py (`scripts/agent/http_lifecycle_health_checker.py`; REQ-001)
   - [x] Refactor production_config_validator.py (`scripts/agent/production_config_validator.py`; REQ-001)
   - [x] Refactor config_outcome_classification.py (`scripts/agent/services/config_outcome_classification.py`; REQ-001)
   - [x] Refactor config_reload.py (`scripts/agent/services/config_reload.py`; REQ-001)
   - [x] Refactor config_section_reload.py (`scripts/agent/services/config_section_reload.py`; REQ-001)
   - [x] Refactor config_validators.py (`scripts/agent/services/config_validators.py`; REQ-001)
   - [x] Refactor workflow_schema.py (`scripts/agent/services/workflow_schema.py`; REQ-001)
   - [x] Refactor startup.py (`scripts/agent/startup.py`; REQ-001)
   - [x] Refactor startup_mcp_starter.py (`scripts/agent/startup_mcp_starter.py`; REQ-001)
   - [x] Refactor startup_reporter.py (`scripts/agent/startup_reporter.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent -q` | No new failure | Passing at HEAD before the change |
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
| 20261224-205549_01_scripts_agent_http_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_02_scripts_agent_http_lifecycle_command_validator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_03_scripts_agent_http_lifecycle_launch_spec.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_04_scripts_agent_http_lifecycle_process_terminator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_05_scripts_agent_http_lifecycle_shutdown_coordinator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_06_scripts_agent_http_lifecycle_stderr_log_manager.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_07_scripts_agent_http_lifecycle_health_checker.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_08_scripts_agent_production_config_validator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_09_scripts_agent_services_config_outcome_classification.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_10_scripts_agent_services_config_reload.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_11_scripts_agent_services_config_section_reload.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_12_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_13_scripts_agent_services_workflow_schema.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_14_scripts_agent_startup.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_15_scripts_agent_startup_mcp_starter.py.md | 1 | Procedure | Completed | — | — |
| 20261224-205549_16_scripts_agent_startup_reporter.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205518_r2start001_startup-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-205547
- **Evidence revision**: fb87250b3e514dd4ab7751a9de2abe7707bad9a9
- **Related target files**: `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_command_validator.py`, `scripts/agent/http_lifecycle_launch_spec.py`, `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `scripts/agent/http_lifecycle_stderr_log_manager.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/production_config_validator.py`, `scripts/agent/services/config_outcome_classification.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/config_section_reload.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/workflow_schema.py`, `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_reporter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_command_validator.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_launch_spec.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_process_terminator.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_shutdown_coordinator.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_health_checker.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/production_config_validator.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/config_outcome_classification.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/config_reload.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/config_section_reload.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/config_validators.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/workflow_schema.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/startup_reporter.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-205549 -->

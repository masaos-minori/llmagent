# Refactor agent startup handling: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor agent startup handling without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/agent/http_lifecycle_process_terminator.py`: 205 C901, 205 PLR0912, 205 (terminate_with_timeout, 99 lines)
- `scripts/agent/production_config_validator.py`: 263 C901, 263 PLR0912, 263 (validate, 98 lines)
- `scripts/agent/services/config_reload.py`: 221 (apply_config_dict, 86 lines)
- `scripts/agent/services/config_section_reload.py`: 37 C901
- `scripts/agent/startup_mcp_starter.py`: 51 C901

Error handling that drops the cause or swallows an exception:
- `scripts/agent/http_lifecycle_stderr_log_manager.py`: 86 B904
- `scripts/agent/startup_mcp_starter.py`: 107 B904

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/agent/http_lifecycle.py`: 162 SIM105
- `scripts/agent/http_lifecycle_command_validator.py`: 135 PTH113, 167 PTH119, 198 PTH113, 204 PTH116, 217 PTH116, 241 PTH116, 257 PTH116
- `scripts/agent/http_lifecycle_launch_spec.py`: 73 PTH116, 101 PTH117
- `scripts/agent/http_lifecycle_process_terminator.py`: 99 SIM105
- `scripts/agent/http_lifecycle_shutdown_coordinator.py`: 233 SIM105
- `scripts/agent/http_lifecycle_stderr_log_manager.py`: 84 PTH103, 115 PTH123, 158 PTH202, 165 PTH123, 165 PTH123, 198 PTH107, 207 PTH119, 210 PTH208, 210 PTH120
- `scripts/agent/services/config_outcome_classification.py`: 86 PERF401, 121 PERF401
- `scripts/agent/services/config_validators.py`: 459 PTH117, 662 PTH117
- `scripts/agent/services/workflow_schema.py`: 72 PTH110
- `scripts/agent/startup.py`: 140 SIM105
- `scripts/agent/startup_reporter.py`: 119 PERF401

Magic numbers to name:
- `scripts/agent/http_lifecycle_health_checker.py`: 266 PLR2004
- `scripts/agent/production_config_validator.py`: 234 PLR2004, 319 PLR2004, 319 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/agent/config_section_builders.py`: 199 ANN401
- `scripts/agent/http_lifecycle_health_checker.py`: 228 ANN401
- `scripts/agent/services/config_field_registry.py`: 521 ANN401
- `scripts/agent/services/config_section_reload.py`: 40 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/agent/config_section_builders.py`
- `scripts/agent/http_lifecycle.py`
- `scripts/agent/http_lifecycle_command_validator.py`
- `scripts/agent/http_lifecycle_health_checker.py`
- `scripts/agent/http_lifecycle_launch_spec.py`
- `scripts/agent/http_lifecycle_process_terminator.py`
- `scripts/agent/http_lifecycle_shutdown_coordinator.py`
- `scripts/agent/http_lifecycle_stderr_log_manager.py`
- `scripts/agent/production_config_validator.py`
- `scripts/agent/services/config_field_registry.py`
- `scripts/agent/services/config_outcome_classification.py`
- `scripts/agent/services/config_reload.py`
- `scripts/agent/services/config_section_reload.py`
- `scripts/agent/services/config_validators.py`
- `scripts/agent/services/workflow_schema.py`
- `scripts/agent/startup.py`
- `scripts/agent/startup_mcp_starter.py`
- `scripts/agent/startup_reporter.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205518
- **Related target files**: `scripts/agent/config_section_builders.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_command_validator.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/http_lifecycle_launch_spec.py`, `scripts/agent/http_lifecycle_process_terminator.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `scripts/agent/http_lifecycle_stderr_log_manager.py`, `scripts/agent/production_config_validator.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_outcome_classification.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/config_section_reload.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/workflow_schema.py`, `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_reporter.py`

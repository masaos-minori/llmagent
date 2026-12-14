# Remove dead startup-validation code and make its logger module-level

## Priority
Low

## Summary
Delete the uncalled `_record_drift_check_failure()` helper from `scripts/agent/startup_validation.py` and move that module's `check_services()`-local `Logger` construction to module level, matching the other startup modules.

## Background
`StartupValidationPipeline` was extracted from `StartupOrchestrator._check_services()` during the startup separation (`issues/done/20260831-155933_refactor_008_startup_separation.md`). During the same extraction, `check_config()` inlined the routing-drift failure message, leaving the extracted helper behind. `issues/done/20260909-130343_startup06_prompt_setup_logger_is_method_local_unpatchable.md` fixed exactly this logger pattern in `startup_prompt_setup.py`; `startup_validation.py` still has it.

## Problem
- `_record_drift_check_failure()` (line 57) has zero callers in `scripts/` and `tests/` (Explicit in code, Confidence: High). The live path adds the same fatal message inline in `check_config()`.
- `check_services()` builds its logger inside the method body (`from shared.logger import Logger` at line 243, `logger = Logger(__name__, "/opt/llm/logs/agent.log")` at line 245), while `startup.py:39` and `startup_reporter.py:22` construct their loggers at module level. The method-local logger is unpatchable from tests and inconsistent with the sibling modules.

## Reason for Change
Dead code misleads readers about which path owns the drift-failure record, and the method-local logger is the known unpatchable pattern this repository already removed once.

## Implementation Intent
Delete the helper. Import `Logger` at module top and create one module-level `logger` in `startup_validation.py`; have `check_services()` and any other internal users reference it.

## Target Files or Areas
- `scripts/agent/startup_validation.py` (`_record_drift_check_failure`, `check_services` logger)
- `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py` (patch targets if they patch the pipeline's logger)

## Required Changes
- Delete `_record_drift_check_failure()`.
- Add `from shared.logger import Logger` at module level and `_logger`-free module-level `logger = Logger(__name__, "/opt/llm/logs/agent.log")` (name it `logger`, matching the sibling startup modules).
- Remove the in-method import and in-method logger construction from `check_services()`.

## Constraints
- The inline fatal message recorded by `check_config()` for drift-check failures must stay byte-identical.
- Module-level logger name `logger` (the `rules/coding.md` logger convention exemption form); do not rename it `_logger`.
- Tests that patch `agent.startup_validation` logger behavior must keep working after the move.

## Acceptance Criteria
- `rg "_record_drift_check_failure"` returns nothing in the repository.
- `startup_validation.py` constructs its `Logger` exactly once, at module level.
- Startup validation tests pass, including the config-stage drift-failure severity tests.

## Testing Expectations
- No new test behavior required; existing `tests/agent/test_startup.py` config-stage tests and `tests/agent/test_startup_severity_classification.py` pass.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on the file.

## Documentation Impact
None required: no documented behavior changes.

## Out of Scope
- Consolidating the `"/opt/llm/logs/agent.log"` path literal itself (separate issue).
- Any change to the validation pipeline's stage order or severity classification.

## Dependencies
- `issues/20261214-092811_startuprev005_centralize-agent-log-path.md` should land after this issue so the centralization sees a single module-level construction per file.

## Unresolved Questions
- N/A: none.

## AI Implementation Instruction
Delete-and-move only: no message-text edits, no logging port change (keep `shared.logger.Logger` for this module). Verify the drift failure still gets its fatal record via the inline path in `check_config()` before deleting the helper.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092810
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`

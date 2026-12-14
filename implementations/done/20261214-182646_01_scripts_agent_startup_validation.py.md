## Goal
`REQ-001`, `REQ-002`, `REQ-003`: delete the uncalled `_record_drift_check_failure()` helper and move the logger built inside `check_services()` to one module-level `logger`, with no change to any message or severity.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev005 Plan on this file; this document lands first and that Plan then replaces only the path argument of the module-level construction.
- Nothing outside `scripts/`, `tests/`, `tools/`, `docs/` reads `_record_drift_check_failure` (a repository-wide search found only archived implementation documents); re-run the scan before deleting.
- The live drift-failure message differs from the dead helper's text (`Routing tier drift check failed: {exc}` versus `Routing drift check failed: {exc}`); the live one is untouched and no test or doc asserts the helper's wording.

## Design decisions
- Name the module-level logger `logger` (the `rules/coding.md` convention), matching `scripts/agent/startup.py` and `scripts/agent/startup_reporter.py`.
- Keep `shared.logger.Logger` as the port; no switch to `logging.getLogger`.

## Alternatives considered
N/A: the Plan's Design section records that no alternative applies to a delete-and-move change.

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
Delete one private function, add a module-level import and logger, and remove the in-method import and construction, all in `scripts/agent/startup_validation.py`.

### Method
1. Run `rg "_record_drift_check_failure" scripts tests tools docs`; expect only the definition. Stop and report if a caller appears.
2. Delete the function `_record_drift_check_failure` (signature, docstring and the two statements that build `message` and call `pipeline.add_fatal("routing_drift", message)`).
3. Add `from shared.logger import Logger` to the top import block, next to the existing `shared.component_mandatoriness` import (ruff isort places it).
4. Add the module-level statement `logger = Logger(__name__, "/opt/llm/logs/agent.log")` after the imports (and after any `TYPE_CHECKING` block), before the first function.
5. In `StartupValidationPipeline.check_services`, delete the lines `from shared.logger import Logger` and `logger = Logger(__name__, "/opt/llm/logs/agent.log")` and the blank line that follows them; its two uses (`logger.warning(...)` for the RAG consistency messages) now resolve to the module-level name.

### Details
- Do not touch the inline routing-drift failure in `check_config` (`"Routing tier drift check failed: {exc}"`), any other message, the stage order, or the severity classification.
- Do not replace the path literal with a constant here (startuprev005).

## Compatibility considerations
Private helper only; no public symbol changes. The module-level logger can now be patched as `agent.startup_validation.logger`; no existing test patches the old method-local one.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/startup_validation.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup_validation.py -c pyproject.toml`; `uv run pytest tests/agent/test_startup_severity_classification.py tests/agent/test_startup.py tests/agent/shared/test_startup_validation_pipeline.py`; scans: `rg "_record_drift_check_failure" scripts tests tools docs` matches nothing; `rg -c "Logger(__name__" scripts/agent/startup_validation.py` is 1.

## Completion criteria
- `_record_drift_check_failure` no longer exists outside archived documents.
- The file constructs its `Logger` once, at module level, under the name `logger`.
- The three test files above pass with the same node count; no message text changed.

## Out of Scope
The log-path literal consolidation (startuprev005); validation stage order and severity classification; any message edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the caller scan, delete the helper, move the logger (Method 1-5) in `scripts/agent/startup_validation.py` | Completed | 20261215-075814 | 20261215-075814 | REQ-001..003 caller scan re-run: only the definition, plus two stale .pyc matches; helper deleted, module-level import and logger added after the TYPE_CHECKING block as in scripts/agent/startup.py, in-method import and construction removed; the two warning calls now resolve to the module-level name |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the scans; no test change is required | Completed | 20261215-075814 | 20261215-075824 | ruff format/check, mypy, bandit, module size, check_mock_patch_targets, generate_reference_table --check, check_docstrings, run_validation_gates all pass; scans: helper matches nothing, Logger(__name__ count is 1 at module level; the plan claim that no test change is required does not hold, tests/agent/test_startup_validation.py:93 and :372 patched shared.logger.Logger, which was effective only while the import was function-local, so both targets moved to agent.startup_validation.logger; 107 passed across the four test files, full suite 19704 passed 1 skipped; rg -c needs -F for the parenthesized pattern; mypy reports 4 pre-existing arg-type errors in that test file, unchanged by this cycle tests/agent/test_startup_validation.py is not a row of the frozen Implementation Target Files table, so the patch-target move is a discovered target recorded here rather than a row change; the plan and procedure rows that name only test_startup_severity_classification.py and test_startup.py could not see it |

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
- **Requirement ID**: `REQ-001` (dead helper), `REQ-002` (module-level logger), `REQ-003` (messages unchanged)
- **Source issue**: issues/20261214-092810_startuprev004_remove-dead-startup-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174617_startuprev004_remove-dead-startup-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-182646
- **Related target files**: `scripts/agent/startup_validation.py`

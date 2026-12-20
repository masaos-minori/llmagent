## Goal
- Delete the uncalled `_record_drift_check_failure()` helper from `scripts/agent/startup_validation.py` and replace the `Logger` that `check_services()` builds inside its body with one module-level `logger`, matching `scripts/agent/startup.py` and `scripts/agent/startup_reporter.py`.

## Priority
Low

## Scope
- **In-Scope**: deleting `_record_drift_check_failure` (`scripts/agent/startup_validation.py:57-65`); adding a module-level `from shared.logger import Logger` and `logger = Logger(__name__, "/opt/llm/logs/agent.log")`; removing the in-method import and construction at `:243-245`.
- **Out-of-Scope**: consolidating the `"/opt/llm/logs/agent.log"` literal (sibling Plan startuprev005); the stage order and severity classification of the validation pipeline; any change to message texts; switching the logging port.
- **Dependencies**: The log-path centralization Plan (startuprev005) lands after this Plan, so it sees one module-level construction in `scripts/agent/startup_validation.py`. No open dependency blocks this Plan.

## Background
`StartupValidationPipeline` was extracted from `StartupOrchestrator._check_services()` during the startup separation. The extraction left the drift-failure helper behind and kept the logger method-local, the pattern already removed from `scripts/agent/startup_prompt_setup.py`.

## Problem
Confirmed in Step 3: `_record_drift_check_failure` is defined at `:57` and referenced nowhere else in `scripts/`, `tests/` or `docs/` (only in archived `implementations/done/` text). `check_services()` imports `Logger` at `:243` and builds the logger at `:245`; its two uses are `:335` and `:349`. Step 2 correction: the Issue says the live path adds "the same fatal message" inline, but the live text at `:236` is `Routing tier drift check failed: {exc}` while the dead helper's text is `Routing drift check failed: {exc}`; they are not identical. The deletion is still safe: no test or doc asserts the helper's wording, and the live `except` branch in `check_config()` (`:219-237`) is untouched.

## Reason for Change
Dead code misleads readers about which path owns the drift-failure record, and a method-local logger cannot be patched from tests.

## Implementation Intent
Delete the helper and its docstring, move the import to the module top next to the other `shared` imports, create the single module-level `logger`, and leave every `logger.*` call and message as is.

## Requirements
- `REQ-001`: `_record_drift_check_failure` no longer exists anywhere outside archived documents.
- `REQ-002`: `scripts/agent/startup_validation.py` constructs its `Logger` exactly once, at module level, under the name `logger`; `check_services()` has no local import or construction.
- `REQ-003`: The live drift-failure record in `check_config()` (`Routing tier drift check failed: {exc}`, fatal, `routing_drift`) and all other messages stay byte-identical.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Delete the dead helper; move the logger to module level | `REQ-001`, `REQ-002`, `REQ-003` | `REQ-001`, `REQ-002`, `REQ-003` / AC-1, AC-2, AC-3 | Helper `:57-65` has no caller; logger built at `:245`, used at `:335`, `:349`; live drift message `:236` (checked in Step 3) | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_startup_severity_classification.py` | Config-stage drift-failure severity tests must pass unchanged; confirms no Logger patch target | `REQ-003` |
| `tests/agent/test_startup.py` | Config-stage tests; no patch of `Logger` or the pipeline logger found | `REQ-002` |
| `scripts/agent/startup_reporter.py` | Reference for the module-level `logger` convention (`:22`) | `REQ-002` |
| `rules/coding.md` | Logger convention: module-level `logger` name | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg "_record_drift_check_failure" scripts tests tools docs` returns nothing.
- AC-2 (`REQ-002`): `rg -c "Logger(__name__" scripts/agent/startup_validation.py` is 1 and the match is at module level.
- AC-3 (`REQ-003`): `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` and `tests/agent/shared/test_startup_validation_pipeline.py` pass with the same node count.

## Tests
- T-001 (`REQ-001`, `REQ-003`): `tests/agent/test_startup_severity_classification.py` config-stage drift tests pass unchanged.
- T-002 (`REQ-002`): `tests/agent/test_startup.py` and `tests/agent/shared/test_startup_validation_pipeline.py` pass; `uv run mypy --no-namespace-packages` and `uv run ruff check` on the file are clean.

## Documentation Impact
N/A: no documented behavior changes (the generated reference lists only public names; the docs gate re-checks it).

## Assumptions
- Overlap judgment (Step 8b): sequencing dependency with the startuprev005 Plan on `scripts/agent/startup_validation.py`; this Plan relocates the logger to module level first, and that Plan then replaces only its path argument; no contradiction.
- Nothing outside `scripts/`, `tests/`, `docs/` reads `_record_drift_check_failure` (a `rg` over the whole repository found only archived implementation documents).
- A module-level `Logger(...)` construction at import time has no side effect that the method-local construction avoided: the sibling modules `scripts/agent/startup.py:39` and `scripts/agent/startup_reporter.py:22` already do it at import time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the module docstring-baseline row of `scripts/agent/startup_validation.py` in `tools/check_docstrings_baseline.txt` is affected | Result of the docstring checker after the edit | The edit does not touch the module docstring; run `tools/run_validation_gates.py` in the implementation phase | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify | Low: one importer (`startup.py`), helper has no caller | 12 | High (100% single author) | not applicable (rsynced) |

## Design
Path A direct verification (Step 3): importers of `agent.startup_validation` are `scripts/agent/startup.py` and tests. Validation baseline (Step 5): `uv run radon cc` for the file, `uv run vulture --min-confidence 80` and `bandit` run against it; `vulture` at confidence 80 does not report the unused private helper (private functions score 60), which is why the lint stack never saw it. **Fallout** (predictable check): module size `scripts/agent/startup_validation.py` shrinks, gate not approached; no pinned count, tool inventory or skill text is touched; `tools/check_module_size_*baseline` rows are checked by the validation gates. No test patches the logger today, so none is changed.

## Implementation steps
1. **Phase 1: Delete and move**
   - [ ] Delete `_record_drift_check_failure`, add the module-level import and `logger`, remove the in-method import and construction (`REQ-001`..`REQ-003`; `scripts/agent/startup_validation.py`)
2. **Phase 2: Validation and deployment hand-off**
   - [ ] Run the validation commands; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-003`; `scripts/agent/startup_validation.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_validation.py` | Static | `uv run ruff check scripts/agent/startup_validation.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup_validation.py -c pyproject.toml` | No findings |
| Validation pipeline tests | Unit | `uv run pytest tests/agent/test_startup_severity_classification.py tests/agent/test_startup.py tests/agent/shared/test_startup_validation_pipeline.py` | All pass |
| Dead-name scan | Static | `rg "_record_drift_check_failure" scripts tests tools docs` | No match |

## Risks
- **Risk**: A hidden caller of the helper exists (for example via `getattr`) → **Mitigation**: The scan covers `scripts/`, `tests/`, `tools/`, `docs/`; the full suite and `mypy` run in the validation plan
- **Risk**: Moving the logger to module level changes which tests can patch it → **Mitigation**: No test patches it today; the new module-level name only widens what can be patched

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the helper and move the logger in `scripts/agent/startup_validation.py` | Completed | — | 20261215-075828 | REQ-001..003 |
| 2 | Validate and hand off deploy | Completed | — | — | REQ-001..003; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-182646_01_scripts_agent_startup_validation.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092810_startuprev004_remove-dead-startup-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174617
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/startup_validation.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Problem` bullet 1, `Required Changes` row 1 | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Problem` bullet 2, `Required Changes` rows 2-3 | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` row 1; Step 2 found the two messages differ | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-182646 -->

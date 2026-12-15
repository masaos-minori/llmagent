## Goal
`REQ-001`, `REQ-003`: annotate the `ctx` parameter of `ReadinessReporter.__init__` as `AgentContext`, imported under `TYPE_CHECKING` only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev009 Plan on `scripts/agent/startup.py` (it moves `PromptSetup` here first); compatible overlap with the startuprev001, startuprev002, startuprev005 and startuprev011 Plans. Cite statements, not line numbers.
- The registry manifest and the generated reference list only top-level class names (`class PromptSetup`, `class ReadinessReporter`), not `__init__` signatures, so no regeneration row is needed (checked in this pass; the Plan expected a signature change).
- A scratch copy of this module with the annotation type-checked clean under `mypy` in the Plan's Step 3; re-run on the real file.
- The module already enables postponed annotation evaluation, so the `TYPE_CHECKING` import suffices.

## Design decisions
- Annotation and a `TYPE_CHECKING` import; no runtime import of `agent.context` is added to this module.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`scripts/agent/startup_reporter.py`

### Procedure
Edit the `TYPE_CHECKING` block, the typing import and the constructor of `scripts/agent/startup_reporter.py`.

### Method
1. In the `if TYPE_CHECKING:` block add `from agent.context import AgentContext` (isort: before `agent.shared.health_models`, after `agent.cli_view`).
2. Change `def __init__(self, ctx: Any, view: CLIView) -> None:` of `ReadinessReporter` to `def __init__(self, ctx: AgentContext, view: CLIView) -> None:`.
3. Remove `Any` from `from typing import TYPE_CHECKING, Any` if unused afterwards.

### Details
Do not change readiness aggregation or the defensive `services_required` handling. A member-access error surfaced by the stricter type is reported separately, not fixed by widening.

## Compatibility considerations
No runtime change; the tests construct the reporter with `MagicMock` contexts.

## Security considerations
N/A: annotation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/startup_reporter.py && uv run mypy --no-namespace-packages`; `uv run pytest tests/agent/test_startup_reporter.py tests/agent/test_startup.py`; `rg "agent.context" scripts/agent/startup_reporter.py` shows the import only under `TYPE_CHECKING`.

## Completion criteria
- The constructor annotates `ctx: AgentContext`; the import sits under `TYPE_CHECKING`; mypy and ruff are clean; the tests pass unchanged.

## Out of Scope
Restructuring the reporter; other `Any` annotations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `TYPE_CHECKING` import and annotate the constructor (Method 1-3) | Completed | — | — | REQ-001, REQ-003 verified: postponed annotations already enabled, the TYPE_CHECKING block had cli_view then health_models, and Any was used only by the ReadinessReporter constructor. AgentContext import added under TYPE_CHECKING after agent.cli_view as isort places it, Any removed from the typing import, constructor annotated. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | mypy, ruff, tests ruff pass, mypy green, pytest 43 passed (reporter file included), rg shows agent.context only under TYPE_CHECKING. |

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
- **Requirement ID**: `REQ-001` (type `ReadinessReporter`), `REQ-003`
- **Source issue**: issues/20261214-092816_startuprev010_type-startup-helper-ctx.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175001_startuprev010_type-startup-helper-ctx.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192321
- **Related target files**: `scripts/agent/startup_reporter.py`

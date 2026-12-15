## Goal
`REQ-002`, `REQ-003`: annotate the `ctx` parameter of the `PromptSetup` constructor as `AgentContext` in its merged home `scripts/agent/startup.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev009 Plan on `scripts/agent/startup.py` (it moves `PromptSetup` here first); compatible overlap with the startuprev001, startuprev002, startuprev005 and startuprev011 Plans. Cite statements, not line numbers.
- The registry manifest and the generated reference list only top-level class names (`class PromptSetup`, `class ReadinessReporter`), not `__init__` signatures, so no regeneration row is needed (checked in this pass; the Plan expected a signature change).
- Run after the startuprev009 procedures. If `PromptSetup` is still in `scripts/agent/startup_prompt_setup.py`, apply the same one-line edit there (Plan UNK-01) and rebase onto the merge later.
- `AgentContext` is already imported at module level in `startup.py` (used by `StartupOrchestrator`), so no new import is needed.

## Design decisions
- Annotation only; no behavior change.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`scripts/agent/startup.py`

### Procedure
Edit the `PromptSetup` constructor signature in `scripts/agent/startup.py`.

### Method
1. Confirm with `rg "class PromptSetup" scripts` where the class lives (`startup.py` after the merge).
2. Change `def __init__(self, ctx: Any, view: CLIView) -> None:` of that class to `def __init__(self, ctx: AgentContext, view: CLIView) -> None:`.
3. If `Any` is no longer used anywhere in the file, remove it from the `typing` import (`uv run ruff check` reports F401).

### Details
Do not re-widen to `Any` to silence mypy; if mypy reports a real member-access defect in `setup_prompt()` (`ctx.conv.system_prompt_name`, `ctx.conv.system_prompt_content`, `ctx.conv.replace_history`), stop and report it as a separate finding.

## Compatibility considerations
No runtime change; the tests pass `MagicMock` contexts, which satisfy any annotation at runtime, and `tests/agent` is outside the repository's mypy scope.

## Security considerations
N/A: annotation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/startup.py && uv run mypy --no-namespace-packages`; `uv run pytest tests/agent/test_startup_prompt_setup.py tests/agent/test_startup.py`; `rg "ctx: Any" scripts/agent/startup*.py` matches nothing for this class.

## Completion criteria
- The `PromptSetup` constructor annotates `ctx: AgentContext`; mypy and ruff are clean; the tests pass unchanged.

## Out of Scope
Typing any other `Any` in `scripts/agent`; restructuring `PromptSetup`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Annotate the constructor (Method 1-3) in `scripts/agent/startup.py` | Completed | — | — | REQ-002, REQ-003 verified at HEAD f17dd5318: rg confirms PromptSetup lives in startup.py (moved by startuprev009), the constructor was ctx: Any, and AgentContext was already imported at module level. Any was used only by this annotation, so it was removed from the typing import; no F401 reported. Assumptions check: the manifest and the reference list only top-level class names, so no regeneration row, confirmed by the startuprev009 generator run. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | mypy, ruff, tests ruff pass, mypy green (731 files, no member-access defect reported on setup_prompt), pytest 43 passed over test_startup_prompt_setup.py test_startup.py test_startup_reporter.py, rg ctx: Any on scripts/agent/startup*.py matches nothing. |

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
- **Requirement ID**: `REQ-002` (type `PromptSetup`), `REQ-003` (no `ctx: Any`)
- **Source issue**: issues/20261214-092816_startuprev010_type-startup-helper-ctx.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175001_startuprev010_type-startup-helper-ctx.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192321
- **Related target files**: `scripts/agent/startup.py`

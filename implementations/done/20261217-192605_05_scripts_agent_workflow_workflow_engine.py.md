## Goal
- Make `pending_timeout_minutes` a required constructor argument and delete the module-local default (`REQ-002`, `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the default constant and its comment, the parameter default and the docstring sentence that says it defaults to 10. The conversion to seconds and every other line stay. Locate by symbol: other Plans move line numbers in this file.

## Assumptions
- Owner decision recorded in the Issue (2026-12-16) and taken here: the agent configuration dataclass owns the default; the builder carries no second literal; the engine default is removed; the range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`. Execution preconditions: the flowrev007 procedures are executed first (they add engine constructions to the engine test that this sweep must see). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests, then 03 with its companion tests, then 05 with its companion tests (sweep every construction present at that time with `rg "WorkflowEngine\("`), then 07 and 08 (docs); one commit.
- Step 3a re-run at HEAD: the engine constant and default, the dataclass default, the builder literal fallback, the grant-TTL range rule and the 40 engine test lines are as the Plan lists them. Overlap judgments (Step 2): the flowrev002, 006, 007, 008 and 019 Plans edit other regions of the engine module and its test; the other flowrev Plans do not touch the config files; compatible, locate by symbol and by content.
- Reload trace (from the Plan): a reload candidate is built through the same production validator, no code assigns the live value and the engine copies it once at construction, so the key stays restart-only.


## Design decisions
- The parameter keeps its position; the only production caller already passes the keyword.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
1. Sweep the engine tests first (companion). 2. Delete the constant and comment. 3. Remove the default. 4. Rewrite the docstring paragraph.

### Method
- Delete `_DEFAULT_PENDING_TIMEOUT_MINUTES` and its comment; `pending_timeout_minutes: int,`; the docstring says the caller supplies the configured window.

### Details
- `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts tests docs` returns nothing afterwards.

### Companion test files
- `tests/agent/workflow/test_workflow_engine.py`
  - Procedure: add a module constant for the window the tests mean (10 minutes) and pass `pending_timeout_minutes=` in every `WorkflowEngine(` construction that lacks it (38 today, plus any construction other procedures add); add a test that constructing the engine without the window raises `TypeError` naming `pending_timeout_minutes`; keep the two explicit `240` and `1` tests.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q` green before and after the default is removed.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_production_config_validator.py tests/agent/test_config_builders.py tests/agent/workflow/test_workflow_engine.py -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The engine requires the window and no default remains (`REQ-002`, `REQ-006`).

## Out of Scope
- `classify_stale_pending()` and the vocabulary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Sweep the engine tests and add the TypeError test first | Completed | 20261218-183348 | 20261218-183348 | Module constant _PENDING_TIMEOUT_MINUTES = 10 after the import block; 39 constructions gained the keyword (the procedure's 38 plus the one flowrev007 added — precondition verified against current source). TypeError test added; red first (DID NOT RAISE) before the default was removed, green after. ruff format wrapped the long construction lines. |
| 2 | Delete the constant and the parameter default and rewrite the docstring | Completed | 20261218-183348 | 20261218-183348 | Constant and comment deleted; pending_timeout_minutes: int,; docstring states the caller supplies the configured window. rg returns nothing across scripts tests docs. The sole production caller (orchestrator) already passes the keyword. |
| 3 | Run the engine tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-183348 | 20261218-183348 | 45 engine tests green before and after the default removal; mypy and ruff green; gates green. |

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
- **Requirement ID**: `REQ-002`, `REQ-006`
- **Source issue**: issues/20261214-135117_flowrev017_single-pending-timeout-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-205819_flowrev017_single-pending-timeout-default.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192605
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_engine.py`
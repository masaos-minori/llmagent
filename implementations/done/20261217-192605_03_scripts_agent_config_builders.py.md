## Goal
- Make the dataclass default the only declaration: the builder fallback references it instead of a literal (`REQ-001`, `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `pending_timeout_minutes` fallback argument in the assembly function. The other literal fallbacks (grant TTL, shutdown keys) stay.

## Assumptions
- Owner decision recorded in the Issue (2026-12-16) and taken here: the agent configuration dataclass owns the default; the builder carries no second literal; the engine default is removed; the range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`. Execution preconditions: the flowrev007 procedures are executed first (they add engine constructions to the engine test that this sweep must see). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests, then 03 with its companion tests, then 05 with its companion tests (sweep every construction present at that time with `rg "WorkflowEngine\("`), then 07 and 08 (docs); one commit.
- Step 3a re-run at HEAD: the engine constant and default, the dataclass default, the builder literal fallback, the grant-TTL range rule and the 40 engine test lines are as the Plan lists them. Overlap judgments (Step 2): the flowrev002, 006, 007, 008 and 019 Plans edit other regions of the engine module and its test; the other flowrev Plans do not touch the config files; compatible, locate by symbol and by content.
- Reload trace (from the Plan): a reload candidate is built through the same production validator, no code assigns the live value and the engine copies it once at construction, so the key stays restart-only.


## Design decisions
- The class attribute of a plain-default dataclass field is readable, so no new constant or key is introduced; nothing is imported from the dedup configuration module.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/config_builders.py`

### Procedure
1. Write the companion tests first. 2. Replace the literal. 3. Run the builder tests.

### Method
- The fallback argument becomes `AgentConfig.pending_timeout_minutes` (`AgentConfig` is already imported).

### Details
- `rg -n "pending_timeout_minutes" scripts/agent/config_builders.py` shows no integer literal.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: in `TestBuildAgentConfig` beside the grant-TTL tests add: an absent key gives `AgentConfig.pending_timeout_minutes`; an explicit value is read; `build_agent_config` with `pending_timeout_minutes` set to `0` and to `-5` raises `ConfigReloadValidationError` matching `pending_timeout_minutes`.
  - Validation: `uv run pytest tests/agent/test_config_builders.py -q` green.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_production_config_validator.py tests/agent/test_config_builders.py tests/agent/workflow/test_workflow_engine.py -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The builder carries no second literal and an absent key resolves to the dataclass default (`REQ-001`, `REQ-006`).

## Out of Scope
- Hot-reload support; other keys' fallbacks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests first | Completed | 20261218-183348 | 20261218-183348 | Three tests added in TestBuildAgentConfig beside the grant-TTL tests. Finding: red first is not observable here — with procedure 01's rule in place the tests pass before the literal swap; the absent-key test pins the equality. |
| 2 | Replace the literal fallback | Completed | 20261218-183348 | 20261218-183348 | Fallback argument is AgentConfig.pending_timeout_minutes; rg shows no integer literal in the file. |
| 3 | Run the builder tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-183348 | 20261218-183348 | 118 builder tests green; mypy and ruff green; gates green. |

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-004`, `REQ-006`
- **Source issue**: issues/20261214-135117_flowrev017_single-pending-timeout-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-205819_flowrev017_single-pending-timeout-default.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192605
- **Related target files**: `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py`
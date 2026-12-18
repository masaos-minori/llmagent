## Goal
- Reject a `pending_timeout_minutes` that is not an integer or lies outside `1..1440` at config load, with a message that names the key (`REQ-003`, `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one module-level helper and one call in `ProductionConfigValidator.validate()` beside the grant-TTL rule, recorded through the validator's own error recorder. No other rule changes.

## Assumptions
- Owner decision recorded in the Issue (2026-12-16) and taken here: the agent configuration dataclass owns the default; the builder carries no second literal; the engine default is removed; the range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`. Execution preconditions: the flowrev007 procedures are executed first (they add engine constructions to the engine test that this sweep must see). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests, then 03 with its companion tests, then 05 with its companion tests (sweep every construction present at that time with `rg "WorkflowEngine\("`), then 07 and 08 (docs); one commit.
- Step 3a re-run at HEAD: the engine constant and default, the dataclass default, the builder literal fallback, the grant-TTL range rule and the 40 engine test lines are as the Plan lists them. Overlap judgments (Step 2): the flowrev002, 006, 007, 008 and 019 Plans edit other regions of the engine module and its test; the other flowrev Plans do not touch the config files; compatible, locate by symbol and by content.
- Reload trace (from the Plan): a reload candidate is built through the same production validator, no code assigns the live value and the engine copies it once at construction, so the key stays restart-only.


## Design decisions
- Same style as the grant-TTL rule: messages start with the key name and state the range; a boolean is rejected as a non-integer; an absent key reports nothing (the dataclass default applies).

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/production_config_validator.py`

### Procedure
1. Write the companion tests first and run them red. 2. Add the helper. 3. Call it from `validate()`. 4. Run the validator and builder tests.

### Method
- Helper (new) `_pending_timeout_error(value: object) -> str | None`: `None` when `type(value) is int and 1 <= value <= 1440`; otherwise `pending_timeout_minutes must be an integer` or `pending_timeout_minutes out of range 1..1440: {value!r}`.
- In `validate()`: `if "pending_timeout_minutes" in config:` call the helper and record the message when it is not None, next to the grant-TTL block.

### Details
- The key is already a valid top-level key through the dataclass field introspection.

### Companion test files
- `tests/agent/test_production_config_validator.py`
  - Procedure: after `TestProductionConfigValidatorGrantTtl` add `TestProductionConfigValidatorPendingTimeout` (new): parametrized rejection of `0`, `-5`, `1441`, `True`, `"10"` and `1.5` (each error names `pending_timeout_minutes`; the range cases contain `1..1440`), acceptance of `1`, `10` and `1440`, and an absent-key case reporting nothing.
  - Validation: `uv run pytest tests/agent/test_production_config_validator.py -q` red before the helper and green after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_production_config_validator.py tests/agent/test_config_builders.py tests/agent/workflow/test_workflow_engine.py -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Zero, negative, above-range, boolean, string and float values are rejected with the key name and the shipped value `10` and the boundaries pass (`REQ-003`, `REQ-006`).

## Out of Scope
- Other keys' rules; `config/agent.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests first and run them red | Completed | 20261218-183348 | 20261218-183348 | Red first: 6 parametrized failures before the helper, green after Step 2. Class added after TestProductionConfigValidatorGrantTtl. |
| 2 | Add the helper and its call in `validate()` | Completed | 20261218-183348 | 20261218-183348 | Helper and call as prescribed. Finding: call-site variable named pending_err because msg is already str-typed by the grant-TTL block (mypy assignment error). |
| 3 | Run the validator tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-183348 | 20261218-183348 | 69 validator tests green; mypy and ruff green; fast gates green. Detail confirmed: the key is valid through dataclass field introspection. |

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
- **Requirement ID**: `REQ-003`, `REQ-006`
- **Source issue**: issues/20261214-135117_flowrev017_single-pending-timeout-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-205819_flowrev017_single-pending-timeout-default.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192605
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`
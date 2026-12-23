## Goal
- Modify: delete the `_apply_*` functions and `_get_*_nonempty` getters and rewrite the module docstring.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/services/typed_validators.py`.

## Assumptions
- The overlaps with the startref001 and startref010 Plans on the config modules are compatible: they edit other statements.
- The `warnings` list of `ProductionConfigValidator.validate` stays because `ConfigValidationResult` carries it.

## Design decisions
- Path B: removes a public module function and touches seven files.
- Consumer scan (`rg -w` over `scripts`, `tools`, `tests`, `registry`, `docs`, `config`): every removed name has no consumer outside its own tests and the generated references.
- `_record` also names unrelated functions in other modules; only the validator method is removed.
- Predictable fallout check: every target shrinks; no pinned count or tool inventory changes; the generated `agent_api` block is a target row.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/services/typed_validators.py`
### Procedure
- Delete the appliers and nonempty getters (`REQ-004`; `scripts/agent/services/typed_validators.py`).
### Method
- Used only by their tests.
### Details
- Used only by their tests.
- `REQ-004`: `typed_validators.py` no longer defines any `_apply_*` function or `_get_*_nonempty` getter, and its module docstring describes only the getters.

### Companion test files
- `tests/agent/services/test_typed_validators.py`
  - Procedure: Modify: delete `TestNonemptyGetters`, `TestNonemptyAppliers`, their imports and helper data, and the docstring clause about them.
  - Validation: `uv run pytest tests/agent/services/test_typed_validators.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py`
- `uv run python tools/generate_reference_table.py --check --type agent`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`): `rg -w` over `scripts/` and `tests/` finds no removed name, except `LLM_TEMPERATURE_MAX` in `services/config_validators.py` and `_record` definitions in other modules.

## Out of Scope
- Validation rules; `LLM_TEMPERATURE_MAX` in `services/config_validators.py`; the unrelated `_record` functions in other modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-002431_startref011_dead-config-symbols.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013255_startref011_dead-config-symbols.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123902
- **Related target files**: `scripts/agent/services/typed_validators.py`, `tests/agent/services/test_typed_validators.py`

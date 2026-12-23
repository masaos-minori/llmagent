## Goal
- Regenerate the generated block so the `get_str_or_default` row is gone.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_13_reference-api-generated.md`.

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
`docs/23_agent/agent_13_reference-api-generated.md`
### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` and keep only the removal hunks (`REQ-006`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
### Method
- It is rendered from the manifest.
### Details
- It is rendered from the manifest.
- `REQ-006`: The generated API manifest and page list no removed symbol.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-2` (`REQ-006`): `uv run python tools/generate_reference_table.py --check --type agent` exits 0 and no `get_str_or_default` remains in the manifest or page.

## Out of Scope
- Validation rules; `LLM_TEMPERATURE_MAX` in `services/config_validators.py`; the unrelated `_record` functions in other modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261223-002431_startref011_dead-config-symbols.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013255_startref011_dead-config-symbols.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123902
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`

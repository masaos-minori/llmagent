## Goal
- Regenerate the generated block with the new row.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_13_reference-api-generated.md`.

## Assumptions
- Using the predicate in `restart` cannot change behavior for a real config, because `TransportType` has one member.
- The overlaps with the other lifecycle-router Plan (startref003) are compatible.

## Design decisions
- Path B: adds a public function.
- Option chosen: public function in the router. A property on `McpServerConfig` would touch the shared config model for two agent callers; importing a private name across modules is avoided.
- Consumer scan (`rg`): no test or document references either helper.
- Import direction: the starter already depends on the router, so no new layer edge.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`
### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` and keep only this symbol's hunks (`REQ-004`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
### Method
- It is rendered from the manifest.
### Details
- It is rendered from the manifest.
- `REQ-004`: The generated API manifest and page list the new public function.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (`REQ-004`): `generate_reference_table.py --check --type agent` exits 0.

## Out of Scope
- Startup modes, transports, and `shared/mcp_config.py`.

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-002428_startref008_subprocess-predicate-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013754_startref008_subprocess-predicate-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124329
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`

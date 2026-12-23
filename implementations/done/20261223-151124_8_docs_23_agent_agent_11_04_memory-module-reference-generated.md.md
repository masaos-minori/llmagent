## Goal
The generated file matches the source after the change (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`.
- Out of scope: Hand edits.

## Assumptions
- Owner decision option A (delete the dormant stage, document refusal) was adopted under the standing instruction recorded in the Plan Design.
- `InjectionValidationError` stays: `on_user_prompt` still raises it for an empty query.

## Design decisions
- Delete the stage and its pass-through parameters; `REDUCTION_ORDER` stays the single owner of the order.

## Alternatives considered
N/A: the Plan Design recorded option B and why it was rejected.

## Implementation
### Target file
`docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Procedure
Regenerate with `uv run python tools/generate_reference_table.py --manifests`; do not hand-edit.

### Method
Run the generator.

### Details
The manifest and the generated reference come from one generator run, after the code lands. Check with `uv run python tools/generate_reference_table.py --check --type agent`.

## Compatibility considerations
Generated file.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check --type agent`: no drift.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC`: no drift.

## Out of Scope
- Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-151832 | 20261223-151832 | Implemented; tests pass |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151124
- **Related target files**: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

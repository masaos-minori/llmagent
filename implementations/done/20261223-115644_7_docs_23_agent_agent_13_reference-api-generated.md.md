## Goal
The generated reference lists the new function (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_13_reference-api-generated.md`.
- Out of scope: Hand edits of generated files.

## Assumptions
- Plan order: sessref005 and sessref004 are implemented first, so the manager has no removed constructor parameters and already uses `is_ephemeral_message`.
- The Plan names the slim manager method; it is called _append_repository_reference (see row 2) so that none of the three helper names remain in the manager (AC-2).
- The module is `agent/repository_reference.py` (outside the `repository_context` package, because it reads `AgentContext`).

## Design decisions
- Move code and tests unchanged; only names, patch targets, and the failure-boundary split change.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
Regenerate with `uv run python tools/generate_reference_table.py --type agent --manifests`; do not hand-edit.

### Method
Run the generator.

### Details
Row 6 is the manifest and row 7 the guarded doc block; one command rewrites both. Check with `uv run python tools/generate_reference_table.py --check --type agent`.

## Compatibility considerations
Appended messages, recorded counters, and fail-closed behavior are identical to before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check --type agent`: no drift.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-5`: the reference check reports no drift.

## Out of Scope
- Hand edits of generated files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-120320 | 20261223-120320 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261223-003105_sessref006_extract-reference-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014737_sessref006_extract-reference-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-115644
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`

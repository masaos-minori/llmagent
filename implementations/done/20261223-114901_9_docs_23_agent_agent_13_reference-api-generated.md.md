## Goal
The generated reference lists the new function (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_13_reference-api-generated.md`.
- Out of scope: Hand edits of generated files.

## Assumptions
- Plan order: sessref005 and sessref003 are implemented first (state manager parameters, removal of the unused bulk write path).
- `is_ephemeral_message(msg)` is true when any key of `_ALL_EPHEMERAL_KEYS` is present (key presence); every production producer sets `True`, so the change of semantics for a falsy value is latent.
- Both enforcement points stay: `validate_message` and the persistence filter.

## Design decisions
- One key-presence predicate next to the key set, used at all three filter sites.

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
Row 8 is the manifest and row 9 the guarded doc block; one command rewrites both. Check with `uv run python tools/generate_reference_table.py --check --type agent`.

## Compatibility considerations
Messages of existing producers are filtered as before; a message with a falsy flag value is now filtered at every site.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-115301 | 20261223-115301 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-115301 | 20261223-115301 | Implemented; gates and tests/agent pass |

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
- **Source issue**: issues/20261223-003103_sessref004_single-ephemeral-predicate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014711_sessref004_single-ephemeral-predicate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-114901
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`

## Goal

Add the capacity reason code to the documented closed reason-code vocabulary, keeping the shared contract as the canonical definition (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.

## Assumptions
- The Code and Meaning table in the closed-vocabulary section is the place the code belongs; the producer and consumer responsibilities do not change.

## Design decisions
- The document states the code and its meaning and keeps the shared contract module as the single definition both sides read, so the prose stays a pointer to the canonical source rather than a second definition.
- No numeric threshold appears in this document (AC-2).

## Alternatives considered
- N/A: the closed vocabulary has one documented home; no other document owns the reason codes.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
- Add the capacity code row to the Code and Meaning table.
- State that the code is emitted for a capacity-critical store by the process that owns it.
### Method
- Follow the existing table row style and the existing single-definition sentence that cites the contract module.
### Details
- The display-reason section is unchanged: the capacity code stays inside the closed vocabulary, not in the derived display string.

## Compatibility considerations
- The pinned test that asserts the exact reason-code set is Plan row 40; the document and that test must agree in the same phase.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_docs_consistency.py --domain mcp`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- The documented closed vocabulary includes the capacity code and still names the shared contract as its single definition (AC-3).

## Out of Scope
- The contract module and the health-body mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation only |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `run_validation_gates.py` |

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
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

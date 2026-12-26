## Goal
- State the extraction rules (REQ-006).

## Scope
**Release unit**: progress-marker
- The target file and its listed companions.

## Assumptions
- memlife001 Phase 1 (source order, resolution match) is in place; its ADR-gated Phase 2 does not touch this file's change.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`
### Procedure
Modify the extraction bullet, lifecycle rules, and automatic extraction paragraphs.
### Method
Describe implemented behavior only.
### Details
Leave the retention bullet for memlife001.

## Compatibility considerations
N/A: no schema change

## Security considerations
N/A: redaction still runs before sentence selection

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The overview describes one evidencing statement per message.

## Out of Scope
- The event taxonomy, rewriting stored rows, an LLM summary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-174110 | 20261226-174110 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261226-174110 | 20261226-174110 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-174110 | 20261226-174110 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-174110 | 20261226-174110 |  |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261226-152533_memextract001_memory-stored-content.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160237_memextract001_memory-stored-content.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173020
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

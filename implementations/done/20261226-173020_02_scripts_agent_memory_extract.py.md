## Goal
- Emit one primary-type event per message (REQ-002).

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
`scripts/agent/memory/extract.py`
### Procedure
Modify `_try_extract_from_message` and `extract_memories`; add `extract_indexed_memories` (new); remove `_split_content`.
### Method
Primary type by fixed priority; content is its asserting sentences, truncated once; a resumed suffix skips the turn minimum.
### Details
`extract_memories` keeps returning events; the indexed function returns (history index, event).

## Compatibility considerations
N/A: no schema change

## Security considerations
N/A: redaction still runs before sentence selection

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/memory`

## Completion criteria
- One row per message.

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261226-152533_memextract001_memory-stored-content.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160237_memextract001_memory-stored-content.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173020
- **Related target files**: `scripts/agent/memory/extract.py`

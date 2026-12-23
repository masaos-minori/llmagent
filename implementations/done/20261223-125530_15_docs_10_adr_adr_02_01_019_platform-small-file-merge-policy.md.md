## Goal
ADR-019 records the approval and the merge of the `agent/memory/types.py` candidate (REQ-003).

## Scope
**Release unit**: types-merge
- In scope: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`.
- Out of scope: Other candidates and ADR sections.

## Assumptions
- Owner decision: approve the merge of the two types into `embedding_client.py`, adopted under the owner's standing instruction recorded in the Plan Design.
- `ingestion.py` already takes both names from `embedding_client` and needs no change.

## Design decisions
- Move the two types into their only producer and delete the one-importer module (ADR-019 candidate).

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected option B.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
Under `## Implementation References`, add a per-candidate decision entry after the existing re-verification notes of the approved-candidates section.

### Method
Edit the document.

### Details
Entry text (English): the date 2026-12-23; `agent.memory.types` (fan-in 1, fan-out 0, no cycle, one production importer `agent.memory.embedding_client`) approved under the owner's standing instruction and merged into `agent/memory/embedding_client.py`; nine test imports, the manifest, and the generated reference were updated; `enums.py` and `exceptions.py` are not part of this decision. Do not edit the candidate table.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`: the ADR checkers and the validation gates pass.

## Out of Scope
- Other candidates and ADR sections.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-130049 | 20261223-130049 | Implemented; gates and tests pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-003122_memref008_merge-memory-types-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025508_memref008_merge-memory-types-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-125530
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

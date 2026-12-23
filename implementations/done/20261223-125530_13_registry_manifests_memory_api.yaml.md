## Goal
The manifest lists the two types under `embedding_client.py` (REQ-003).

## Scope
**Release unit**: types-merge
- In scope: `registry/manifests/memory_api.yaml`.
- Out of scope: Hand edits.

## Assumptions
- Owner decision: approve the merge of the two types into `embedding_client.py`, adopted under the owner's standing instruction recorded in the Plan Design.
- `ingestion.py` already takes both names from `embedding_client` and needs no change.

## Design decisions
- Move the two types into their only producer and delete the one-importer module (ADR-019 candidate).

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected option B.

## Implementation
### Target file
`registry/manifests/memory_api.yaml`

### Procedure
Regenerate with `uv run python tools/generate_reference_table.py --manifests` after the code lands.

### Method
Run the generator.

### Details
One command rewrites this manifest and the generated reference; do not hand-edit. Check with `uv run python tools/generate_reference_table.py --check --type agent`.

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
- `AC-2`: no drift.

## Out of Scope
- Hand edits.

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
- **Related target files**: `registry/manifests/memory_api.yaml`

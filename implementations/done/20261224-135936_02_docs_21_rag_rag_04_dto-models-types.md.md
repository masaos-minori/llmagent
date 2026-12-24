## Goal
Remove the removal history from the `TwoStageFetchResult` entry (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Lines 63-65 of the `TwoStageFetchResult` entry.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Leaving the history sentences: rejected (the documentation policy removes earlier-implementation descriptions).

## Implementation
### Target file
`docs/21_rag/rag_04_dto-models-types.md`

### Procedure
- Replace the sentence ``hits` is `list[RagHit]`; the HTTP-mode variant ... at config load.` by: `` `hits` is `list[RagHit]`. The removed `rag_query_service_url` key is rejected at config load by `scripts/shared/config_validator.py`.``

### Method
- Use Edit anchored on `HTTP-mode variant`.

### Details
- Keep the first sentence (`See TwoStageFetchResult ...`) unchanged.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`
- `uv run python tools/check_docs_consistency.py --domain rag`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The entry states only the element type and the config-load rejection; no `removed with` narrative remains.

## Out of Scope
- Other DTO entries.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133552_ragdoc002_rag-docs-history-narrative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134746_ragdoc002_rag-docs-history-narrative.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-135936
- **Related target files**: `docs/21_rag/rag_04_dto-models-types.md`

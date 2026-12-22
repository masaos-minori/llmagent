## Goal
Regenerate the generated agent reference page (`REQ-004`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 14.

## Design decisions
- Run the generator for the agent domain and review the diff.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
- Run `uv run python tools/generate_reference_table.py --type agent`.

### Method
- Expected change: the `scripts/agent/mdq_rag_classifier.py` rows (`:117` onward) are replaced by `scripts/agent/mode_classification.py` rows.

### Details
- No unrelated row may change except what other landed procedures already changed.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_quality.py`.

## Completion criteria
- The page is consistent with the manifest.

## Out of Scope
- Hand-written pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the page and review the diff | Completed | — | 20261222-175242 | generate_reference_table.py --type agent ran idempotently after the manifests run already updated the page. Diff: the three mdq_rag_classifier.py rows replaced by mode_classification.py rows (4 insertions / 4 deletions); no unrelated row changed. |
| 2 | Run the documentation checkers | Completed | — | 20261222-175242 | generate_reference_table.py --check No drift found; check_docs_consistency --domain agent No issues found (the earlier agent_13 warning is resolved); check_docs_quality Pass. |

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
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`

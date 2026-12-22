## Goal
Regenerate the agent API manifest so the merged module's entries replace the deleted module's (`REQ-004`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 07 and seq 09. The file is generated and never hand-edited.
- Sequencing: if other agent procedures changed the manifest earlier, their changes are part of the same regenerated file.

## Design decisions
- Run the repository generator and review the diff.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests`.

### Method
- Expected change: the three `scripts/agent/mdq_rag_classifier.py` entries (`:516-530`: `MdqRagMode`, `classify_query`, `resolve_mode`) become `scripts/agent/mode_classification.py` entries (next to the existing `classify_and_inject_mode` entry at `:557`).

### Details
- Any unrelated manifest change must be explained or the step stopped and reported.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The manifest matches the source.

## Out of Scope
- The generated page (seq 15).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifests and review the diff | Completed | — | 20261222-175242 | Ran generate_reference_table.py --manifests. Diff: the three mdq_rag_classifier.py entries (MdqRagMode, classify_query, resolve_mode) moved to mode_classification.py; no unrelated manifest change (15 insertions / 15 deletions, all the moved entries). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-175242 | generate_reference_table.py --check reports No drift found. run_validation_gates.py runs once at the end of the release unit. |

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
- **Related target files**: `registry/manifests/agent_api.yaml`

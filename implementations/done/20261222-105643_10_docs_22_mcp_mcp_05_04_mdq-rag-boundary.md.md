## Goal
Point the classifier citations at the merged module and align the validation-fallback sentence with the single vocabulary and the override rule (`REQ-004`; `REQ-007`).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 07 and seq 09.
- Docs content policy (`skills/DESIGN.md`): state the contract, not per-method plumbing.

## Design decisions
- Change only the three cited places and one sentence.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`

### Procedure
- `:94`: replace `agent/mdq_rag_classifier.py` with `agent/mode_classification.py`.
- `:106`: replace `mdq_rag_classifier.py::resolve_mode()` with `mode_classification.py::resolve_mode()`.
- `:108`: reword the validation sentence: a heuristic validation pass (`_validate_classification()` in `scripts/agent/mode_classification.py`) falls back to the RAG hint only for a classifier-derived result with no matching keyword; an explicit override (`config_mode` = `mdq` or `rag`) is not validated; classification and validation read the same keyword set.

### Method
- Edit those lines only.

### Details
- Keep the proof references in the sentence (`tests/agent/test_mode_classification.py`, `test_mdq_layer_has_no_rag_sqlite_references`).

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_consistency.py --domain mcp`.

## Completion criteria
- No citation of the deleted module remains on this page and the sentence matches the code.

## Out of Scope
- Other pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the citations and the validation sentence | Completed | — | 20261222-175048 | Files: docs/22_mcp/mcp_05_04_mdq-rag-boundary.md. Classifier citation, override-mode table row, and the validation sentence updated as specified. |
| 2 | Run the documentation checkers | Completed | — | 20261222-175048 | check_docs_quality Pass; check_docs_content_policy --strict Pass; check_docs_consistency --domain mcp Pass. |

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
- **Requirement ID**: `REQ-004`, `REQ-007`
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`

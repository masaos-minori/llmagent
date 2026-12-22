## Goal
Delete the merged module (`REQ-001`: ADR-019 approved merge; fan-in 1).

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 07: no import of this module may remain (the test import moved with it).
- ADR-019 requires the docs that cite the path to change in the same change (seq 10-13), the manifest and baseline too (seq 14-16).

## Design decisions
- Delete the file; its symbols and rationale now live in `scripts/agent/mode_classification.py`.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/mdq_rag_classifier.py`

### Procedure
- Run `rg "mdq_rag_classifier" scripts tests tools` and confirm the only hits are the docs, the manifest, and the baseline row handled by the later procedures, then remove `scripts/agent/mdq_rag_classifier.py` with `git rm`.

### Method
- Pure deletion; no replacement shim.

### Details
- If any `scripts/` or `tests/` hit remains, stop and report instead of keeping the file.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_mode_classification.py tests/agent/test_orchestrator.py -q`
- `uv run lint-imports`; `uv run python tools/scan_import_graph.py`; fast gates.

## Completion criteria
- The module is gone and nothing imports it.

## Out of Scope
- Docs, manifest, and baseline edits (seq 10-16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no import remains and delete the file | Completed | — | 20261222-174934 | rg "mdq_rag_classifier" scripts tests tools reported only the file itself and the tools/check_docstrings_baseline.txt row (seq 16). git rm scripts/agent/mdq_rag_classifier.py executed. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-174934 | 167 passed on tests/agent/test_mode_classification.py plus tests/agent/test_orchestrator.py; lint-imports Contracts: 10 kept, 0 broken; scan_import_graph: agent.mode_classification fan-in 1 fan-out 1 (agent.context), no cycles. |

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
- **Requirement ID**: `REQ-001` (module deleted), `REQ-004` (ADR-019 conditions)
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `scripts/agent/mdq_rag_classifier.py`

## Goal

Name the new generation-cleanup helpers in the existing generation-helper sentence of `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` and state what retire-all means (REQ-006), intent level only, no implementation description.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim after the file's post-freeze change: the generation-helper sentence (line 71) already lists `read_pointer()` and `write_pointer()` (the atomic pointer switch) and `cleanup_other_generations()`, without naming the temp-suffix helpers or the retire-all meaning — that is the gap this edit closes.
- `check_evidence_freshness.py` flagged this file as changed since the Plan's evidence revision; the claim was re-verified on the current text (above). No Plan correction needed.
- Cross-plan overlap: chunkrev012 also targets this page later (its Scope Dependency places it after this Plan, as does chunkrev014); this Plan's sentence lands first. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 10. Sequencing dependency, not a conflict.

## Design decisions

- Extend the existing sentence in place (Plan row: "one sentence naming the new helpers and the retire-all meaning"): helper names appear as part of the existing helper list, and retire-all is stated as behavior ("passing no generation retires every generation"), not as a code walkthrough (REQ-006).

## Alternatives considered

N/A: the Plan fixed the single-sentence scope; anything deeper (temp-file lifecycle description) is out of scope.

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
1. In the generation-helper sentence (line 71), name the two new helpers alongside the existing ones: `temp_path_for()` (the single temp-name composition) and `leftover_temp_files()` (the leftover temp files of a stem) (REQ-006).
2. State in the same sentence (or its immediate continuation) that `cleanup_other_generations()` retires every generation of the stem when called with no generation to keep (REQ-006).

### Method

Sentence-level extension of an existing sentence; keep the page's one-claim-per-sentence pattern and its existing helper-list style.

### Details

Wording must agree with the seq 01 helper names and the `keep: str | None` contract — one rule, two texts. No signature or glob details on the page.

## Compatibility considerations

No other page changes; the chunkrev012 and chunkrev014 edits to this page land later and stay separate.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (Plan phase 4).

## Completion criteria

AC-4: the page names both new helpers and the retire-all meaning at intent level, with no implementation description, and the docs gates pass.

## Out of Scope

Temp-file lifecycle detail, the splitter call sites (seq 02), the tests (seq 03), and later chunkrev012/chunkrev014 edits to this page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | Generation-helper sentence extended with temp_path_for and leftover_temp_files, and a new sentence states the retire-all meaning when called with no generation to keep. Wording agrees with the seq 01 helper names and the keep None contract. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120144 | 20261219-120144 | check_docs_consistency --domain rag and check_docs_content_policy --strict clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120144 | 20261219-120144 | This document is the documentation update |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-006` (Documentation Impact: new helper names and retire-all meaning)
- **Source issue**: issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231510
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

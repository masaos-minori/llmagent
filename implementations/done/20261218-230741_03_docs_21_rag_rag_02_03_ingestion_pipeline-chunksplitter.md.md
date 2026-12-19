## Goal

State in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` what a skip identifies (the source stem and its active generation) and that the skip decision does not read the source file (REQ-005), one sentence at intent level.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim: the section 3.1 paragraph (line 33) states the skip rule ("A rerun with `force=False` is skipped when the pointer names a generation that validates completely") without saying what the skip record identifies or that no source read happens — that is the gap this sentence closes.
- Cross-plan overlap: this page is targeted by six Frozen Plans counting this one; the chunkrev001 (3.1.1), chunkrev004 (3.1.2) and chunkrev007 (section 3.1 ownership sentence) procedures edit other sentences of the page earlier, and the chunkrev010 Scope Dependency places its edits after this Plan. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 8. Sequencing dependency, not a conflict.
- The Plan's Background correction is honored: the page says nothing about an ERROR for unreadable sources on the skip path, so nothing needs removing; the new sentence only states the no-read decision.

## Design decisions

- Extend the existing skip sentence in the section 3.1 paragraph rather than add a section (Plan row: "One sentence on what the skip identifies"); intent-level wording, no log format details.

## Alternatives considered

N/A: the Plan fixed Option 1 (drop the parse, UNK-01); the keep-the-parse alternative changes no documentation text and is out of scope.

## Implementation
### Target file
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Procedure
1. After the skip sentence in the section 3.1 paragraph (line 33), add one sentence: a skip is identified by the source stem and the active generation id, reported in the skip log record, and the skip decision reads only the pointer and the generation — not the source file (REQ-005).

### Method

Single-sentence addition; keep the paragraph's one-claim-per-sentence pattern.

### Details

Wording must agree with the seq 01 skip-branch message text (stem and generation id) — one rule, two texts.

## Compatibility considerations

No other page changes; sentences added by earlier plans (3.1.1 heading exemption, 3.1.2 overlap scope, ownership sentence) stay intact.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).
- `uv run python tools/run_validation_gates.py` — green (AC-4).

## Completion criteria

AC-4: the page states what a skip identifies and the no-read decision at intent level, and the docs gates pass.

## Out of Scope

Classification questions (UNK-02, UNK-03), the `validate_generation` cost discussion, log format details, and sections of this page edited by earlier plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | One sentence added after the skip sentence in the section 3.1 paragraph (line 33): a skip is identified by the source stem and the active generation id, which its log record names, and the skip decision reads only the pointer and the generation, not the source file. Intent level only, no log format details, one claim per sentence. |
| 2 | N/A: doc-only row, no tests added | Completed | 20261219-093841 | 20261219-093841 | N/A: doc-only row, nothing added. |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-093841 | 20261219-093841 | `check_docs_consistency.py --domain rag` and `check_docs_content_policy.py --strict` clean; full gate run green once for the run unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | This document is the documentation update; the sentence is the update itself. Earlier sentences on this page (3.1.1, 3.1.2, the chunkrev007 ownership sentence) intact. |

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
- **Requirement ID**: `REQ-005` (Documentation Impact: skip identity and no-read sentence)
- **Source issue**: issues/20261215-004508_chunkrev008_skip-path-reparse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185925_chunkrev008_skip-path-reparse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230741
- **Related target files**: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

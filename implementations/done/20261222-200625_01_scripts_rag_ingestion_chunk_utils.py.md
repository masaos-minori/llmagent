## Goal

- Qualify `merge_text_items`' first docstring sentence with the short-tail merge exemption so the contract matches its own `finalize_buffer` behavior (REQ-001), keeping the existing summary form with no behavior change and no docs page change (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- One docstring sentence in `merge_text_items`; no behavior change, no path reference added, no tests added.

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): state the exemption in prose without a docs-page path cross-reference; the issue's "point to the documented exemption" is satisfied by prose.
- Step 8b overlap judgment: `scripts/rag/ingestion/chunk_utils.py` is shared with the frozen plan `plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md`; judged compatible — that plan's callback and drop-site calls versus this document's docstring first sentence, different parts of the same function, no dependency order required.
- No test is added because a docstring change cannot be pinned behaviorally; the existing behavior pins plus the docstring checker are the validation (plan assumption).

## Design decisions

- The exemption is stated in prose, not as a doc path, to avoid creating a docstring path reference that `tools/fix_docstring_paths.py` would later have to resolve; the docs page already carries the cross-reference in the other direction.

## Alternatives considered

- N/A: single-sentence docstring change; the plan's recommended option (prose, no path) is recorded under `UNK-01`.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_utils.py`
### Procedure
- Edit the first docstring sentence of `merge_text_items` (`scripts/rag/ingestion/chunk_utils.py:96` (`merge_text_items`)) at `scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`) so the size bound reads as the general rule with the short-tail merge exemption, matching the docs page wording (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` (`max_chunk`)).
### Method
- Keep the single-line summary form, then the exemption sentence; no path or cross-reference is added to the docstring.
### Details
- The behavior the wording must match is the `finalize_buffer` callback (`scripts/rag/ingestion/chunk_utils.py:141` (`finalize_buffer`)) merge branch at `scripts/rag/ingestion/chunk_utils.py:146` (`result`), which can produce a chunk over `max_chunk` (plan's Step 2 reproduction: blocks 5/30/5, `min_chunk=10`, `max_chunk=18`, chunks 18 and 19).
- The existing short-tail sentence at `scripts/rag/ingestion/chunk_utils.py:105` (`chunk`) stays; only the first sentence is qualified.

## Compatibility considerations

- `scripts/rag/ingestion/chunk_utils.py` is 5,853 B against the 32,768 B size gate (headroom 26,915 B); one qualified sentence stays far below the gate — confirm at the gate run.
- `tests/rag/ingestion/test_chunk_utils.py` pins merge behavior through the import at `tests/rag/ingestion/test_chunk_utils.py:13` (`merge_text_items`) and stays green unmodified; no `inspect.getsource` pin on this module.

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Manual review of the docstring against `finalize_buffer` | `uv run python tools/check_docstrings.py` | AC-1, AC-2 |
| `tests/rag/ingestion/test_chunk_utils.py` | Targeted pytest (existing pins) | `uv run pytest tests/rag/ingestion/test_chunk_utils.py` | AC-2 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Confirm unmodified (constraint) | `git diff --name-only` | AC-2 |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-200625_01_scripts_rag_ingestion_chunk_utils.py.md` | clean |

## Completion criteria

- The docstring states the rule plus the exemption in the rule-plus-exemption form (AC-1); the pins stay green unmodified, `check_docstrings.py` reports no finding on the file, and the docs page is unchanged (AC-2). Diff coverage is not applicable: no executable line changes.

## Out of Scope

- The docs page wording (already correct, constraint: not edited); the code path's character-total accounting owned by plan 20261222-190235; `finalize_buffer`, `fits`, or the callback wiring; the callback work of plan 20261222-190235 row 1; no new tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Qualify the first docstring sentence with the short-tail exemption | Completed | — | 20261222-211900 | `UNK-01` pending owner confirmation; proceeds under the recommended option (prose, no path) Changed files: scripts/rag/ingestion/chunk_utils.py prose exemption added to the first sentence, matching docs-page wording (rule-plus-exemption, merged chunk can exceed max_chunk); no path reference; existing short-tail sentence kept; recorded line refs shifted +1 by the callback parameter landed earlier in the sequence (constructs verified) |
| 2 | Run the validation sequence (`rules/tool-gates.md` docstring check, targeted pytest, docs-unchanged confirmation); no tests added by this row | Completed | 20261222-211900 | 20261222-212030 | check_docstrings OK (no new violations); targeted pytest green (40 passed, pins unmodified); docs page confirmed unmodified via git diff; ruff/mypy green; no tests added per procedure; UNK-01 proceeded under recommended option (prose, no path) |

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
- **Requirement ID**: `REQ-001` (docstring states the bound as rule with the exemption), `REQ-002` (no behavior or docs change, summary form kept)
- **Source issue**: issues/20261221-052004_chunkrev005_merge-docstring-invariant.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-192111_chunkrev005_merge-docstring-invariant.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200625
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`

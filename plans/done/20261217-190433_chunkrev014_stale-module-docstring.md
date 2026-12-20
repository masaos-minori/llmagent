## Goal
- Correct the `chunk_splitter.py` module docstring and two documentation lines to the current generation-scoped artifact layout, without listing the payload keys and without changing code behavior or the docstring baseline.

## Priority
Low

## Scope
- **In-Scope**: the module docstring of `scripts/rag/ingestion/chunk_splitter.py`; `docs/21_rag/rag_01_system_overview.md` (stage table output column); `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (the sentinel name in the Japanese non-empty-content sentence).
- **Out-of-Scope**: any code behavior; `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` (registered-artifact naming, ingester batch); `ChunkJsonRaw` and `ChunkMetadata` vocabulary (chunkrev012, chunkrev007); a gate that checks docstring claims; `tools/check_docstrings_baseline.txt` (UNK-02: unchanged).
- **Dependencies**: after the chunkrev010 Plan so the docstring describes the consolidated naming vocabulary, and after the chunkrev012 Plan, which edits a neighbouring sentence of the same documentation page.
  - **Depends on**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md | phase 2 | the docstring describes the naming helpers that Plan consolidates
  - **Depends on**: plans/20261217-190300_chunkrev012_unused-chunk-vocabulary.md | phase 2 | that phase edits other sentences of the same splitter documentation page

## Background
The module docstring says the output is `{stem}-{idx:04d}.json` with a 7-key payload. The code writes generation-scoped files and the CLI description already says so.

Verified at the evidence revision (HEAD `eefad5978`):
- The docstring names `rag-src/chunk/{stem}-{idx:04d}.json` and lists seven output keys; `_build_chunk_payload` writes 17 keys (four envelope keys, eight metadata keys, `chunk_index`, `chunk_type`, `content`, `normalized_content`, `code_blocks`); the CLI description reads `{stem}-{generation_id}-{idx:04d}.json`.
- `docs/21_rag/rag_01_system_overview.md` stage table (line 84) and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (line 59, `{stem}-0000.json`) carry the old shapes; `rg` finds the three old names plus `rag_02_01` line 36, which is out of scope.
- `tools/check_docstrings.py` passes a docstring that contains an em dash anywhere; `tools/check_docstrings_baseline.txt` lists `rag/ingestion/chunk_splitter.py` as `missing separator`. Therefore a rewritten docstring without an em dash keeps that grandfathered entry unchanged, and one with an em dash would make the baseline stale and require `--update-baseline`.
- The chunkrev011 Plan edits the import block and `__init__` of the same module, not its docstring.

Step 2 corrections to the Issue's wording: the baseline entry line is 197 at HEAD (the Issue wrote 205-208), and the Issue's claim "removes the violation then update the baseline" is conditional; this Plan keeps the violation (UNK-02) so the baseline stays unchanged. The 17-key count was confirmed (13 reader-required plus 4 envelope).

## Problem
- The first text a contributor reads about the module contradicts the code and the module's own CLI description.
- Two documentation lines name the retired flat file shape and the retired sentinel name.

## Reason for Change
- A stale key list is the cheapest source of a wrong mental model of the strictest contract; a pointer to the reader cannot drift.
- Pages of the same documentation set contradict each other.

## Implementation Intent
Wording only. Rewrite the docstring (pipeline position, the three artifact kinds as name shapes, the reader as the place the key contract is enforced, no key list, no em dash), and correct the two documentation lines to the generation-scoped names.

## Requirements
- `REQ-001`: The `chunk_splitter.py` module docstring names the generation-scoped chunk file, the manifest and the active pointer in name-shape terms, agrees with the CLI description, does not enumerate payload keys, and names `read_chunk_json` as where the key contract is enforced.
- `REQ-002`: The docstring contains no em dash, so the grandfathered `missing separator` entry of `rag/ingestion/chunk_splitter.py` stays accurate and `tools/check_docstrings_baseline.txt` is unchanged.
- `REQ-003`: `docs/21_rag/rag_01_system_overview.md` shows the generation-scoped output pattern in the stage table row of `chunk_splitter.py`.
- `REQ-004`: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` names the generation-scoped sentinel (`{stem}-{generation_id}-0000.json`) in the Japanese non-empty-content sentence, with the argument unchanged.
- `REQ-005`: No code line other than the module docstring changes: `uv run pytest tests/rag/ingestion -q` passes unchanged and no key list is added to `docs/`.
- `REQ-006`: `rg -n "\{stem\}-\{idx:04d\}" scripts/rag docs` shows only the registered-artifact line owned by another batch; `rg -n "\{stem\}-0000\.json" docs` shows nothing.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Module docstring only | REQ-001, REQ-002, REQ-005; AC-1, AC-3 | Verified: stale name and 7-key list in the docstring; CLI description already correct; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Stage table output column | REQ-003; AC-2 | Verified: the row shows `{stem}-{idx:04d}.json` (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Sentinel name in one sentence | REQ-004; AC-2 | Verified: the sentence names `{stem}-0000.json` (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docstrings_baseline.txt` | The grandfathered entry for this module must stay accurate | REQ-002 |
| `tools/check_docstrings.py` | Defines the separator rule the new docstring must not trip | REQ-002 |
| `scripts/rag/ingestion/pipeline_utils.py` | Builders of the artifact names and `read_chunk_json` | REQ-001 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): the docstring reads back against the CLI description; `uv run python tools/check_docstrings.py` reports no new violation and no stale baseline entry.
- `AC-2` (REQ-003, REQ-004, REQ-006): the two documentation lines and the `rg` results match the requirements; `uv run python tools/check_docs_content_policy.py` is green.
- `AC-3` (REQ-005): `uv run pytest tests/rag/ingestion -q` passes unchanged; the diff of `scripts/rag/ingestion/chunk_splitter.py` is the docstring only.
- `AC-4` (all): `uv run ruff check`, `uv run mypy scripts`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- No new tests: nothing executable changes.
- Evidence: `check_docstrings.py` and `check_docs_content_policy.py` output before and after (grandfathered count unchanged); the ingestion test run unchanged.
- Coverage: not applicable.

## Documentation Impact
- `docs/21_rag/rag_01_system_overview.md`: the output column uses the generation-scoped pattern the ingestion page already uses. `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: the sentinel name is generation-scoped. No payload table is added to either page.

## Assumptions
- The "Pipeline position" line stays in the docstring (UNK-01), as the sibling batches left the equivalent line.
- Step 8b overlap judgments: the chunkrev001, 002, 005, 006, 007, 008, 009, 010 and 011 Plans edit other parts of `chunk_splitter.py` (this Plan edits the docstring only); the chunkrev001, 004, 007 and 012 Plans edit other sentences of `rag_02_03`; `rag_01_system_overview.md` is edited by no other Plan of this batch: compatible, with the two structured dependencies above.
- `scripts/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Keep the 'Pipeline position' line in the docstring? | Docs policy and sibling batches disagree | Recommendation recorded and taken: keep it | False |
| UNK-02 | Remove the grandfathered `missing separator` entry by adding an em dash? | Rule says the four chunk modules stay baselined unless the violation genuinely disappears | Recommendation recorded and taken: keep the violation; no baseline edit | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: docstring only | 8 | High (94% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low: one table cell | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: one name | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (three rows); docstring and documentation wording only: no boundary, data or operational change. Release units: none.

## Implementation steps
1. **Phase 1: Docstring**
   - [ ] Rewrite the module docstring of `scripts/rag/ingestion/chunk_splitter.py` (no em dash, no key list); run `uv run python tools/check_docstrings.py` and `uv run pytest tests/rag/ingestion -q` (REQ-001, REQ-002, REQ-005).
2. **Phase 2: Documentation**
   - [ ] Edit `docs/21_rag/rag_01_system_overview.md` and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; run `uv run python tools/check_docs_content_policy.py` and the `rg` checks (REQ-003, REQ-004, REQ-006).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run ruff check`, `uv run mypy scripts`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-005).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Docstring | Static | `uv run python tools/check_docstrings.py` | No new violation, baseline unchanged |
| Docs | Static and readback | `uv run python tools/check_docs_content_policy.py`; `rg` of REQ-006 | Green; matches |
| Whole change | Regression, type, lint, size, gates | `uv run pytest tests/rag/ingestion -q`; `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: an em dash in the new docstring makes the baseline entry stale → **Mitigation**: REQ-002 and the docstring check.
- **Risk**: the docstring grows `chunk_splitter.py` toward the size gate → **Mitigation**: the rewrite is about the same length as the current text; the gate is run.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Docstring | Completed | 20261219-120155 | 20261219-120155 | Docstring rewritten to generation-scoped name shapes, seven-key enumeration removed, baseline entry unchanged. |
| 2 | Documentation | Completed | 20261219-120155 | 20261219-120155 | Docs edited per procedure rows 2 and 3. |
| 3 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-233136_01_scripts_rag_ingestion_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-233136_02_docs_21_rag_rag_01_system_overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-233136_03_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004514_chunkrev014_stale-module-docstring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190433
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (docstring names file, manifest, pointer; no key list) | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Constraints (chunk modules stay in the baseline); verification found the separator rule | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (no code behavior change); Testing Expectations | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (both documentation lines use generation-scoped names) | `docs/21_rag/rag_01_system_overview.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Implementation Intent 3 (generation-scoped sentinel name) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (rg returns nothing) | N/A: verification only, no file row | 2 | AC-2 | `rg` readback of REQ-006 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-233136 -->

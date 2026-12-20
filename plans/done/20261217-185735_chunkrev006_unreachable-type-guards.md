## Goal
- Delete the two statically unreachable `isinstance` guards in `ChunkSplitter._is_markdown_source`, keep the decision order, and show the file clean under `mypy --warn-unreachable`.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/rag/ingestion/chunk_splitter.py` (`_is_markdown_source` body only); `tests/rag/ingestion/test_chunk_splitter.py` (one test for the empty-content corner that the guards never covered).
- **Out-of-Scope**: enabling `warn_unreachable` in `pyproject.toml` (22 untriaged findings repo-wide, UNK-01); retyping `ChunkDocument`; the reader's validation; the unreachable branch in `chunk_preparation.py` (ingestrev008 Plan) and in `crawl_persister.py` (crawler batch); the `assert outcome.reason is not None` invariant.
- **Dependencies**: after the chunkrev001 Plan, which rewrites the docstring of the same function.
  - **Depends on**: plans/20261217-185253_chunkrev001_heading-chunk-size-bound.md | phase 2 | that phase edits the docstring of `_is_markdown_source`; this Plan edits its body next

## Background
`_is_markdown_source(self, data: ChunkDocument)` guards `data.url` and `data.content` with `isinstance(..., str)`; `ChunkDocument.url` and `.content` are declared `str`, so the guard bodies cannot run.

Verified at the evidence revision (HEAD `eefad5978`):
- `uv run mypy --warn-unreachable scripts/rag/ingestion/` reports the two guard bodies in `chunk_splitter.py` (plus one in `chunk_preparation.py` and one in `crawl_persister.py`, owned by other Plans); `pyproject.toml` does not enable `warn_unreachable`, so CI is silent.
- The only producer of the argument is `_read_source_data` through `read_crawl_json`, which validates `url` with `_validate_str` and `content` with `_validate_str_or_empty` before the DTO exists, so a non-`str` cannot arrive.
- `TestIsMarkdownSource` covers the extension and heuristic cases; no test covers an empty `content` with the flag on (valid for a crawl artifact that has code blocks only).
- The docs state the reader validates before the DTO exists (`rag_02_07`, `rag_02_02`); no document says the splitter re-checks types.

Step 2 corrections to the Issue's wording: the line numbers drifted by two; the repo-wide count of 22 was not re-run (not needed). The empty-content corner is a real, reachable input and returns `False` today through the regex path, which the new test pins.

## Problem
- Two dead branches promise validation the splitter cannot perform; the real check lives in the reader.
- A future nullable `content` would silently keep the guards instead of forcing a visible edit.

## Reason for Change
- Dead guards make a defensive read of a model field look like house style.
- The function is also edited by the chunkrev001 Plan; editing a function with dead branches is how dead code becomes load-bearing.

## Implementation Intent
Record the mypy output before, add the empty-content test (green against current code), delete the two guards and the aliases that only served them, record the mypy output after. Keep the extension check, the flag check and the heading-count check in the same order.

## Requirements
- `REQ-001`: `_is_markdown_source` has no `isinstance` check on `data.url` or `data.content`; the extension check, the `md_index_enable` check and the heading-count check keep their order and results.
- `REQ-002`: `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` reports no error for this function (two before, none after; the output is recorded in the change description).
- `REQ-003`: A test pins that a document with empty `content` and the flag on is not Markdown (`False`), and `TestIsMarkdownSource` passes unmodified.
- `REQ-004`: `scripts/rag/models_data.py`, `scripts/rag/ingestion/pipeline_utils.py` and `pyproject.toml` are unchanged.
- `REQ-005`: Mutation check recorded as evidence: changing the heading-count comparison fails an existing or the new test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Delete two guards in `_is_markdown_source` | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | Verified: mypy `--warn-unreachable` reports both guard bodies; `ChunkDocument.url` and `.content` are `str`; the reader validates both fields (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Add the empty-content test | REQ-003, REQ-005; AC-3 | Verified: `TestIsMarkdownSource` has six tests and none with empty `content` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | `read_crawl_json` validates `url` and `content` before the DTO exists | REQ-001 |
| `scripts/rag/models_data.py` | `ChunkDocument` field types; read-only | REQ-001, REQ-004 |
| `pyproject.toml` | mypy configuration (no `warn_unreachable`) and the coverage `omit` list | REQ-002, REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "isinstance" scripts/rag/ingestion/chunk_splitter.py` shows no check on `url` or `content`.
- `AC-2` (REQ-002): `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` reports no `unreachable` error in the file (two before).
- `AC-3` (REQ-003, REQ-005): the new test passes; `TestIsMarkdownSource` and `TestEnglishMarkdownCharacterization` pass unmodified; the mutation fails a test.
- `AC-4` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-003`: `TestIsMarkdownSource.test_empty_content_with_flag_enabled_returns_false` in `tests/rag/ingestion/test_chunk_splitter.py` (flag on, URL `page.html`, `content=""`).
- Kept unmodified: the six existing tests and the Markdown characterization tests.
- Mutation check recorded as evidence: change `>=` to `>` in the heading-count comparison; `test_non_md_url_heuristic_when_flag_enabled` fails.
- Coverage: the function is covered by these tests.

## Documentation Impact
- None. No document describes the splitter as re-checking types the reader guarantees (searched `docs/21_rag`).

## Assumptions
- The reader remains the only producer of the DTO's `url` and `content` for the splitter.
- Step 8b overlap judgments: the chunkrev001 Plan edits the docstring of the same function (sequenced by the structured dependency); the chunkrev005 and chunkrev007 Plans edit the carrier function and metadata builder elsewhere in the file; the ingestrev008 Plan removes the `chunk_preparation.py` finding: compatible.
- `scripts/` and `tests/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Should `warn_unreachable` be enabled for `scripts/`? | 22 findings untriaged; a separate review | Recommendation recorded and taken: no; out of scope | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: two dead guards removed | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: one test | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A scale in effect (two files); no import, consumer, data or operational change; the guard removal cannot change behavior because the reader rejects non-`str` input first.
- Predictable fallout checks: `radon` falls; `vulture` none; module size falls.
- Release units: none.

## Implementation steps
1. **Phase 1: Test and baseline**
   - [ ] Record `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py`; add the empty-content test to `tests/rag/ingestion/test_chunk_splitter.py`; run it green (REQ-002, REQ-003).
2. **Phase 2: Remove the guards**
   - [ ] Edit `_is_markdown_source` in `scripts/rag/ingestion/chunk_splitter.py`; record the mypy output after; run the mutation check and `uv run pytest tests/rag/ingestion -q` (REQ-001, REQ-002, REQ-004, REQ-005).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Markdown detection | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green |
| Unreachable code | Static | `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` | No error |
| Whole change | Type, lint, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a non-`str` reaches the function through a path other than the reader → **Mitigation**: `rg` shows the single producer; the type annotation and mypy guard the signature.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Test and baseline | Completed | — | 20261219-093922 |  |
| 2 | Remove the guards | Completed | — | 20261219-093922 |  |
| 3 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-230120_01_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004506_chunkrev006_unreachable-type-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185735
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the two guards); confirmed by mypy and the reader's validation | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (mypy --warn-unreachable clean) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-004 | AI Implementation Instruction (do not edit models_data, pipeline_utils, pyproject) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Testing Expectations (TestIsMarkdownSource unchanged); the empty-content test is derived | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-005 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-230120 -->

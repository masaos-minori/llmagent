## Goal
- Make code, configuration comments and documentation state one rule for the heading-chunk size bound: heading sections up to `md_snippet_max_chars` are written whole even when longer than `max_chunk`, and the relation between the two keys is validated only when `md_index_enable` is true. Pin that rule with a regression test for a `.md` source with `md_index_enable = false`.

## Priority
High

## Scope
- **In-Scope** (Option 3 of the Issue, recommendation taken in UNK-01 because it is the only option that changes no written chunk file and needs no config value decision):
  - `tests/rag/ingestion/test_chunk_splitter.py`: a regression class for `.md` sources with the flag off (a section between `max_chunk` and `md_snippet_max_chars` is one `heading` chunk; a section above `md_snippet_max_chars` is split with every chunk at most `max_chunk`).
  - `scripts/rag/ingestion/chunk_splitter.py`: comment and docstring text only, stating the exemption and why the relation check is conditional.
  - `docs/21_rag/rag_05_01-configuration-reference.md` and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: the rule and its enforcement point.
- **Out-of-Scope**: Option 1 (unconditional validation, which makes the shipped 600/500 pair fail at construction) and Option 2 (bounding the heading path by `max_chunk`); both change chunk content, the generation id and force re-ingestion, and need the owner's decision on the values (UNK-01, UNK-02); re-tuning `min_chunk`, `max_chunk`, `chunk_overlap` (NC-034); `MIN_HEADING_LINES_FOR_MARKDOWN`; heading chunk count and ordering; `config/chunk_splitter.toml` (its comment already says the relation is checked only when the flag is true); ingester-side handling of oversized chunks.
- **Dependencies**: none on other Plans; later chunk Plans that move or edit `chunk_splitter.py` start from this Plan's text-only edits.

## Background
`ChunkSplitter.__init__` validates `min_chunk <= md_snippet_max_chars <= max_chunk` only when `md_index_enable` is true. The heading path runs for `.md`/`.markdown`/`.mdx` URLs whatever the flag says, emits a section as one chunk when `len(section) <= md_snippet_max_chars` and falls back to the language chunkers (capped at `max_chunk`) above it. The shipped `config/chunk_splitter.toml` has `max_chunk = 500`, `md_snippet_max_chars = 600`, `md_index_enable = false`, so a section of 501 to 600 characters becomes one chunk above `max_chunk`.

Verified at the evidence revision (HEAD `eefad5978`):
- The conditional check, the unconditional `.md` detection, the `<= md_snippet_max_chars` test and the language fallback are as the Issue states (line numbers drifted by a few lines).
- `_require_int(cfg, "md_snippet_max_chars", default=600)` supplies 600 when the key is absent, so even a config without the key reaches the same 600 versus 500 state.
- `tests/rag/ingestion/test_chunk_splitter.py` locks the unchecked case in `test_md_snippet_not_checked_when_disabled`; its `_make_splitter` helper sets `md_snippet_max_chars = 400`, and `_CRAWL_CONFIG` (used by `_make_io_splitter`) omits the key, so the io-based Markdown tests run with 600; none of their sections lies in the 501 to 600 window, so the exempt window has no test (confirmed by reading the section fixtures).
- `docs/21_rag/rag_05_01-configuration-reference.md` describes `md_snippet_max_chars` as the limit above which a section falls back to text splitting (accurate) and lists the conditional relation (accurate); `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` section 3.1.1 says the key "bounds one heading section" without saying a heading chunk can exceed `max_chunk`. Neither page says `max_chunk` is not a global ceiling, which is the gap.
- `scripts/rag/ingestion/chunk_splitter.py` is 29708 B against the 32768 B gate (headroom 3060 B): every Plan that grows it must stay small, and the module-split Plan of this batch exists for that reason. Text edits here add under 400 B.
- The generation id hashes chunk content (`compute_chunk_generation_id`); Option 3 writes identical chunk files, so no generation is retired.

Step 2 corrections to the Issue's wording: the shipped values are correct as stated; the "only size-bound assertion" claim holds (`TestCodeChunkSizeBound`); the Issue's pointer to ingester `max_chunk` consumption is not a defect of this module. The decision between the three options is the owner's; the Plan takes Option 3 (recommendation) and records Options 1 and 2 as owner alternatives with their blast radius (generation swap for every `.md` source with a 501 to 600 character section).

## Problem
- The documented chunk-size bounds read as a global ceiling, while heading chunks up to `md_snippet_max_chars` are exempt on the shipped configuration.
- No test covers a `.md` source with the flag off and a section in the exempt window, so the behavior is neither pinned nor documented.
- The conditional validation comment in `__init__` ("range-check only when the feature is enabled") does not mention that the heading path runs without the flag.

## Reason for Change
- A reviewer or operator reading the docs expects every chunk file to be at most `max_chunk`; one path breaks that silently.
- Pinning the current rule makes any later choice of Option 1 or 2 a deliberate, visible test change instead of an accidental behavior change.

## Implementation Intent
Describe and pin what the code does today, change no output. Tests first (they pass against the current code and fail if the rule is silently changed), then the comment and docstring text, then the two documentation pages. The owner may later select Option 1 or 2; the regression tests then change in the same commit as the code (UNK-01).

## Requirements
- `REQ-001`: Test (flag off, shipped-size values): a `.md`-URL document whose only section is longer than `max_chunk` and not longer than `md_snippet_max_chars` yields exactly one chunk, equal to the section, with `chunking_strategy` `heading`; the payload written by `process_all` carries `heading` for it.
- `REQ-002`: Test: a `.md`-URL section longer than `md_snippet_max_chars` is split by the language chunker and every resulting chunk is at most `max_chunk`.
- `REQ-003`: `test_md_snippet_not_checked_when_disabled` stays; the shipped-size case is cited from the new tests so the two together state the rule.
- `REQ-004`: `scripts/rag/ingestion/chunk_splitter.py` comments and docstrings state that `.md` sources use heading chunking whatever `md_index_enable` is, that a heading section up to `md_snippet_max_chars` is written whole, and that the relation to `max_chunk` is validated only when the flag is true; no executable statement changes.
- `REQ-005`: The two documentation pages state the rule (the exemption, the unconditional `.md` path, where the relation is enforced) without re-listing constants or method signatures.
- `REQ-006`: No chunk content changes: the existing byte-identical Markdown snapshot tests and the generation-id tests pass unmodified.
- `REQ-007`: Mutation check recorded as evidence: changing the heading test to `<= max_chunk` fails REQ-001; removing the language fallback fails REQ-002.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Add the heading size-rule regression class | REQ-001, REQ-002, REQ-003, REQ-006, REQ-007; AC-1, AC-2, AC-4 | Verified: no test covers the 501 to 600 window; `test_md_snippet_not_checked_when_disabled` locks the unchecked relation; `_make_io_splitter` runs with the default 600 (checked in Step 3) | itself | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Comment and docstring text only | REQ-004; AC-3 | Verified: 29708 B (headroom 3060 B); the heading path and the conditional check as described; the `__init__` comment mentions only the enabled case (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | State the exemption and the enforcement point | REQ-005; AC-3 | Verified: describes the fallback threshold and the conditional relation, not the exemption (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Section 3.1.1 states the exemption | REQ-005; AC-3 | Verified: says the key bounds one section before fallback, no statement about `max_chunk` (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/chunk_splitter.toml` | Shipped values and the relation comment; unchanged by this Plan | REQ-004, REQ-005 |
| `scripts/rag/ingestion/pipeline_utils.py` | `compute_chunk_generation_id` hashes chunk content, which is why no content may change | REQ-006 |
| `scripts/rag/ingestion/chunk_utils.py` | `_split_overlong` caps language chunks at `max_chunk` | REQ-002 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-003): a `.md` document with one section of length between `max_chunk` and `md_snippet_max_chars` and the flag off produces one `heading` chunk equal to the section, asserted on both `_build_chunk_list` and the written payload.
- `AC-2` (REQ-002): a section above `md_snippet_max_chars` produces chunks each at most `max_chunk`.
- `AC-3` (REQ-004, REQ-005): the code comments and the two pages state the same rule; no wording conditional on `md_index_enable` remains for the exemption itself; `git diff` of `chunk_splitter.py` shows comment and docstring lines only.
- `AC-4` (REQ-006, REQ-007): the existing Markdown snapshot tests pass unmodified; the two mutation checks fail as stated.
- `AC-5` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/check_contract_drift.py` clean; `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`, `REQ-002`: new class `TestMarkdownHeadingSizeRule` in `tests/rag/ingestion/test_chunk_splitter.py`, using `_make_io_splitter(tmp_path)` (flag off, default 600): a 555-character English section under a heading for a `http://example.com/page.md` document through `_build_chunk_list` and `process_all`; a section above 600 characters; assertions on content, strategy and `max_chunk`.
- Kept: `test_md_snippet_not_checked_when_disabled`, `TestIsMarkdownSource`, the Markdown snapshot and strategy-pin tests.
- Mutation checks recorded as evidence: compare against `max_chunk` instead of `md_snippet_max_chars` (REQ-001 fails); delete the fallback branch (REQ-002 fails).
- Coverage: no executable line changes in `scripts/`; `diff-cover` has nothing to measure there.

## Documentation Impact
- `docs/21_rag/rag_05_01-configuration-reference.md`: chunk-size group states that `max_chunk` bounds text and code chunks and heading sections above `md_snippet_max_chars`, that a heading section up to `md_snippet_max_chars` is written whole (so it can exceed `max_chunk` on the shipped values), that `.md` sources use heading chunking whatever the flag is, and that the relation check runs only when the flag is true.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: section 3.1.1 states the same exemption and the enforcement point.
- Intent-level wording: the rule and its enforcement point, no constant table, no line numbers.

## Assumptions
- Documenting the exemption is acceptable until the owner chooses Option 1 or 2 (UNK-01); an operator who needs a hard ceiling can set `md_snippet_max_chars` at or below `max_chunk` and enable the flag, which then validates the relation.
- Step 8b overlap judgments: later chunk Plans edit `chunk_splitter.py` at other statements and the two docs in other paragraphs; this Plan's edits are comments, docstrings and two documentation paragraphs and a new test class: compatible; the module-split Plan of this batch starts after this Plan and moves the text as it then stands.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`; comment-only edits have no runtime effect.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is `max_chunk` the ceiling for every chunk file, or only for text and code-split chunks? | Docs read as global; code enforces per path | Recommendation recorded and taken: Option 3 (document the exemption, pin it by test); Options 1 and 2 are owner alternatives that change chunk content and force a generation swap | False |
| UNK-02 | Is the shipped `md_snippet_max_chars = 600` above `max_chunk = 500` intentional? | No document states the intent | Recommendation recorded and taken: treated as intentional until the owner says otherwise; the Plan documents it | False |
| UNK-03 | How many `.md`, `.markdown` or `.mdx` sources in the current `rag-src` have a 501 to 600 character section (blast radius of Options 1 and 2)? | Not measurable from the repository | Left open; only needed if the owner selects Option 1 or 2 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: new test class | 13 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: comments and docstrings | 8 | High (94% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low: prose | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: prose | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); no production statement changes; the four Path B analyses ran and are mostly empty: no new import edge, no consumer change, no data change, no operational change (no chunk content changes, so no generation swap).
- Predictable fallout checks: `chunk_splitter.py` headroom (3060 B) stays above 2600 B after the text edits; no pinned count; the docs consistency gates read the two pages.
- Release units: none.

## Implementation steps
1. **Phase 1: Regression tests**
   - [ ] Add `TestMarkdownHeadingSizeRule` to `tests/rag/ingestion/test_chunk_splitter.py`; run it green against the current code; run the two mutation checks (REQ-001, REQ-002, REQ-003, REQ-006, REQ-007).
2. **Phase 2: Comments and docstrings**
   - [ ] Edit the comment in `ChunkSplitter.__init__` and the `_chunk_markdown_by_heading` and `_is_markdown_source` docstrings in `scripts/rag/ingestion/chunk_splitter.py`; confirm only comment and docstring lines changed (REQ-004).
3. **Phase 3: Documentation**
   - [ ] Update `docs/21_rag/rag_05_01-configuration-reference.md` and `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; run the docs gates (REQ-005).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/check_contract_drift.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs them whole (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Heading size rule | Unit and file-based | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green; mutations fail |
| Whole chunk suite | Regression | `uv run pytest tests/rag/ingestion -q` | Green; snapshots unchanged |
| Contract and size | Static | `uv run python tools/check_contract_drift.py`; `uv run python tools/check_module_size.py` | Clean |
| Whole change | Type, lint, docs | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: documenting the exemption hides a defect the owner wants fixed → **Mitigation**: the decision is recorded as UNK-01 and both alternatives are named with their cost; the tests make a later change deliberate.
- **Risk**: comment edits push `chunk_splitter.py` over the size gate → **Mitigation**: under 400 B added; `check_module_size.py` in Phase 4.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regression tests | Completed | 20261219-084959 | 20261219-084959 | TestMarkdownHeadingSizeRule green against the unchanged code (3 tests); mutation evidence in procedure 223930_02 step 3. |
| 2 | Comments and docstrings | Completed | 20261219-084959 | 20261219-084959 | Init comment and _chunk_markdown_by_heading docstring applied. |
| 3 | Documentation | Completed | 20261219-084959 | 20261219-084959 | 3.1.1 edits applied (exemption sentence + validation qualification); docs checkers clean. |
| 4 | Verification and deployment hand-off | Completed | 20261219-084959 | 20261219-102905 | Verification gates green (batch run); Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-223930_02_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-223930_03_docs_21_rag_rag_05_01-configuration-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-223930_04_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004501_chunkrev001_heading-chunk-size-bound.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185253
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`, `scripts/rag/ingestion/chunk_splitter.py`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (regression test for a .md source with the flag off); the outcome asserted is the chosen Option 3 | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Testing Expectations (assert the chosen outcome); fallback bound confirmed in chunk_utils | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-003 | Constraints (the existing test locks the unchecked case) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-006 | Constraints (chunk content is hashed into the generation id) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-007 | Testing Expectations; mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes Option 3 (state the exemption); comment text is derived | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/21_rag/rag_05_01-configuration-reference.md` | 3 | AC-3 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-223930 -->

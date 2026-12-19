## Goal

State the heading-chunk size exemption in `scripts/rag/ingestion/chunk_splitter.py` comments and docstrings (REQ-004: state the exemption, text-only), and pin the rule through the companion regression tests in `tests/rag/ingestion/test_chunk_splitter.py` (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — comment and docstring text only, no executable statement.
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — the new `TestMarkdownHeadingSizeRule` (new) class (Plan row 1, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed every Plan Background claim: the conditional relation check at `chunk_splitter.py:191` (`if md_index_enable and not (min_chunk <= md_snippet_max_chars <= max_chunk)`), the whole-section emission test `len(section) <= self._settings.md_snippet_max_chars` at `:396`, the language fallback at `:411-415`, the `default=600` supply at `:190`, and the size 29708 B (headroom 3060 B against the 32768 B gate).
- `check_evidence_freshness.py` flagged `docs/21_rag/rag_05_01-configuration-reference.md` and `scripts/rag/ingestion/pipeline_utils.py` as changed since the Plan's evidence revision; both re-verified: rag_05_01 lines 47-48 still state the conditional relation without the exemption, and `compute_chunk_generation_id` (pipeline_utils.py:117) still hashes chunk content. No Plan correction needed.
- `_CRAWL_CONFIG` in `tests/rag/ingestion/test_chunk_splitter.py` (line 632) omits `md_snippet_max_chars`, so `_make_io_splitter` runs with the default 600 versus `max_chunk` 500 (Plan claim confirmed); the `_make_splitter` unit helper sets 400 and is not used by the new class.
- Cross-plan overlaps (`chunk_splitter.py` in 11 Frozen Plans, `test_chunk_splitter.py` in 8, `rag_02_03` in 6) are sequencing dependencies, not conflicts: sibling Scope Dependencies declare they start from this Plan's text-only edits (`chunkrev006`: "after the chunkrev001 Plan, which rewrites the docstring of the same function"), and `tools/compute_plan_dependency_order.py` reports this Plan first and `Ready`.
- The existing `__init__` comment at `chunk_splitter.py:189` already cites "(REQ-004)" from a previous plan's requirement namespace (added 2026-11-19). Do not read it as this Plan's REQ-004; keep a valid reason citation when editing the comment.

## Design decisions

- Text-only change: the exemption is stated in comments and docstrings; no executable statement changes, so no chunk content, no generation-id change (REQ-004, REQ-006).
- The companion tests use `_make_io_splitter(tmp_path)` with the flag off and the default 600 so they exercise the shipped 600-versus-500 state, not a synthetic config (REQ-001, REQ-002).

## Alternatives considered

N/A: the Plan already fixed Option 3 (document plus test); Options 1 and 2 are owner alternatives recorded in the Plan's Unknowns, out of scope here.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Extend the `md_snippet_max_chars` read comment (the line above `:190`) to state both halves of the rule: `.md`/`.markdown`/`.mdx` sources use heading chunking whatever `md_index_enable` is, and a heading section up to `md_snippet_max_chars` is written whole even when longer than `max_chunk`; the range check against `max_chunk` therefore applies only when the flag is true.
2. Extend the `_chunk_markdown_by_heading` docstring: a section within `md_snippet_max_chars` becomes one chunk with no `max_chunk` cap on the heading path; sections above it fall back to the language chunkers, which cap at `max_chunk`.
3. Extend the `_is_markdown_source` docstring (`:365-366` already state the unconditional `.md` path) only if needed so the three texts agree; do not remove the existing sentences.

### Method
Comment and docstring edits only; no rename, no statement change, no new import. Keep the added text under 400 B so the module stays well inside the 32768 B gate (Plan Design: headroom 3060 B must stay above 2600 B).

### Details
- Enforcement points to cite in the texts: the conditional check at `:191` and the emission test at `:396`; keep the wording independent of `md_index_enable` for the exemption itself (AC-3).
- The fallback branch (`lang == "ja"` versus `_chunk_english`, `:411-415`) is capped at `max_chunk` through `chunk_utils._split_overlong`; do not restate constants or signatures in the docs pages (REQ-005 applies to seq 03/04, not here).

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: Add `TestMarkdownHeadingSizeRule` (new) using `_make_io_splitter(tmp_path)` (flag off, default 600): a `http://example.com/page.md` document whose single heading section is a 555-character English body (between `max_chunk` 500 and 600) must yield exactly one chunk equal to the section with `chunking_strategy` `heading` from `_build_chunk_list`, and the `process_all` payload must carry `heading` (REQ-001, AC-1); a section above 600 characters must yield chunks each at most `max_chunk` (REQ-002, AC-2). Keep `test_md_snippet_not_checked_when_disabled` and the Markdown snapshot and strategy-pin tests untouched (REQ-003, REQ-006).
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green, then the two mutation checks with evidence recorded and restore: comparing against `max_chunk` instead of `md_snippet_max_chars` at `:396` fails the REQ-001 test; deleting the fallback branch fails the REQ-002 test (REQ-007, AC-4).

## Compatibility considerations

`git diff scripts/rag/ingestion/chunk_splitter.py` must show comment and docstring lines only (AC-3); chunk bytes are unchanged, so no generation is retired (REQ-006). The two docs pages are updated by sibling procedures (seq 03, 04) of this Plan.

## Security considerations

N/A: no trust-boundary, I/O, or config behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green; mutation checks fail as stated (Plan Validation plan).
- `uv run pytest tests/rag/ingestion -q` — green; Markdown snapshots unchanged.
- `uv run python tools/check_module_size.py` and `uv run python tools/check_contract_drift.py` — clean.
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/run_validation_gates.py` — green.

## Completion criteria

- AC-1, AC-2: the new class is green and asserts the exempt-window and the fallback cap.
- AC-3: the three texts state one rule with no `md_index_enable`-conditional wording for the exemption, and the diff shows text lines only.
- AC-4: existing Markdown snapshot tests pass unmodified; both mutation results recorded.

## Out of Scope

Options 1 and 2 (any behavior change or config-value decision), re-tuning `min_chunk`/`max_chunk`/`chunk_overlap` (NC-034), the docs pages (seq 03, 04), and `config/chunk_splitter.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | Init comment at the size-rule check and the _chunk_markdown_by_heading docstring applied. Finding: the heading path tags triples with chunk_type 'text', not '' (the test initially asserted '' and failed; corrected). |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-084959 | 20261219-084959 | TestMarkdownHeadingSizeRule (3 tests) green. Fixture uses a 561-char multi-sentence section; single-sentence sections would not split under the language fallback, so a multi-sentence fixture is required to distinguish the emission test. Stored content is the stripped section. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | Mutations recorded and restored: comparing against max_chunk at the whole-section test failed 2 tests; bypassing the fallback (single chunk) failed the above-cap test. Full gate run once for the batch: all pass; first pytest run reported Fail, direct rerun fully green (20150 passed, known flaky). diff-cover 90% pass. ruff/mypy/module-size clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by sibling procedures seq 03 and seq 04. |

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
- **Requirement ID**: `REQ-004` (state the exemption, text-only); via the companion row also `REQ-001` (regression test, flag off), `REQ-002` (fallback cap), `REQ-003` (unchecked case stays), `REQ-006` (no chunk content change), `REQ-007` (mutation evidence)
- **Source issue**: issues/20261215-004501_chunkrev001_heading-chunk-size-bound.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185253_chunkrev001_heading-chunk-size-bound.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-223930
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`

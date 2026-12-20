## Goal
- Delete the branches and `or ""` fallbacks downstream of `read_chunk_json` that the strict reader makes unreachable or no-ops, keep the one check that is live (an empty `normalized_content` becomes `None`), and leave the reader as the only place these field rules are written.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/chunk_grouping.py`: delete the empty-url branch (`url: str = data.url or ""`, `if not url:`, its warning and `VALIDATION_FAILED` rejection); the following invalid-url check stays.
  - `scripts/rag/ingestion/file_routing.py`: delete `chunk_data.url or ""` in the move-failure handler and in `write_error_metadata`, the always-true `if url:` and `if chunk_index_raw is not None:` guards (and the `_raw` name); keep the `source_file` conditional (an empty `source_file` is valid and is omitted from the sidecar).
  - `scripts/rag/ingestion/embedding.py`: `data.chunk_type or ""` and `data.source_file or ""` fallbacks go; the `isinstance(nc_raw, str)` test is reduced to the live part, `data.normalized_content or None` (empty string becomes `None`).
  - `scripts/rag/ingestion/chunk_preparation.py`: delete `hasattr(result, "value")` and the unreachable `else` ("unexpected result type") branch.
  - Pinning tests added before the deletions, and one statement in `rag_02_07` that the strict reader is the only place these rules are enforced.
- **Out-of-Scope**: `read_chunk_json` and its `_validate_*` helpers (unchanged; the reader is not weakened); the parse-once restructuring (ingestrev001); a runtime guard for hand-edited artifacts (an artifact-trust policy decision, UNK-01); `chunk_splitter.py`'s own `ChunkDocument` use; the `ChunkFactory._embed_and_store` shim (ingestrev012); `VALIDATION_FAILED` stays in the enum (produced by the size check in `embedding.py` and the invalid-url branch).
- **Dependencies**: after the ingestrev001 Plan, which injects the reader into the same three modules at the same read statements (phase 2 of that Plan edits the lines these deletions sit beside).
  - **Depends on**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md | phase 2 | that phase changes the read statements and constructors of `chunk_grouping.py`, `file_routing.py` and `embedding.py`; these deletions then apply to the final shape and add no extra boundary re-check

## Background
`read_chunk_json` (`scripts/rag/ingestion/pipeline_utils.py`) is the single producer of `ChunkDocument` on the ingestion path. `_validate_str` rejects a missing, non-string or empty value (`url`, `content`, `lang`, `chunk_type`, `chunking_strategy`, `fetched_at`); `_validate_int_non_negative` makes `chunk_index` an `int`; `_validate_nullable_str` makes `normalized_content`, `etag` and `last_modified` `str | None`; `_validate_str_or_empty` lets `source_file` be empty; `chunk_type` is restricted to `text` and `code`. `ChunkDocument` (`scripts/rag/models_data.py`, a frozen dataclass) carries those types.

Re-verified downstream sites at the evidence revision (all six exist):
- `chunk_grouping.py`: `url: str = data.url or ""` then `if not url:` with a `VALIDATION_FAILED` rejection; an empty url is already rejected by the reader as `parse_failed` in the `except ChunkFormatError` branch above it.
- `file_routing.py`: `chunk_url = chunk_data.url or ""` in the move-failure handler; in `write_error_metadata` `url = chunk_data.url or ""`/`if url:` and `chunk_index_raw`/`if chunk_index_raw is not None:`, both always true; `source_file = chunk_data.source_file or ""`/`if source_file:` is live because an empty `source_file` is valid.
- `embedding.py` `embed_and_store`: `nc_raw if isinstance(nc_raw, str) and nc_raw else None`, `data.chunk_type or ""`, `data.source_file or ""`.
- `chunk_preparation.py` `prepare`: `result.value if hasattr(result, "value") else str(result)` and the `else` that reports `unexpected result type`.

Step 2 corrections to the Issue's wording:
- Line numbers drifted (`chunk_grouping.py:93`, `file_routing.py:150` and `:304-312`, `embedding.py:96-100`, `chunk_preparation.py:56-65`); `IngestionFailureReason` is a `StrEnum` in `scripts/rag/enums.py:40`, not `scripts/rag/exceptions.py:51`.
- Site 4 is not purely dead: `nc_raw if isinstance(nc_raw, str) and nc_raw else None` also maps an empty-string `normalized_content` to `None` (the FTS trigger uses `COALESCE(normalized_content, content)`, so an empty string would index nothing). Only the `isinstance` test is dead; the empty-to-`None` mapping is behavior and stays as `data.normalized_content or None`. A test pins it first.
- The Issue's "documented grouping rejection wording" claim does not match the docs: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` already states an invalid `chunk_type` is rejected at read time (`parse_failed`) and lists the reasons without a missing-url `validation_failed`; `docs/21_rag/rag_05_04-error-handling-reference.md` carries no missing-url implication. Neither doc needs a change; `rag_02_07` gets one sentence.
- The Issue's testing expectation "a test asserting a missing-`url` payload is `parse_failed`, not `VALIDATION_FAILED`" is already met by `tests/rag/ingestion/test_chunk_grouping.py` (`test_empty_url_reports_parse_failed` and `test_empty_url_logs_warning` assert `PARSE_FAILED` and a per-file WARNING).
- The sidecar's `url` and `chunk_index` keys and the empty-`source_file` omission are already pinned in `tests/rag/ingestion/test_file_routing.py` (`test_chunk_index_is_an_int`, the `source_file=""` omission, the key-set assertion).
- The Issue says deleting the dead branches removes the last reason for the private read alias `RagIngester._read_chunk_json`; the alias is read by `ingest_url_group` for the group check, not by these branches, and is handled by the ingestrev001 Plan.
- No test reaches the `chunk_preparation.py` `else` branch: no test patches `_embed_and_store` to return a non-union value.
- `uv run mypy scripts` reports 503 source files; ingestion tests collect 530 tests at HEAD `632771286`.
- Re-verification 20261218 (all target files unchanged at HEAD except `rag_02_07`; recorded baseline corrected): `uv run mypy scripts` reports 500 source files and `tests/rag/ingestion` collects 563 tests. An empty-string case already exists as `TestEmptyNormalizedContent.test_empty_normalized_content_stored_as_null` (`test_ingester.py:1552-1562`): it pins the `chunks` insert path (COALESCE triggers in `scripts/db/schema_sql.py:60-72`) with a hand-built `PreparedChunk`, not the `embed_and_store` mapping, so the Plan's embed-level pin is still missing — but the Phase 1 test must use a different name (the recorded name collides). `rag_02_07` changed since the evidence revision only in an unrelated `ingester.toml`/`crawler.toml` wording fix; the row's claim (no trust rule on the page) holds. Anchors re-confirmed: empty-url branch at `chunk_grouping.py:93-101` with the invalid-url check at `:103-112`; `chunk_data.url or ""` at `file_routing.py:150`; `write_error_metadata` at `:268` (unreadable payload returns the envelope-only sidecar before the metadata dict, so the readable-path `url`/`chunk_index` guards at `:304-310` are always true); fallbacks at `embedding.py:94-100`; `hasattr`/unreachable `else` at `chunk_preparation.py:55-65`; `radon` confirms `FileRouter.route` C (14) and `write_error_metadata` B (7). No `prepare` reason-string test exists (the `test_rag_ingester.py:372-377` fixture mocks `prepare`'s return, it does not test it).

## Problem
- Unreachable branches read as live requirements: "url field missing", "unexpected result type", a possibly-missing `chunk_index` in the sidecar; no run can produce them.
- Each is a second statement of a rule the reader owns, so the reader's contract and the downstream re-checks can drift without a failure appearing.
- The unreachable `VALIDATION_FAILED` for a missing url inflates the apparent rejection vocabulary of grouping.
- `or ""` fallbacks on validated values silently invent data if the reader is ever relaxed, hiding the relaxation.

## Reason for Change
- Single source of validation rules is the repository's direction for this pipeline.
- After the parse-once restructuring the same values cross new boundaries; re-checks written there would multiply the dead code.
- The typed `ChunkDocument` contract is only useful if consumers trust it.

## Implementation Intent
Pin first, delete second. Add the missing pinning tests (empty `normalized_content` to `None`; the failure-reason strings produced by `ChunkFactory.prepare`) against the current code, then delete the dead statements one module at a time, running `uv run mypy scripts` and the module's tests after each. No replacement guard is added: where a check is genuinely wanted the reader already provides it, and a runtime guard for hand-edited artifacts is a policy decision outside this Plan (UNK-01, recommendation taken: do not defend downstream; the reader is the boundary). For `chunk_preparation.py` the `isinstance(result, PreparedChunk)` dispatch stays and the failure branch uses the narrowed `IngestionFailureReason` directly (`result.value`), so the union is exhausted by the type, not by a fallback string.

## Requirements
- `REQ-001`: Delete the empty-url branch of `ChunkGroupingStrategy.group` (`scripts/rag/ingestion/chunk_grouping.py`): read `url = data.url` and go straight to the invalid-url check; the docstring's `validation_failed` wording keeps naming only the invalid-url case; an empty url remains `parse_failed` through the reader.
- `REQ-002`: In `scripts/rag/ingestion/file_routing.py` replace `chunk_data.url or ""` by `chunk_data.url` in the move-failure handler and `write_error_metadata`, set `metadata["url"]` and `metadata["chunk_index"]` unconditionally for a readable payload, remove the `_raw` name, and keep the `source_file` conditional; the sidecar for a readable payload has exactly the same keys and values as before (envelope keys always; `url`, `chunk_index` always; `source_file` only when non-empty); the unreadable-payload sidecar is unchanged.
- `REQ-003`: In `scripts/rag/ingestion/embedding.py` `embed_and_store`: `normalized_content = data.normalized_content or None`, `chunk_type = data.chunk_type`, `source_file = data.source_file`; the empty-string-to-`None` mapping is preserved and pinned by a test.
- `REQ-004`: In `scripts/rag/ingestion/chunk_preparation.py` `prepare`: the failure branch becomes the `else` of the `PreparedChunk` test and uses `result.value`; `embed_failed` still increments only for `EMBEDDING_FAILED`; the unreachable "unexpected result type" branch and the `hasattr` test are deleted; the `except (...)` clause for future errors is unchanged.
- `REQ-005`: Tests added before the deletions and kept after: empty `normalized_content` yields `PreparedChunk.normalized_content is None`; `ChunkFactory.prepare` records the exact reason string (`embedding_failed`, `parse_failed`, `validation_failed`) in `failed_paths` and counts only `embedding_failed` in `embed_failed`; the existing grouping, sidecar and unreadable-sidecar tests pass unmodified.
- `REQ-006`: Mutation checks recorded as evidence: allowing an empty `url` in `_validate_str` must fail a test (the existing `test_empty_url_reports_parse_failed`); allowing `None` for `chunk_index` must fail a test (the sidecar `chunk_index` assertions); if either survives, a test is added in this Plan.
- `REQ-007`: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` states that the strict reader is the only place the chunk-field rules are enforced and downstream stages trust the returned `ChunkDocument`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Delete the unreachable empty-url branch | REQ-001; AC-1, AC-2 | Verified: `url: str = data.url or ""` and `if not url:` at `chunk_grouping.py:93-100`; the reader rejects an empty url before this point; existing tests pin `PARSE_FAILED` for an empty url (checked in Step 3) | `tests/rag/ingestion/test_chunk_grouping.py` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Modify | Delete the `or ""` fallbacks and the always-true sidecar guards; keep the `source_file` conditional | REQ-002; AC-1, AC-3 | Verified: sites at `file_routing.py:150`, `:304-310`; `source_file` conditional at `:312-314` is live; sidecar key assertions exist in `test_file_routing.py` (checked in Step 3) | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify | Drop the dead `isinstance`/`or ""` fallbacks; keep empty `normalized_content` to `None` | REQ-003; AC-1, AC-4 | Verified: `embedding.py:95-100`; `normalized_content` empty-to-`None` is live (the FTS triggers use `COALESCE(normalized_content, content)`); the ingestrev005 Plan edits the adjacent whitespace check (checked in Step 3) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/chunk_preparation.py` | Modify | Delete `hasattr` and the unreachable `else` | REQ-004; AC-1, AC-5 | Verified: `chunk_preparation.py:55-65`; `IngestionFailureReason` is a `StrEnum` (`scripts/rag/enums.py:40`); no test patches `_embed_and_store` to a non-union value (checked in Step 3) | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify | Add the empty-`normalized_content` test and the failure-reason-string test | REQ-005; AC-4, AC-5 | Verified: `test_writes_normalized_content` and `test_null_normalized_content_stored_as_null` exist near `test_ingester.py:309-330`; no embed-level empty-string case and no `prepare` reason-string test exist (corrected 20261218: a DB-level `TestEmptyNormalizedContent` case exists at `:1552-1562`; see Re-verification) | itself | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | One sentence: the strict reader is the only place the chunk-field rules are enforced | REQ-007; AC-6 | Verified: the page describes `read_chunk_json` and its envelope validation and states no trust rule for downstream stages (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | `read_chunk_json` and `_validate_*` define the guarantees; unchanged | REQ-001, REQ-002, REQ-003 |
| `scripts/rag/models_data.py` | `ChunkDocument` field types that make the deletions type-clean | REQ-002, REQ-003 |
| `scripts/rag/enums.py` | `IngestionFailureReason` is a `StrEnum` | REQ-004 |
| `tests/rag/ingestion/test_chunk_grouping.py` | Pins `PARSE_FAILED` for an empty url and the warning; must stay unmodified | REQ-001, REQ-006 |
| `tests/rag/ingestion/test_file_routing.py` | Sidecar key, `chunk_index` type and empty-`source_file` assertions that must stay unmodified | REQ-002 |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Already lists the producible reasons; read back, no edit | REQ-001 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Read back for a missing-url implication; none found, no edit | REQ-001 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001 to REQ-004): `rg -n 'or ""' scripts/rag/ingestion/chunk_grouping.py scripts/rag/ingestion/file_routing.py scripts/rag/ingestion/embedding.py` shows only fallbacks on fields the reader does not guarantee (none remain in these files) and `rg -n "hasattr\(" scripts/rag/ingestion` returns nothing.
- `AC-2` (REQ-001): no grouping rejection reason exists for a condition the reader already rejects; an empty url is `parse_failed` (existing test, unmodified).
- `AC-3` (REQ-002): the sidecar of a readable payload has the same keys and values as before, including the omission of an empty `source_file`; the unreadable-payload sidecar test passes unmodified.
- `AC-4` (REQ-003, REQ-005): an empty-string `normalized_content` yields `None` (new test, written against the old code and kept).
- `AC-5` (REQ-004, REQ-005): `ChunkFactory.prepare` records the exact reason strings and counts only `embedding_failed` as embed failures (new test); the unreachable branch is gone.
- `AC-6` (REQ-007): `rag_02_07` carries the trust sentence; `uv run python tools/run_validation_gates.py` passes.
- `AC-7` (REQ-006): both mutation checks fail at least one test, recorded.
- `AC-8` (all): `uv run mypy scripts` clean with no new `isinstance` narrowing; `uv run pytest tests/rag/ingestion -q` green with the count delta recorded; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag/ingestion` reports no new name; `diff-cover --fail-under=90`.

## Tests
- Added before the deletions (Phase 1), in `tests/rag/ingestion/test_ingester.py` next to the `_embed_and_store` tests: `test_empty_normalized_content_maps_to_none_in_prepare` (a chunk with `normalized_content=""` yields `PreparedChunk.normalized_content is None` through the real `ChunkFactory.prepare`/`embed_and_store` path; the name differs from the existing `TestEmptyNormalizedContent.test_empty_normalized_content_stored_as_null` at `:1562`, which tests the `chunks` insert with a hand-built `PreparedChunk` and not the `embed_and_store` mapping) and `test_prepare_records_failure_reason_strings` (a fake embed service returns `EMBEDDING_FAILED`, `PARSE_FAILED` and `VALIDATION_FAILED`; `failed_paths` holds `embedding_failed`, `parse_failed`, `validation_failed` and `embed_failed == 1`).
- Kept unmodified: the grouping tests (`PARSE_FAILED` for an empty url, warnings), the sidecar tests (keys, `chunk_index` is an int, empty `source_file` omitted, unreadable-payload sidecar) and the ingestion summary tests.
- Mutation checks recorded as evidence: (1) allow an empty `url` in `_validate_str` — `test_empty_url_reports_parse_failed` fails; (2) allow `None` for `chunk_index` in `_validate_int_non_negative` — the sidecar `chunk_index` assertions fail (a `KeyError` or a type failure) instead of silently dropping the key; if a mutation survives, add a test here.
- Coverage: the four changed modules are measured by `diff-cover`; the deletions remove uncovered branches.

## Documentation Impact
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` (REQ-007): the strict reader is the only place the chunk-field rules are enforced; downstream stages trust the returned `ChunkDocument`.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_04-error-handling-reference.md`: read back and left unchanged, because neither names a missing-url `validation_failed` (recorded; the Issue's premise did not hold).
- Intent-level wording; no line numbers.

## Assumptions
- The reader's guarantees are the stated contract; every deleted check is either unreachable or a no-op under them, verified site by site against the `_validate_*` helpers.
- No hand-edited or legacy artifact reaches the ingestion path other than through `read_chunk_json`, which would reject it; a different trust policy is out of scope (UNK-01).
- Removing the `or ""` fallbacks does not change a value: each target field is a non-empty or empty `str` already.
- Step 8b overlap judgments: ingestrev001 edits the read statements in the same modules (sequenced by the structured dependency); ingestrev003/004/005/007 edit other statements of `chunk_grouping.py` (the url validity condition, adjacent to the deleted branch), `embedding.py` (the whitespace check beside the deleted fallbacks) and `test_ingester.py` (different tests): compatible, any order among them; the second implementer re-reads the adjacent lines.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Does the pipeline intend to defend against hand-edited or legacy artifacts, which would justify some re-checks? | No document states an artifact-trust policy | Recommendation recorded and taken: no downstream defense; the reader is the single boundary and rejects such artifacts as `parse_failed`. Revisit only if an artifact-trust policy is written | False |
| UNK-02 | Should `write_error_metadata` keep conditional `url`/`chunk_index` keys for a future readable-but-partial payload? | No partial payload type exists | Recommendation recorded and taken: unconditional for a readable payload (the documented key rule is "payload-derived keys only when the payload is readable"); `source_file` stays conditional because empty is valid | False |
| UNK-03 | Is a runtime guard (raise) acceptable inside `ChunkFactory.prepare`, or must every failure stay a `(path, reason)` tuple? | The routing contract implies tuples | Recommendation recorded and taken: no runtime guard; the union is exhausted by its type; a future producer that returns something else fails `mypy` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Low: one branch deleted | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Low: guards deleted | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/embedding.py` | Modify | Low: fallbacks deleted | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_preparation.py` | Modify | Low: branches deleted | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: two new tests | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low: one sentence | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: six target rows across four source modules, one test module and one doc; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: no import is added; `chunk_preparation.py` keeps `IngestionFailureReason` (used for the `EMBEDDING_FAILED` test) and `PreparedChunk`; no cycle.
- Consumer scan: the four sites consume `ChunkDocument` from `read_chunk_json` only; `ChunkDocument` has one other producer (`chunk_splitter._crawl_to_chunk_document`) that feeds the splitter's own writer, not these sites.
- Data ownership: the reader owns field rules; consumers own only the decisions they take from the values.
- Error handling: reachable rejection paths are untouched (malformed JSON, missing or unknown keys, invalid `chunk_type`, empty `content`, empty url all still end as one `(path, reason)` entry, a warning and a `failed/` move with a sidecar).
- Predictable fallout checks: `radon` — each file loses branches (`FileRouter.route` is C (14) and is not touched; `write_error_metadata` and `ChunkFactory.prepare` shrink); `vulture` — no new unused name; mypy — the remaining code needs no new narrowing; module sizes shrink; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; every phase leaves the suite green.

## Implementation steps
1. **Phase 1: Pinning tests on the current code**
   - [ ] Add the empty-`normalized_content` and failure-reason-string tests to `tests/rag/ingestion/test_ingester.py`; run them green against the current code (REQ-005).
2. **Phase 2: Delete the dead branches**
   - [ ] One module at a time, with `uv run mypy scripts` and the module's tests after each: `scripts/rag/ingestion/chunk_grouping.py` (REQ-001), `scripts/rag/ingestion/file_routing.py` (REQ-002), `scripts/rag/ingestion/embedding.py` (REQ-003), `scripts/rag/ingestion/chunk_preparation.py` (REQ-004).
3. **Phase 3: Mutation checks**
   - [ ] Run both mutation checks against `scripts/rag/ingestion/pipeline_utils.py` (restored afterwards), add a test if one survives, record the results (REQ-006).
4. **Phase 4: Documentation**
   - [ ] Add the trust sentence to `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`; read back the two reference docs; run the docs gates (REQ-007).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run vulture --min-confidence 80 scripts/rag/ingestion`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-8).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_grouping.py` | Existing characterization | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` | Green, unmodified |
| `scripts/rag/ingestion/file_routing.py` | Existing sidecar tests | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` | Green, unmodified |
| `scripts/rag/ingestion/embedding.py`, `chunk_preparation.py` | Added pinning tests plus pipeline tests | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py -q` | Green; new tests pass before and after |
| Readback | Dead fallbacks gone | `rg -n 'or ""' scripts/rag/ingestion/chunk_grouping.py scripts/rag/ingestion/file_routing.py scripts/rag/ingestion/embedding.py`; `rg -n "hasattr\(" scripts/rag/ingestion` | No hit |
| Whole change | Type, lint, size, dead code, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag/ingestion`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a deleted check was the only defense for a path the reader does not cover → **Mitigation**: each guarantee was re-read in `pipeline_utils.py` per site; the mutation checks prove the reader still pins the empty url and the integer `chunk_index`; the live `normalized_content` and `source_file` behaviors are pinned first.
- **Risk**: the empty-string `normalized_content` mapping is lost in the simplification → **Mitigation**: the Plan keeps `or None` and pins it with a test written against the old code.
- **Risk**: another Plan edits the adjacent lines (ingestrev001, 003, 004, 005) → **Mitigation**: ordering and compatibility recorded; ingestrev001 sequenced by a structured dependency.
- **Risk**: mypy needs new narrowing after the deletions → **Mitigation**: mypy runs after each module; if narrowing is needed the Plan stops and reports instead of weakening the reader.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pinning tests on the current code | Completed | — | 20261218-122700 |  |
| 2 | Delete the dead branches | Completed | — | 20261218-122700 |  |
| 3 | Mutation checks | Pending | — | — | |
| 4 | Documentation | Completed | — | 20261218-122700 |  |
| 5 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-120233_01_scripts_rag_ingestion_chunk_grouping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-120233_02_scripts_rag_ingestion_file_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-120233_03_scripts_rag_ingestion_embedding.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-120233_04_scripts_rag_ingestion_chunk_preparation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-120233_05_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-120233_06_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-180645
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/chunk_preparation.py`, `tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the empty-url branch); confirmed at chunk_grouping.py, reader already rejects | `scripts/rag/ingestion/chunk_grouping.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_grouping.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (or-empty fallbacks, is-not-None guard); source_file guard is live and kept | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (embedding fallbacks); empty-to-None mapping is live, a verification finding | `scripts/rag/ingestion/embedding.py` | 2 | AC-1, AC-4 | `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes (hasattr and unreachable else); confirmed at chunk_preparation.py | `scripts/rag/ingestion/chunk_preparation.py` | 2 | AC-1, AC-5 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; missing-url parse_failed test already exists, normalized_content and reason-string tests do not | `tests/rag/ingestion/test_ingester.py` | 1 | AC-4, AC-5 | `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-007 | Documentation Impact; the other two named docs carry no missing-url claim | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (mutation checks) | N/A: verification only, no file row | 3 | AC-7 | `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-120233 -->

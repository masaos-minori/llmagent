# Plan: Map caught exceptions to IngestionFailureReason instead of raw message text

## Goal
- Make every pipeline-written `failure_reason` a typed `IngestionFailureReason` value by classifying exceptions at each catch point through one shared mapper, and move exception text to a dedicated `detail` field in the sidecar and journal.

## Priority
Medium

## Scope
- **In-Scope**: shared exception-to-reason mapper extended with the httpx branch; `detail` field in the `.error.json` sidecar metadata and the routing journal entry; `EMBEDDING_PARTIAL_FAILURE` enum member (recommended option for the Issue's owner decision); test updates for the pinned text assertions plus new per-chunk exception tests; `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` vocabulary update.
- **Out-of-Scope**: `_process_url_groups`'s catch tuple semantics; sidecar file naming; journal retention policy (Issue Out of Scope); `_write_error_sidecar`'s write-failure text reported in `sidecar_error` (not a `failure_reason` position, see AC-1).
- **Dependencies**: `ragrev015` (landed, archived issue) — the quarantine routing contract this preserves; closed, no `Depends on` bullet.

## Background
- `scripts/rag/ingestion/embedding.py` `ChunkFactory.prepare`: the result-value branch already carries typed reasons (`failed_paths.append((path, result.value))` at `scripts/rag/ingestion/embedding.py:201` (`failed_paths.append`)), but the catch branch writes raw exception text (`scripts/rag/ingestion/embedding.py:210` (`failed_paths.append`)).
- `scripts/rag/ingestion/chunk_splitter.py` already has the repository's single chunk-stage classification point: `scripts/rag/ingestion/chunk_splitter.py:117` (`_map_failure_class`) called at `scripts/rag/ingestion/chunk_splitter.py:262` (`_map_failure_class`); it lacks an httpx branch.
- `scripts/rag/ingestion/ingester.py` `ingest_url_group` tags the partial-embedding branch with the string literal at `scripts/rag/ingestion/ingester.py:478` (`embedding_partial_failure`); typed reasons flow through `scripts/rag/ingestion/ingester.py:554` (`_route_group_failed`) and `scripts/rag/ingestion/ingester.py:568` (`_build_summary`).
- `scripts/rag/ingestion/file_routing.py`: `scripts/rag/ingestion/file_routing.py:39` (`_KNOWN_NON_ENUM_REASONS`) allowlists only the literal; `scripts/rag/ingestion/file_routing.py:42` (`_is_known_reason`) resolves enum values first, so exception-text reasons fall through and `scripts/rag/ingestion/file_routing.py:217` (`_is_known_reason`) logs `Unknown ingest failure reason`; route's catch stores `str(e)` as the reason at `scripts/rag/ingestion/file_routing.py:197`.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:155` documents failures as carrying `IngestionFailureReason` values (checked in Step 2).

## Problem
- Failure counts and filters keyed on `failure_reason` cannot work when the value is exception prose (paths or URLs can appear inside it), and the `Unknown ingest failure reason` warning fires on pipeline-produced text values, converting a real signal into noise.
- Adversarial findings (Step 2):
  - The Issue's claim that `IngestionFailureReason.UNEXPECTED_FAILURE` is used only by `_process_url_groups` is disconfirmed on the current source: the existing `_map_failure_class` returns `UNEXPECTED_FAILURE` on the per-chunk path (`scripts/rag/ingestion/chunk_splitter.py:262` (`_map_failure_class`)); the `IngestUrlResult` fallback at `scripts/rag/ingestion/ingester.py:94` (`failure_reason`) is the url-group site. The plan therefore extends the existing mapper rather than creating a new classification point.
  - The `embedding_partial_failure` literal itself never triggers the warning because the allowlist at `scripts/rag/ingestion/file_routing.py:39` (`_KNOWN_NON_ENUM_REASONS`) already permits it; the warning risk comes from the exception-text paths (`scripts/rag/ingestion/embedding.py:210` (`failed_paths.append`) and `scripts/rag/ingestion/file_routing.py:197`).
  - `scripts/rag/ingestion/file_routing.py:328` (`str(e)`) is `_write_error_sidecar`'s write-failure text reported as `sidecar_error`, not a `failure_reason` position; AC-1 excludes it by scope.

## Reason for Change
- The repository's error taxonomy (`scripts/rag/enums.py`, `scripts/rag/exceptions.py`) and the documented ingestion vocabulary require typed reasons; message text belongs in a separate field.

## Implementation Intent
- One shared mapper classifies each exception at its catch point: `map_failure_class` (public) in `scripts/rag/ingestion/pipeline_utils.py`, extended with httpx errors, called from `ChunkFactory.prepare`, the route catch, and `ChunkSplitter`; exception text is carried in a `detail` field; `embedding_partial_failure` becomes a registered enum member (recommended option recorded from the Issue's owner decision).

## Requirements
- `REQ-001`: The shared mapper `map_failure_class` in `scripts/rag/ingestion/pipeline_utils.py` is the single classification point: existing branches preserved (`OSError` -> `STORAGE_FAILED`, `ChunkFormatError` -> `PARSE_FAILED`, `PipelineValidationError` -> `VALIDATION_FAILED`, fallback `UNEXPECTED_FAILURE`), plus `httpx.HTTPStatusError` and `httpx.RequestError` -> `EMBEDDING_FAILED`; `scripts/rag/ingestion/embedding.py:210` (`failed_paths.append`), the route catch at `scripts/rag/ingestion/file_routing.py:197`, and `scripts/rag/ingestion/chunk_splitter.py:262` (`_map_failure_class`) call it instead of storing raw text.
- `REQ-002`: Exception text is recorded in a dedicated `detail` field: `detail` key in `build_error_metadata` (`scripts/rag/ingestion/file_routing.py:331` (`build_error_metadata`)) and an optional `detail` key in `_journal_entry` (`scripts/rag/ingestion/file_routing.py:79` (`_journal_entry`)); the failed-entry shape carries the detail from the catch point to the routing layer.
- `REQ-003`: `IngestionFailureReason` gains `EMBEDDING_PARTIAL_FAILURE = "embedding_partial_failure"` (`scripts/rag/enums.py:40` (`IngestionFailureReason`)); `scripts/rag/ingestion/ingester.py:478` (`embedding_partial_failure`) uses the member. Value string unchanged, so historical sidecars and journal lines stay consistent; the allowlist stays as-is for genuinely non-taxonomy values.
- `REQ-004`: Tests pin the sidecar `failure_reason` values for the per-chunk exception path plus a non-empty `detail`; the tests currently pinned on message text (`tests/rag/ingestion/test_ingester.py:387` (`test_prepare_records_failure_reason_strings`), `tests/rag/ingestion/test_ingestion_summary.py:148` (`failure_reason`) and `:159` (`failure_reason`), the sidecar key set at `tests/rag/ingestion/test_file_routing.py:91` (`failure_reason`)) are updated to the typed reason plus `detail`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/enums.py` | Modify: add `EMBEDDING_PARTIAL_FAILURE` member | Recommended option of the Issue's owner decision; makes the pipeline vocabulary fully typed | REQ-003; AC-3 | `scripts/rag/enums.py:40` (`IngestionFailureReason`) lacks the member (checked in Step 2) | `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/pipeline_utils.py` | Modify: public `map_failure_class` as the single classification point, extended with the httpx branch | Single shared mapper at catch points per the Issue's AI instruction; module headroom below the size gate | REQ-001; AC-1, AC-3 | `scripts/rag/ingestion/pipeline_utils.py` is already imported by `embedding.py`, `file_routing.py`, `chunk_splitter.py` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify: remove the private `_map_failure_class`, call the shared mapper | Existing classification point moves to the shared home; keeps the module under the size gate | REQ-001; AC-1, AC-3 | `scripts/rag/ingestion/chunk_splitter.py:117` (`_map_failure_class`), `scripts/rag/ingestion/chunk_splitter.py:262` (`_map_failure_class`); no test imports the private symbol (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify: catch branch calls the shared mapper and carries the message as detail instead of writing it as the reason | The Issue's primary defect: raw text in a `failure_reason` position | REQ-001, REQ-002; AC-1 | `scripts/rag/ingestion/embedding.py:210` (`failed_paths.append`) writes `str(e)` | `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Modify: route catch stores the mapped reason plus `detail`; `detail` key in sidecar metadata and journal entry | Counts/filters need typed values; text moves to the dedicated field | REQ-001, REQ-002; AC-1, AC-4 | `scripts/rag/ingestion/file_routing.py:197` (`str(e)`, reason position), `scripts/rag/ingestion/file_routing.py:79` (`_journal_entry`), `scripts/rag/ingestion/file_routing.py:331` (`build_error_metadata`) (checked in Step 2) | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify: partial-embedding branch uses the enum member; failed-entry shape carries `detail` to routing | Literal replaced by the registered member per REQ-003; detail propagation | REQ-002, REQ-003; AC-1 | `scripts/rag/ingestion/ingester.py:478` (`embedding_partial_failure`), `scripts/rag/ingestion/ingester.py:554` (`_route_group_failed`) (checked in Step 2) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify: update the pinned prepare test; add the per-chunk exception test asserting enum reason plus non-empty detail | Required Changes item 3 | REQ-002, REQ-004; AC-2 | `tests/rag/ingestion/test_ingester.py:387` (`test_prepare_records_failure_reason_strings`), `:1072` (`failure_reason`), `:1073` (`failure_reason`) (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify: text-pinned assertions become typed reason plus `detail`; `_JOURNAL_KEYS` gains `detail` | Pins REQ-002 on journal and sidecar | REQ-002, REQ-004; AC-2, AC-4 | `tests/rag/ingestion/test_ingestion_summary.py:43` (`failure_reason`), `:148` (`failure_reason`), `:159` (`failure_reason`) (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_file_routing.py` | Modify: sidecar key-set assertion gains `detail` | Pins the sidecar field addition | REQ-002, REQ-004; AC-2 | `tests/rag/ingestion/test_file_routing.py:91` (`failure_reason`), `:72` (`failure_reason`) (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify: reason-vocabulary section lists the final typed reasons and the `detail` field | Issue Documentation Impact; constraint requires `rag_02_04` updated | REQ-003; AC-3 | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:155` documents the typed values (checked in Step 2) | N/A: no test for docs prose | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/exceptions.py` | Exception classes the mapper dispatches on (`ChunkFormatError`, `PipelineValidationError`); `rules/coding.md` error taxonomy reference | REQ-001 |
| `tests/rag/ingestion/test_chunk_splitter.py` | Pins mapping outcomes through the chunk stage (`tests/rag/ingestion/test_chunk_splitter.py:2158` (`failures`)); stays green under the move | REQ-001; `scripts/rag/ingestion/chunk_splitter.py` |
| `issues/done/20261108-131234_ragrev015_poison-chunk-groups-retried.md` | The quarantine routing contract preserved by the Constraint | AC-4 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "str(e)" scripts/rag/ingestion/` shows no exception text reaching a `failure_reason` position; the remaining `scripts/rag/ingestion/file_routing.py:328` (`str(e)`) is `sidecar_error` write-outcome text, outside the `failure_reason` position by definition.
- AC-2 (REQ-004): a per-chunk-exception test asserts the enum reason plus a non-empty `detail` field.
- AC-3 (REQ-003): pipeline-written reasons resolve through `_is_known_reason` without logging `Unknown ingest failure reason`; the warning path stays for genuinely unknown literals (`tests/rag/ingestion/test_ingester.py:1196` (`failure_reason`) stays green).
- AC-4 (Constraint): quarantine routing behavior unchanged (integrity failures to `failed/` with `storage_failed`); journal lines remain parseable JSON (additive `detail` key only).

## Tests
- Targeted pytest on `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_chunk_splitter.py` (Issue Testing Expectations; no full-suite run).
- Text-pinned tests updated to typed reason plus `detail`; mapping-outcome tests stay green unmodified.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` reason-vocabulary section (task mapping: RAG pipeline spec, `docs/00_index.md`) must list the final typed reasons including `EMBEDDING_PARTIAL_FAILURE` and the `detail` field.

## Assumptions
- Owner decision recorded per the memo1 policy with the recommended option: `embedding_partial_failure` becomes a registered enum member rather than a recorded non-enum reason. Rationale: `_is_known_reason` already resolves enum values first (`scripts/rag/ingestion/file_routing.py:42` (`_is_known_reason`)); the value string is unchanged so historical sidecars and journal lines remain consistent; the allowlist stays for genuinely non-taxonomy values. This is an assumption to confirm, not a resolved fact.
- The shared mapper lives in `scripts/rag/ingestion/pipeline_utils.py` (public `map_failure_class`), chosen over keeping it private in `scripts/rag/ingestion/chunk_splitter.py`: the catch sites are in three modules, private cross-module imports are not the repository convention, and `pipeline_utils.py` (21,335 B) has headroom under the 32,768 B module-size gate while `chunk_splitter.py` (31,248 B) is close to it. No test imports the private symbol (checked in Step 3).
- The failed-entry shape extends to carry the detail from the catch point to routing (three-element entry within the target modules); no consumers outside the target files read it (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether operator tooling outside the repository filters on `failure_reason` expecting message text (the Issue counts/filters premise) | No repo consumers found by the Step 3 scan; operator practice is not in the repository | Owner confirmation of operational filters | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/enums.py` | Modify | Low (additive member; consumers within `rag` package, checked in Step 3) | 4 | High (89% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Low (ingestion utility; three importers, checked in Step 3) | 5 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low (private symbol move; single call site, checked in Step 3) | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/embedding.py` | Modify | Low (private data flow; single importer `scripts/rag/ingestion/ingester.py` plus tests, checked in Step 3) | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Medium (sidecar/journal field gained; no repo consumers outside tests found, checked in Step 3) | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium (private branch, but high churn and single-author dominance; checked in Step 3) | 15 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_file_routing.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Consumer scan (Path B): production importers of the affected modules are `scripts/rag/ingestion/ingester.py` only (`ChunkFactory` from `embedding.py`, `FileRouter` from `file_routing.py`); `pipeline_utils` importers are `embedding.py`, `file_routing.py`, `chunk_splitter.py`; `IngestionFailureReason` consumers stay inside the `rag` package (Step 3 scan). Test importers enumerate the affected modules; no consumer reads the failed-entry tuples outside the target files, and no tools/ or db/ code parses `journal.jsonl` or `.error.json` (Step 3 grep: tests only).
- Architecture analysis (Path B): all target modules are inside the `rag` package layer; the `.importlinter` contracts pass unchanged (10 kept, 0 broken, run in Step 3); adding the external `httpx` import to `pipeline_utils.py` does not cross a contract boundary (`include_external_packages = True`, no forbidden external rule).
- Historical analysis (Path B): `Churn (30d)` and `Bus Factor` are filled by `tools/fill_affected_areas.py`; the values above replace N/A at the implementation gate run.
- Operational dependency inspection (Path B): N/A — no MCP server, DB, or dependency change, so no `ss`/`fuser`/`pip-audit` targets; recorded as not applicable.
- Persisted schema check: N/A for SQLite (no DDL, schema version, or migration). The sidecar envelope constant `ENVELOPE_SCHEMA_VERSION` (`scripts/rag/ingestion/pipeline_utils.py:28` (`ENVELOPE_SCHEMA_VERSION`)) is unchanged; an additive `detail` key does not require a version bump because `validate_envelope` (`scripts/rag/ingestion/pipeline_utils.py:89` (`validate_envelope`)) checks the version string, not the key set (checked in Step 3).
- Predictable fallout check: `chunk_splitter.py` 31,248 B and `ingester.py` 30,660 B are close to the 32,768 B gate (`rules/tool-gates.md` `check_module_size.py`); the mapper move shrinks `chunk_splitter.py`, and the `ingester.py` change is a member reference plus the tuple shape, keeping both under the gate. Pinned test counts: no exact-count assertions on the affected shapes beyond the key-set and reason-value pins listed in the target rows; the `sidecar_error` return contract (`tests/rag/ingestion/test_file_routing.py` write-failure tests) stays green.
- Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation. Batch baseline recorded 2026-12-22 at `bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac` (one run for the batch): filtered suite 1 failed (flaky, `tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption` passed on single re-run), 20291 passed, 1 skipped; overall `scripts/` coverage 97.08%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines.

## Implementation steps
1. **Phase 1: Vocabulary and shared mapper**
   - [ ] Add `EMBEDDING_PARTIAL_FAILURE` to `IngestionFailureReason` (`scripts/rag/enums.py`, row 1) (REQ-003).
   - [ ] Create public `map_failure_class` in `scripts/rag/ingestion/pipeline_utils.py` with the existing branches plus the httpx branch, and switch `scripts/rag/ingestion/chunk_splitter.py` to call it (rows 2, 3) (REQ-001).
2. **Phase 2: Catch points and detail field**
   - [ ] `scripts/rag/ingestion/embedding.py` catch branch calls the mapper and carries the message as detail (row 4) (REQ-001, REQ-002).
   - [ ] `scripts/rag/ingestion/file_routing.py` route catch stores the mapped reason plus `detail`; `detail` key in sidecar metadata and journal entry (row 5) (REQ-001, REQ-002).
   - [ ] `scripts/rag/ingestion/ingester.py` uses the enum member and propagates `detail` through the failed-entry shape (row 6) (REQ-002, REQ-003).
3. **Phase 3: Tests**
   - [ ] Update `tests/rag/ingestion/test_ingester.py` (pinned prepare test; new per-chunk exception test, AC-2) (row 7) (REQ-004).
   - [ ] Update `tests/rag/ingestion/test_ingestion_summary.py` (text-pinned assertions, `_JOURNAL_KEYS`) (row 8) (REQ-004).
   - [ ] Update `tests/rag/ingestion/test_file_routing.py` (sidecar key set) (row 9) (REQ-004).
4. **Phase 4: Documentation**
   - [ ] Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` reason vocabulary with the final typed reasons and the `detail` field (row 10) (REQ-003; Documentation Impact).
5. **Phase 5: Deployment & Verification**
   - [ ] Run targeted pytest on the four test modules, `uv run python tools/run_validation_gates.py`, `uv run lint-imports`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/enums.py` | Unit (existing enum/value tests unchanged) | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py`; `uv run python tools/run_validation_gates.py` | Value string unchanged; member registered |
| `scripts/rag/ingestion/pipeline_utils.py` | Unit | same run above plus `tests/rag/ingestion/test_chunk_splitter.py` | Mapping outcomes unchanged for existing branches; httpx branch asserted in the new test |
| `scripts/rag/ingestion/chunk_splitter.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | Green unmodified (mapping outcomes pinned) |
| `scripts/rag/ingestion/embedding.py` | Unit | `uv run pytest tests/rag/ingestion/test_ingester.py` | AC-1, AC-2 |
| `scripts/rag/ingestion/file_routing.py` | Unit | `uv run pytest tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py` | AC-1, AC-2, AC-4 |
| `scripts/rag/ingestion/ingester.py` | Unit | `uv run pytest tests/rag/ingestion/test_ingester.py` | AC-1, AC-3 |
| `tests/rag/ingestion/` | Targeted pytest, four modules | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_chunk_splitter.py` | AC-1 through AC-4 pass |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Manual review against final vocabulary | `uv run python tools/run_validation_gates.py` | Vocabulary matches the final enum |

## Risks
- **Risk**: the shared-mapper move from `chunk_splitter.py` to `pipeline_utils.py` is a cross-module symbol move beyond the Issue's literal target list → **Mitigation**: driven by the Issue's single-classification-point instruction plus the size-gate headroom; no test imports the private symbol (Step 3); flagged as a design assumption.
- **Risk**: the failed-entry shape change touches `route` call sites in `ingester.py` and tests that build failed lists → **Mitigation**: consumers confirmed in Step 3 to be target files only; targeted run at the gate confirms.
- **Risk**: operator filters keyed on message text break when reasons become typed values (counts premise in the Problem) → **Mitigation**: `detail` preserves the text for such consumers; UNK-01 owner confirmation before rollout.
- **Risk**: journal consumers that pin the exact key set (tests) must accept the additive `detail` key → **Mitigation**: additive key only, no reformatting; key-set test updated in the same cycle (AC-4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Vocabulary and shared mapper (`scripts/rag/enums.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`) | Completed | — | 20261223-074900 |  |
| 2 | Phase 2: Catch points and detail field (`scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`) | Completed | — | 20261223-075028 |  |
| 3 | Phase 3: Tests (`tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_file_routing.py`) | Completed | — | 20261223-074900 |  |
| 4 | Phase 4: Documentation (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`) | Completed | — | 20261223-074900 |  |
| 5 | Phase 5: Deployment & Verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-202326_01_scripts_rag_enums.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-202326_02_scripts_rag_ingestion_pipeline_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-202326_03_scripts_rag_ingestion_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-202326_04_scripts_rag_ingestion_embedding.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-202326_05_scripts_rag_ingestion_file_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-202326_06_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-202326_07_tests_rag_ingestion_test_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-202326_08_tests_rag_ingestion_test_ingestion_summary.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-202326_10_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-043851_ingestrev002_free-text-failure-reasons.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-175438
- **Evidence revision**: bca66ea45e6a86bf778ce7e25ca0e09eba59a6ac
- **Related target files**: `scripts/rag/enums.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_file_routing.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Background; Unresolved Questions (owner decision, recommended option proceeded per memo1 policy; see Assumptions) | `scripts/rag/enums.py` | 1 | AC-3 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue (decision recorded as assumption) |
| REQ-001 | Implementation Intent; AI Implementation Instruction; existing mapper confirmed in Step 2 (`scripts/rag/ingestion/chunk_splitter.py:117` (`_map_failure_class`)) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Problem, adversarial finding (per-chunk `UNEXPECTED_FAILURE` path via `scripts/rag/ingestion/chunk_splitter.py:262` (`_map_failure_class`)) | `scripts/rag/ingestion/chunk_splitter.py` | 1 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-001 | Background (`scripts/rag/ingestion/embedding.py:210` (`failed_paths.append`) confirmed in Step 2) | `scripts/rag/ingestion/embedding.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2 | `scripts/rag/ingestion/embedding.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-001 | Background; Acceptance Criteria (route catch text confirmed in Step 2 at `scripts/rag/ingestion/file_routing.py:197`) | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2; sidecar/journal field addition confirmed in Step 3 | `scripts/rag/ingestion/file_routing.py` | 2 | AC-1, AC-4 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2; detail propagation through `_route_group_failed` (`scripts/rag/ingestion/ingester.py:554` (`_route_group_failed`)) | `scripts/rag/ingestion/ingester.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-003 | Background (`scripts/rag/ingestion/ingester.py:478` (`embedding_partial_failure`) confirmed in Step 2) | `scripts/rag/ingestion/ingester.py` | 2 | AC-1 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-002 | Testing Expectations; text-pinned tests confirmed in Step 3 | `tests/rag/ingestion/test_ingester.py` | 3 | AC-2 | `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes item 3; Testing Expectations | `tests/rag/ingestion/test_ingester.py` | 3 | AC-2 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-002 | Testing Expectations; text-pinned tests confirmed in Step 3 | `tests/rag/ingestion/test_ingestion_summary.py` | 3 | AC-2, AC-4 | `tests/rag/ingestion/test_ingestion_summary.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes item 3; Testing Expectations | `tests/rag/ingestion/test_ingestion_summary.py` | 3 | AC-2, AC-4 | `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-002 | Testing Expectations; sidecar key-set pin confirmed in Step 3 | `tests/rag/ingestion/test_file_routing.py` | 3 | AC-2 | `tests/rag/ingestion/test_file_routing.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes item 3; Testing Expectations | `tests/rag/ingestion/test_file_routing.py` | 3 | AC-2 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-003 | Documentation Impact (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:155` checked in Step 2) | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-202326 -->

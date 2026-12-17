## Goal
- Give `CrawlPersister` one payload builder that holds the single 12-key literal and one private write path, then delete the dead class attribute, the function-level import, and the three comments that justified it (REQ-001, REQ-002, REQ-004, REQ-005, REQ-006, REQ-007).

## Scope
**Release unit**: the single write path and its contract manifest row

## Assumptions
- `UNK-02` recommendation taken, not owner-confirmed: delete the assignment at `scripts/rag/ingestion/crawl_persister.py:55`; the alternative (keeping it as a public surface) breaks an external reader and keeps a name that shadows the `CrawlJsonPayload` type.
- `UNK-03` recommendation taken: both return types stay, because `scripts/rag/ingestion/crawler.py` propagates `save()`'s `int` and `scripts/rag/ingestion/orchestrator.py` uses `save_http()`'s `Path`.
- `UNK-04` recommendation taken: the `.py`-as-code-block rule stays independent of the chunker's code detection; `save()` computes it once.
- `UNK-05` recommendation taken: the builder holds the dict literal rather than receiving it, because `tools/check_contract_drift.py` resolves the writer key set only inside the mapped symbol (REQ-002, REQ-003). The manifest row is row 3 and must be executed with this row.
- `AC-5` form requirement recorded by this cycle's verification: `rg -c "if is_python else"` must read `0` after the change, so the single computation is written as an `if`/`else` statement, not as one ternary, which would still match the pattern.
- Names this document introduces: the builder `_build_crawl_payload()` (new), which absorbs `_crawl_envelope()` defined at `scripts/rag/ingestion/crawl_persister.py:29`, and the writer `_write_crawl_payload()` (new), the name the plan's Tests section asserts through. The two names must match row 3's `writer_symbol` value.
- `CrawlJsonPayload` stays annotation-only in the `TYPE_CHECKING` block at `scripts/rag/ingestion/crawl_persister.py:18`, because the module declares `from __future__ import annotations` at `scripts/rag/ingestion/crawl_persister.py:7`; the function-level import at `scripts/rag/ingestion/crawl_persister.py:53` exists only to make the assignment work at runtime.
- The inline `# noqa: E402` comments at `scripts/rag/ingestion/crawl_persister.py:24` and `scripts/rag/ingestion/crawl_persister.py:25` belong to the archived crawlrev005 plan and are not re-done here; the first-party block this document extends is the block those pragmas sit in.
- Post-freeze overlap on this file is compatible (plan Assumptions): crawlrev011 changes only the `auto` branch, a different region from the builder and the write path.
- Coverage state carried as recorded: the file's 92 percent baseline with the two uncovered `save()` guard branches is not re-measured this cycle; the guards stay in `save()` and are outside the changed-line set.

## Design decisions
- The builder returns the payload, so the envelope keys and the payload keys live in one literal (REQ-002); the writer takes the built payload plus the log message text and `source_type`, because the two public methods keep different values for both (REQ-001).
- The `WARNING` skip guards stay in the public methods: a skipped page writes no file, so it never reaches the write path (REQ-007).
- `save_http()` is converted first, as the plan states, because its body is the simpler one and its characterization test is the smaller failure surface.
- The filename prefix takes `datetime.now(UTC)`, replacing the naive call at `scripts/rag/ingestion/crawl_persister.py:124`, and the `stat()` conversion at `scripts/rag/ingestion/crawl_persister.py:85` is commented as the file-mtime conversion it is (REQ-006). The prefix is an ordering key because `build_manifest()` sorts by `p.name` at `scripts/rag/ingestion/pipeline_utils.py:379`.

## Alternatives considered
- Keeping the literal in both public methods and moving only the writer: rejected, it contradicts `REQ-002` and leaves the contract row naming symbols that no longer contain a literal.
- Passing the payload dict to the builder, as the issue's other option: rejected by `tools/check_contract_drift.py`, which cannot resolve a `dict[str, str]` spread; see `UNK-05`.
- Keeping `datetime.now()` for the filename: rejected by `REQ-006`, because the payload already records UTC and the prefix is a sort key.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`

### Procedure
- Delete `self.CrawlJsonPayload` at `scripts/rag/ingestion/crawl_persister.py:55` with its comment at `scripts/rag/ingestion/crawl_persister.py:52` (REQ-004).
- Delete the three import-placement comments at `scripts/rag/ingestion/crawl_persister.py:22`, `scripts/rag/ingestion/crawl_persister.py:31`, and `scripts/rag/ingestion/crawl_persister.py:52`, and delete the function-level `pipeline_utils` import at `scripts/rag/ingestion/crawl_persister.py:32-37`; move the four envelope constants it carries into the module-level first-party block (REQ-004).
- Replace `_crawl_envelope()` with `_build_crawl_payload()` (new), one function holding the single 12-key literal, called by both save methods (REQ-002).
- Add `_write_crawl_payload()` (new) that does the output-directory creation, the filename selection through `make_crawl_filepath()`, `orjson.dumps(payload, option=orjson.OPT_INDENT_2)`, and the structured log, and returns the `Path`; call it from `save()` and `save_http()` (REQ-001).
- Compute the `.py`-as-code-block pair once inside `save()` as an `if`/`else` statement, replacing the three ternary uses at `scripts/rag/ingestion/crawl_persister.py:92`, `scripts/rag/ingestion/crawl_persister.py:99`, and `scripts/rag/ingestion/crawl_persister.py:100`, and pass the computed values to the builder (REQ-005).
- Use `datetime.now(UTC)` for the filename prefix in `make_crawl_filepath()` at `scripts/rag/ingestion/crawl_persister.py:124`, and comment the `stat()` conversion at `scripts/rag/ingestion/crawl_persister.py:85` as a file-mtime conversion (REQ-006). This is its own commit, separate from the write-path merge.

### Method
- The builder takes the field values as arguments (`url`, `title`, `lang`, `content`, `code_blocks`, `etag`, `last_modified`, `fetched_at`) and returns one dict, so the two call sites pass values instead of restating keys; it calls the public `compute_crawl_generation_id()`, not the private `_digest16()` in `scripts/rag/ingestion/pipeline_utils.py` (REQ-002).
- `save_http()` keeps its `fetched_at` fallback, which is the only place `datetime.now(UTC)` stays inside the payload after the filename change; `save()` keeps the `stat()`-derived value, so the module has one "now" call (REQ-006).
- Both return statements stay: `save()` returns `int`, `save_http()` returns `Path | None` through the value the writer returns.
- The two log records move to the writer as parameters with the text unchanged: `saved local file` with `source_type` `file` at `scripts/rag/ingestion/crawl_persister.py:111`, and `saved` with `source_type` `http` at `scripts/rag/ingestion/crawl_persister.py:173`.

### Details
- The module-level imports stay as they are except the moved constants; `hashlib`, `logging`, `datetime`, `Path`, and `orjson` are already module-level, and `detect_lang` and `url_to_slug` come from `scripts/rag/ingestion/crawler_utils.py`.
- `make_crawl_filepath()` keeps its format, including the `hash8` derivation at `scripts/rag/ingestion/crawl_persister.py:126`; only its timezone changes.
- This module writes no manifest, so the manifest responsibility stays with `scripts/rag/ingestion/pipeline_utils.py` (plan Assumptions).
- The module docstring is not touched, so its `tools/check_docstrings_baseline.txt:207` row for the missing em-dash separator stays as it is.

### Companion test files
- `tests/rag/ingestion/test_crawl_persister_lang.py`
  - Procedure: add the two full-payload key-by-key comparisons, one per save method, and the two `caplog` assertions pinning message text, level, `url`, and `source_type`; add the routing test that patches `CrawlPersister._write_crawl_payload` and asserts both save methods call it; add the fixed-offset timestamp test that patches the module's `datetime` to a tz-aware value in a non-UTC offset and asserts the prefix is the UTC rendering, in the timestamp commit (REQ-007, REQ-008).
  - Validation: run the characterization tests against the unmodified file first and record the result as the locked behavior, then `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after each step; `test_written_envelope_keys_come_from_the_canonical_constants`, `test_long_prefix_urls_produce_distinct_paths`, `test_simulated_save_writes_one_file_per_url`, `test_skip_branches_return_none_and_write_nothing`, and `test_normal_path_returns_existing_path` pass unmodified.

## Compatibility considerations
- `tools/check_contract_drift.py` resolves the crawl writer keys only inside the mapped symbol, so the manifest row must name `_build_crawl_payload()` in the same commit as this change; otherwise `test_main_returns_0_for_live_repository` at `tests/tools/test_check_contract_drift.py:273` fails (REQ-003).
- Consumers: two test modules import this module directly and six reach it through `scripts/rag/ingestion/crawler.py` or `scripts/rag/ingestion/orchestrator.py`, which is the plan's eight-module impact set; `uv run pytest tests/rag -q` must stay at the 1050 passed baseline.
- `PYTHONPATH=scripts uv run lint-imports` keeps the 10 contracts: no contract covers `pipeline_utils` and all ten are package-level forbidden contracts, so moving the import to the top block cannot break one.
- The filename timezone change affects new artifacts only; files already written keep their host-local prefix, which the plan records as a visible artifact change rather than a side effect, and the documentation statement about the prefix belongs to crawlrev012.

## Security considerations
- N/A: no policy or trust-boundary decision; the module writes only inside the configured `rag_src_dir`.

## Rollback considerations
- N/A: revert the commit. The timestamp decision is its own commit and reverts independently of the write-path merge.

## Validation plan
- Read-back after the change: `rg -c "orjson.dumps" scripts/rag/ingestion/crawl_persister.py` is `1`, `rg -c "mkdir(parents=True" scripts/rag/ingestion/crawl_persister.py` is `1`, `rg -c '"schema_version"' scripts/rag/ingestion/crawl_persister.py` is `1`, `rg -c "if is_python else" scripts/rag/ingestion/crawl_persister.py` is `0`, `rg -n "self\.CrawlJsonPayload" scripts` returns no hit, and `rg -n "datetime.now(" scripts/rag/ingestion/crawl_persister.py` shows one tz-aware call (AC-1, AC-2, AC-4, AC-5, AC-6).
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q`, then `uv run pytest tests/rag/ingestion -q` at the 514 baseline, then `uv run pytest tests/rag -q` at the 1050 baseline (AC-7).
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy scripts` at the 512-file baseline, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_contract_drift.py` (AC-3, AC-9).
- Mutation check: delete the `hash8` suffix in `make_crawl_filepath()`, run `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q`, confirm `test_long_prefix_urls_produce_distinct_paths` fails, restore (AC-8).
- `uv run tox -e cov -- tests/`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (AC-10).

## Completion criteria
- One literal and one write path exist: the `rg` counts read `1`, `1`, `1`, `0`, and the single `datetime.now(` call is tz-aware; both public save methods call `_build_crawl_payload()` and `_write_crawl_payload()`; the characterization tests, the routing test, and the timestamp test pass, and the mutation check fails as stated (AC-1 through AC-10 for this row).

## Out of Scope
- The language whitelist and the `auto` rule (crawlrev002), the `file://` prefix construction (ingestrev004), the module merges (crawlrev011), chunk-side artifact naming, manifests, and generation pointers in `scripts/rag/ingestion/pipeline_utils.py`, and which layer owns `save_http()`'s `fetched_at` fallback (crawlrev009).
- Tests for `save()`'s two guard branches, which the plan excludes by scope decision.
- The artifact-name documentation statements and the timezone clause, owned by crawlrev012.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the dead attribute, the three comments, the function-level import, and move the four constants | Completed | 20261217-174000 | 20261217-174500 | Executed. `UNK-02` recommendation taken, not owner-confirmed. Findings at HEAD: only one import-placement comment remains, at `:27`, so REQ-004's three comments read as one here; the other two were deleted by crawlrev005 at `20fadc05c`, which also moved the first-party block to the top. Citations are stale, the file is 172 lines, the assignment is at `:50` not `:55`, the import it shadows at `:48` not `:53`, the function-level import block at `:28-33` not `:32-37`, and the `TYPE_CHECKING` import at `:20` not `:18`. PLC0415 reported 2 findings before the deletion and 0 after. |
| 2 | Add the characterization tests, the routing test, and the timestamp test in the companion test file | Completed | 20261217-173500 | 20261217-175000 | Executed, run against the unmodified file first, 19 passed, recorded as the locked behavior. Findings: plan row 1 has no procedure document in this batch, so the additions come from this document's Companion test files section. Added one test the plan does not name, `test_save_stores_a_python_file_as_one_code_block`, because the `.py` split lines are inside the changed-line set and no test in the impact set writes a `.py` file, which read back as 88.9 percent against AC-10; with it diff-cover reads 100 percent. The five named tests pass unmodified. Read-backs at HEAD: `tests/rag/ingestion` 530 against the recorded 514, `tests/rag` 1112 against 1050, mypy 507 source files against 512, `check_docstrings` row at `:204` not `:207`, file 6530 B not 6778 B. |
| 3 | Extract the builder and the private write path, convert `save_http()` first, compute the `.py` pair once | Completed | 20261217-174500 | 20261217-175500 | Executed in the recorded order, `save_http()` first. The builder is module-level so the checker resolves the literal, the writer takes the built payload plus the message text and `source_type`, and the routing test is green. Finding: the three counted lines carry four ternary expressions, both of them on the envelope call line at `:87`, so the single computation replaces four uses, not three; AC-5 reads `0`. |
| 4 | Take the UTC filename decision as its own commit | Completed | 20261217-175500 | 20261217-180000 | Executed as its own commit. Conflict recorded against AC-6: `save_http()`'s payload fallback stays per this document's Design decisions, so `rg -n "datetime.now("` reads 2 calls after the change, both tz-aware, not one. Taken reading, which the plan's own wording supports, is that no naive call remains; the prefix call, at `:119` at HEAD and recorded `:124`, and the payload fallback, recorded `:157`, are both `datetime.now(UTC)`, and the `stat()` conversion is commented as the file-mtime conversion it is. |
| 5 | Run the validation sequence (`rules/toolchain.md`) and the mutation check | Completed | 20261217-180000 | 20261217-181500 | Gate green: ruff clean for the changed files with E402 I RUF100 F401 and PLC0415, ruff format check, mypy 507 source files, `tests/rag/ingestion` 533 passed, `tests/rag` 1116, full filtered suite 19893 passed and 1 skipped, diff-cover 100 percent on the changed lines, lint-imports 10 contracts kept, bandit 0 findings, `check_docstrings` no new violation with 249 grandfathered, `check_test_taxonomy`, `check_mock_patch_targets`, `check_module_size`, `check_contract_drift`, `check_tool_descriptions_sync` pass, and `run_validation_gates.py` passes on the 3 changed files. Mutation check: deleting the `hash8` suffix makes `test_long_prefix_urls_produce_distinct_paths` fail as stated, then restored. Commit structure deviation: Phase 1 and 2 are folded into the release-unit commit with Phase 3 and row 3's manifest row, which the plan allows since those phases validate on their own; the timestamp decision is its own commit as required. |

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
- **Requirement ID**: `REQ-001` (single write path), `REQ-002` (one payload literal), `REQ-004` (dead attribute and false import comments), `REQ-005` (one `.py` split computation), `REQ-006` (one datetime idiom), `REQ-007` (behavior preserved at the artifact level)
- **Source issue**: issues/done/20261214-221007_crawlrev007_crawl-persister-write-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-135506_crawlrev007_crawl-persister-write-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-001605
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`

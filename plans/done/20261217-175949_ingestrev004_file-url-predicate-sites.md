## Goal
- Name the local-file URL rule once in `scripts/rag/utils.py` next to `validate_url` and make the ingestion pipeline's decision sites ask it instead of each restating `startswith("file://")`, with the empty-path case decided and pinned by a test.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/utils.py`: add the predicate `is_local_file_url(url)` and the one private scheme-prefix constant it uses; a `file://` URL with nothing after the prefix is not a local-file URL.
  - Replace the ingestion-side literals with the predicate: `scripts/rag/ingestion/chunk_grouping.py` (url validity check), `scripts/rag/ingestion/document_manager.py` (the single inline literal that the ingestrev003 Plan leaves where the injected lambda was), `scripts/rag/ingestion/transaction_commit.py` (two sites), `scripts/rag/ingestion/ingester.py` (the `source_type` field).
  - Unit tests of the rule, a grouping test for the empty-path decision, and the documentation of the rule and the decision.
- **Out-of-Scope**: `validate_url`'s behavior; stored `documents.url` values; other schemes (`file:` without slashes, Windows paths, `s3://`); the crawler-side sites `scripts/rag/ingestion/crawler.py` (dispatch and the `len("file://")` slice), `scripts/rag/ingestion/crawl_persister.py` (the producer `f"file://{path.resolve()}"`) and `scripts/rag/ingestion/crawler_utils.py` (`_validate_target_url` scheme set), which belong to the crawler review batch and have open implementation procedures; the path extractor of the Issue's Option A (no ingestion-side site slices the prefix, so it would have no production consumer; it lands with the crawler-side change); `scripts/shared/` and `scripts/db/` (no layer change).
- **Dependencies**: after the ingestrev003 Plan, which removes the injected `is_file_url` lambda (the Issue says one of the two Plans removes it, not both; this Plan does not). Related: crawler review batch for the three crawler-side sites.
  - **Depends on**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md | phase 3 | that phase deletes the injected predicate and leaves one inline literal in `document_manager.py`; this Plan replaces that literal with the named rule and does not edit `document_persistence.py`

## Background
The query side keeps its URL vocabulary in `scripts/rag/utils.py` (`validate_url`: `http`/`https` with a netloc). Local-file ingestion was added on top and every consumer restates the exception.

Verified production sites at the evidence revision (`rg -n 'file://' scripts -g '*.py'`):
- Ingestion decisions: `chunk_grouping.py` (url validity: `not validate_url(url) and not url.startswith("file://")`), `document_persistence.py` (`lambda u: u.startswith("file://")`, removed by the ingestrev003 Plan), `transaction_commit.py` (two sites: skip the stale guard; write incoming metadata), `ingester.py` (`src_type = "file" if url.startswith("file://") else "http"`).
- Crawler side: `crawler.py` (`url.startswith("file://")` and `Path(url[len("file://") :])`), `crawl_persister.py` (`url = f"file://{path.resolve()}"`), and `crawler_utils.py` `_validate_target_url` (`scheme in {"http", "https", "file"}`, a scheme-set variant of the same rule).
- Everything else matching `file://` is a log message or comment.

Step 2 corrections to the Issue's wording:
- Line numbers drifted (`chunk_grouping.py:103`, `ingester.py:100`, `crawler.py:170-171`, `crawl_persister.py:77`); the Issue's `crawler.py:138-139` no longer exists. 20261218 re-verification: the crawler review batch moved the two crawler anchors to `crawler.py:163-164` and `crawl_persister.py:103` at current HEAD; `chunk_grouping.py:103` and `ingester.py:100` still hold.
- The Issue omits `crawler_utils.py` `_validate_target_url`, a third crawler-side restatement (a scheme set, not a prefix test).
- `docs/21_rag/rag_05_06_local-file-re-ingestion.md`, named by the Issue three times, does not exist under that name; the page is `docs/21_rag/rag_05_06-local-file-re-ingestion.md` (dash between `rag_05_06` and the title), and 20261218 re-verification confirmed it existed already at the evidence revision. It carries the operator-facing re-crawl procedure (`target_urls` `file://` usage and result lines), not URL-validation rules, so the Documentation Impact stays re-pointed to `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (section "Local File Injection", `:101`), `rag_02_05_ingestion_pipeline-document-manager.md` and `rag_02_09_ingestion_pipeline-shared-utilities.md` (which describes `validate_url`); rag_05_06 joins the Reference Files as read-back only.
- `docs/21_rag/rag_05_03-logging.md` line 42 (`source_type="file"`) describes the chunk-stage discard log, not the ingester's `source_type`; there is no documented `source_type` vocabulary for the ingester's `file`/`http` values, so the Issue's logging-contract constraint is kept as "the values stay `file` and `http`" and verified by test.
- The Issue's Option A pairs a predicate with a path extractor. Every ingestion-side site only tests the scheme; the only slice is in `crawler.py`, which is out of scope. An extractor would therefore be unused in production code (a `vulture` finding at once), so this Plan adds the predicate only.
- The acceptance criteria "the scheme literal occurs exactly once in the production tree" and "`rg` returns no production hit" cannot hold while the crawler files stay untouched; they are restated as "outside `crawler.py`, `crawl_persister.py` and `crawler_utils.py`".
- `tests/rag/test_removed_utils_names.py` pins a closed list of kept names as a subset check (`hasattr`), so adding a name to `rag.utils` does not break it.
- `scripts/rag/utils.py` is 8501 B under the 32768 B gate; `ingestion` modules already import `rag.utils` (`chunk_grouping.py`, `embedding.py`, `chunk_splitter.py`), so the new import edges from `document_manager.py`, `transaction_commit.py` and `ingester.py` stay inside an existing dependency direction.
- The reachable empty-path case: the producer always writes `file://` plus a resolved absolute path (`crawl_persister.py`), so `file://` alone never comes from the pipeline; it can only appear in a hand-edited or foreign chunk artifact.

## Problem
- Four ingestion decision sites plus the injected lambda independently encode one scheme rule; a change to it must be found and repeated.
- The dependency of skip/replace and stale-guard decisions on the rule is invisible at the call boundary (a lambda, inline literals).
- The empty-path `file://` URL passes every prefix test: grouping accepts it, the stale guard is skipped for it and the document manager compares hashes for it, though it names no file.

## Reason for Change
- Single-source rule: the query side already owns its half of the URL vocabulary in `rag.utils`; the ingestion side restates the other half.
- The same duplication class was filed for the RAG pipeline's config and stage-name vocabulary.
- A named, tested rule is the precondition for the crawler batch to remove its own copies later.

## Implementation Intent
Choose Option A of the Issue for placement (`rag/utils.py`, recorded and taken in UNK-01: it already owns `validate_url`, the ingestion modules already import it, and no layer boundary is crossed), without the extractor (UNK-04). Add the predicate first with its tests, then replace the five-line-of-code sites one module at a time with no change to the surrounding decision logic. The only intended behavior change is the documented empty-path decision (UNK-02): `is_local_file_url("file://")` is `False`, so grouping rejects such an artifact with the existing `VALIDATION_FAILED` reason and warning; the other sites never see it because they run after grouping.

## Requirements
- `REQ-001`: Add `is_local_file_url(url: str) -> bool` and a private prefix constant to `scripts/rag/utils.py`: true when `url` starts with `file://` and has at least one character after it; false for `file://`, for `http`/`https` URLs, for a relative path and for the empty string. `validate_url` is not edited.
- `REQ-002`: `scripts/rag/ingestion/chunk_grouping.py` accepts a URL when `validate_url(url)` or `is_local_file_url(url)`; the warning text, the reason and the control flow are unchanged.
- `REQ-003`: `scripts/rag/ingestion/document_manager.py` uses `is_local_file_url(url)` for the file branch of `handle_existing_document` (replacing the literal left by the ingestrev003 Plan); `scripts/rag/ingestion/transaction_commit.py` uses it at its two sites; `scripts/rag/ingestion/ingester.py` uses it for `source_type`, which stays `file` or `http`.
- `REQ-004`: Outside `crawler.py`, `crawl_persister.py` and `crawler_utils.py`, no production file contains `startswith("file://")` and the scheme literal is written once (in `rag/utils.py`); `document_persistence.py` is not edited by this Plan.
- `REQ-005`: Tests: unit tests of the rule for `file:///abs/path`, `file://` (empty path), `file://host/path`, `http://host/path`, `https://host/path`, a relative path and `""`; a grouping test that a `file://` artifact is rejected with `VALIDATION_FAILED` and the existing `file:///data/doc.md` acceptance test passes; a test that a `file://` re-ingestion unchanged still skips (existing local-file tests stay green); a test that `ingester`'s `source_type` is `file` for a local URL and `http` otherwise.
- `REQ-006`: Docs: `rag_02_09_ingestion_pipeline-shared-utilities.md` names the rule and records the empty-path decision beside `validate_url`; `rag_02_04_ingestion_pipeline-ingester.md` states in one line that the ingestion path asks the shared rule instead of restating the scheme; `rag_02_05_ingestion_pipeline-document-manager.md` states the document manager's local-file branch uses it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify | Add the rule and its private prefix constant next to `validate_url` | REQ-001; AC-1 | Verified: `validate_url` at `rag/utils.py:185`; module is 8501 B; `urlparse` already imported; tests `tests/rag/test_removed_utils_names.py` subset-check kept names only (checked in Step 3) | `tests/rag/test_rag_utils.py` | Verified |
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Use the rule in the url validity check | REQ-002; AC-2, AC-4 | Verified: literal at `chunk_grouping.py:103`, comment at `:102`; `validate_url` already imported from `rag.utils` (checked in Step 3) | `tests/rag/ingestion/test_chunk_grouping.py` | Verified |
| `scripts/rag/ingestion/document_manager.py` | Modify | Replace the one inline literal left by the injected-lambda removal | REQ-003, REQ-004; AC-3 | Verified at the evidence revision the file branch is gated by the injected `is_file_url`; the ingestrev003 Plan replaces it with one literal; this row applies after it (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Use the rule at the stale-guard skip and the incoming-metadata write | REQ-003, REQ-004; AC-3 | Verified: literals at `transaction_commit.py:68` and `:81` (checked in Step 3) | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | Use the rule for the `source_type` log field | REQ-003, REQ-004; AC-3 | Verified: literal at `ingester.py:100` in `IngestUrlResult.log_ingestion_result`; `rag.utils` is not yet imported there (checked in Step 3) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/test_rag_utils.py` | Modify | Add the rule's unit tests beside `TestValidateUrl` | REQ-001, REQ-005; AC-1 | Verified: `TestValidateUrl` at `test_rag_utils.py:130` exercises `file:///etc/passwd` for `validate_url` (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_chunk_grouping.py` | Modify | Pin the empty-path decision; keep the file-URL acceptance test | REQ-002, REQ-005; AC-2 | Verified: `test_file_url_is_accepted` at `:224`, `test_invalid_url_reports_validation_failed` at `:216` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Name the rule and the empty-path decision next to `validate_url` | REQ-006; AC-5 | Verified: line 50 describes `validate_url` (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | One line: the ingestion path asks one shared URL rule | REQ-006; AC-5 | Verified: the page describes grouping validation and carries no statement of the scheme rule (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | The local-file branch uses the shared rule | REQ-006; AC-5 | Verified: line 32-36 describe the file/HTTP skip rules without naming how a local file is recognized (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler.py` | Holds the dispatch test and the prefix slice (`:163-164` at current HEAD; `:170-171` at the evidence revision, moved by the crawler review batch); owned by the crawler review batch, not edited here | REQ-004 |
| `scripts/rag/ingestion/crawl_persister.py` | Produces `file://{path.resolve()}`; confirms an empty path is never produced | REQ-001 |
| `scripts/rag/ingestion/crawler_utils.py` | `_validate_target_url` accepts the `file` scheme; a crawler-side restatement of the scheme set | REQ-004 |
| `tests/rag/test_removed_utils_names.py` | Subset check of kept `rag.utils` names; confirms adding a public name is safe | REQ-001 |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Local-file freshness cases that must stay green | REQ-003, REQ-005 |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Local-file crawl target cases that must stay green | REQ-004 |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Section "Local File Injection" documents the producer; read-back only | REQ-006 |
| `docs/21_rag/rag_05_06-local-file-re-ingestion.md` | Operator-facing local-file re-crawl procedure page (exists at the evidence revision under the dash name); carries no URL-validation rules; read-back only | REQ-006 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-005): `is_local_file_url` returns `True` for `file:///abs/path` and `file://host/path`, `False` for `file://`, `http://host/path`, `https://host/path`, a relative path and `""`; `validate_url`'s tests are unchanged and green.
- `AC-2` (REQ-002, REQ-005): grouping rejects an artifact whose url is `file://` with `VALIDATION_FAILED` and the existing "invalid url" warning, and accepts `file:///data/doc.md`.
- `AC-3` (REQ-003): `rg -n "startswith\(\"file://\"" scripts` reports no hit outside `crawler.py`; the ingester's `source_type` is `file` for a local URL and `http` otherwise.
- `AC-4` (REQ-004): `rg -n "file://" scripts/rag --glob '*.py'` shows the literal defined once in `rag/utils.py` plus log messages, comments and the three crawler-side files; no ingestion signature takes a URL predicate (`rg -n "Callable\[\[str\], bool\]" scripts/rag/ingestion` reports nothing).
- `AC-5` (REQ-006): the three docs read back intent-level; `uv run python tools/run_validation_gates.py` passes; `rag_02_09` records the empty-path decision.
- `AC-6` (all): `uv run pytest tests/rag -q` green (local-file re-ingestion tests unchanged); `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag` reports no new name; `diff-cover --fail-under=90`.

## Tests
- `REQ-001`: parametrized unit test of `is_local_file_url` over the seven inputs in `tests/rag/test_rag_utils.py`.
- `REQ-002`: in `tests/rag/ingestion/test_chunk_grouping.py` add `test_empty_path_file_url_reports_validation_failed` (and its warning) next to `test_invalid_url_reports_validation_failed`; keep `test_file_url_is_accepted`.
- `REQ-003`/`REQ-005`: the local-file cases of `test_ingestion_freshness.py` (unchanged skip, changed replace, stale `file://` replaces with incoming metadata) stay green without edits; add a `source_type` assertion for `IngestUrlResult.log_ingestion_result` in `tests/rag/ingestion/test_ingester.py` (a local URL logs `source_type="file"`, an HTTP URL `"http"`).
- Mutation checks recorded as evidence: make `is_local_file_url` always return `False` — the local-file freshness and grouping tests must fail; drop the non-empty-path condition — the empty-path test must fail.
- Coverage: changed modules are measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`: describe the local-file rule beside `validate_url` and record the empty-path decision (REQ-006). The Issue's target `rag_05_06_local-file-re-ingestion.md` does not exist; no new file is created.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: one line stating the ingestion path asks the shared URL rule.
- `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`: the local-file branch recognizes a local file through the shared rule.
- Intent-level wording; no line numbers.

## Assumptions
- Decision semantics stay identical for every URL the pipeline produces: the prefix test is unchanged, only the empty-path `file://` URL, which the producer never writes, changes from accepted to rejected at grouping.
- The crawler-side copies (`crawler.py`, `crawl_persister.py`, `crawler_utils.py`) are left to the crawler review batch because their implementation procedures are open; they are reported, not edited (the Issue's constraint). A follow-up for that batch: replace `crawler.py`'s test and slice with the shared predicate plus an extractor added then.
- Step 8b overlap judgments: ingestrev001 and ingestrev003 Plans also target `ingester.py` and `transaction_commit.py`/`document_manager.py` at different statements (cache wiring and the `get_or_create` call versus a single expression); compatible. This Plan is ordered after ingestrev003 through the structured dependency.
- Re-verification 20261218: `check_evidence_freshness.py` reports 22 unchanged / 4 changed; the four changed files (`crawler.py`, `crawl_persister.py`, `crawler_utils.py`, `rag_02_02_ingestion_pipeline-crawler.md`) are all reference-only, moved by the crawler review batch; no target-file anchor shifted. All target anchors re-checked live and hold: `chunk_grouping.py:102`-`:103` (comment + literal; `from rag.utils import validate_url` at `:23`), `transaction_commit.py:68`/`:81`, `ingester.py:100` (no `rag.utils` import), `document_persistence.py:74` (the ingestrev003 procedures are generated but not yet implemented, so the lambda is still present), `rag/utils.py:185` (module 8501 B), `test_rag_utils.py` `TestValidateUrl` `:130` with `file:///etc/passwd` at `:146`, `test_chunk_grouping.py:216`/`:224`, `test_removed_utils_names.py` removed-name and kept-name checks at `:31`/`:36`/`:52` (adding a new public name is safe), `rag_02_09:50`, `rag_02_04` grouping-validation wording (`:134`-`:136`, no scheme rule), `rag_05_03-logging.md:42` (`source_type="file"`, `stage_name="chunk"`).
- Re-verification overlap: the ingestrev003 procedures batch `20261218-104852` seq 08 adds a shared-read sentence to the same existing-document-handling paragraph of `rag_02_05` that this Plan's row extends with the rule sentence; the two sentences sit at different points of the same paragraph and are compatible in any landing order — re-anchor by heading. The ingestrev001 batch seq 09 sentence sits in `rag_02_06`, a different page.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which module owns the rule: `scripts/rag/utils.py`, a `scripts/rag/ingestion/` helper or `scripts/shared/`? | No document decides | Recommendation recorded and taken: `scripts/rag/utils.py` (Option A). It already owns `validate_url`, ingestion modules import it, and no layer boundary is crossed; `scripts/shared/` would need explicit approval and is not proposed | False |
| UNK-02 | Is an empty-path `file://` URL accepted by design anywhere, or a defect? | No document or test states it; the producer never writes one | Recommendation recorded and taken: reject, through the predicate (non-empty remainder required) so grouping rejects it with the existing reason; documented in `rag_02_09` and pinned by a test. No reachable pipeline input changes | False |
| UNK-03 | Is the `is_file_url` callable parameter kept as an intentional test seam? | Tests pass lambdas | Resolved in the ingestrev003 Plan (UNK-03 there): removed. This Plan does not reintroduce a predicate parameter | False |
| UNK-04 | Should the path extractor of Option A be added now? | No ingestion-side site slices the prefix; the only slice is in `crawler.py` | Recommendation recorded and taken: no. An extractor without a production consumer would be dead code; it is added with the crawler-side replacement by the crawler batch | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/utils.py` | Modify | Low: one new function | 5 | High (83% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Low: one condition | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_manager.py` | Modify | Low: one condition | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/transaction_commit.py` | Modify | Medium: stale-guard condition | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low: one log field | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_utils.py` | Modify | Low: new tests | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_grouping.py` | Modify | Low: new test | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: ten target rows across a shared utility, four ingestion modules, two test modules and three docs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: new edges `document_manager.py` -> `rag.utils`, `transaction_commit.py` -> `rag.utils`, `ingester.py` -> `rag.utils`; the direction `rag.ingestion` -> `rag.utils` already exists (`chunk_grouping.py`, `embedding.py`, `chunk_splitter.py`, `crawler_utils.py`); `rag.utils` imports no ingestion module, so no cycle; `lint-imports` is unaffected.
- Consumer scan: the five ingestion sites above are the only decision consumers; the three crawler-side files are reference only.
- Data ownership: `rag.utils` owns the scheme rule; each ingestion stage owns only the decision it takes from the answer.
- Predictable fallout checks: `vulture` — the new public name has production consumers; `radon` — each replaced expression keeps its branch count; module sizes stay far under the gate; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; Phase 1 only adds code, Phase 2 replaces sites with an identical-answer predicate except the empty path, pinned in the same phase.

## Implementation steps
1. **Phase 1: The rule**
   - [ ] Add `is_local_file_url` and its prefix constant to `scripts/rag/utils.py` and its parametrized tests to `tests/rag/test_rag_utils.py` (REQ-001, REQ-005).
2. **Phase 2: Replace the ingestion sites**
   - [ ] Replace the literals in `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/transaction_commit.py` and `scripts/rag/ingestion/ingester.py`; add the empty-path grouping test in `tests/rag/ingestion/test_chunk_grouping.py` and the `source_type` assertion in `tests/rag/ingestion/test_ingester.py`; run `uv run pytest tests/rag -q` and both mutation checks (REQ-002, REQ-003, REQ-004, REQ-005).
3. **Phase 3: Documentation**
   - [ ] Update `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`; run the docs gates (REQ-006).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run vulture --min-confidence 80 scripts/rag`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-6).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/utils.py` | Unit, parametrized | `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_removed_utils_names.py -q` | Green; seven inputs pinned |
| `scripts/rag/ingestion/chunk_grouping.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py -q` | Green; empty path rejected |
| `scripts/rag/ingestion/document_manager.py`, `transaction_commit.py`, `ingester.py` | Integration over in-memory SQLite and ingestion tests | `uv run pytest tests/rag/ingestion -q` | Green; local-file cases unchanged |
| Literal removal | Readback | `rg -n "startswith\(\"file://\"" scripts` | Only `crawler.py` remains |
| Whole change | Type, lint, import contracts, size, dead code, coverage | `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the empty-path rejection hides a legitimate input → **Mitigation**: the producer always writes an absolute resolved path; the rejection is at grouping with the existing reason and warning, pinned by a test, and recorded in `rag_02_09`.
- **Risk**: the replacement changes the stale-guard condition's short-circuit order in `transaction_commit.py` → **Mitigation**: only the operand changes, the boolean structure stays; the existing stale-guard tests for `file://`, HTTP and force run unmodified.
- **Risk**: the crawler files keep their copies, so the rule is still duplicated there → **Mitigation**: recorded in Scope and Assumptions as a follow-up for the crawler review batch; the acceptance criteria are scoped to the ingestion side.
- **Risk**: ingestrev003 lands late, leaving the lambda → **Mitigation**: the structured dependency gates this Plan on that phase.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | The rule | Completed | — | — | batch landed and validated 20261218 |
| 2 | Replace the ingestion sites | Completed | — | — | batch landed and validated 20261218 |
| 3 | Documentation | Completed | — | — | batch landed and validated 20261218 |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-110544_01_scripts_rag_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-110544_02_scripts_rag_ingestion_chunk_grouping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-110544_03_scripts_rag_ingestion_document_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-110544_04_scripts_rag_ingestion_transaction_commit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-110544_05_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-110544_06_tests_rag_test_rag_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-110544_07_tests_rag_ingestion_test_chunk_grouping.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-110544_08_docs_21_rag_rag_02_09_ingestion_pipeline-shared-utilities.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-110544_09_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-110544_10_docs_21_rag_rag_02_05_ingestion_pipeline-document-manager.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-175949
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/utils.py`, `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/transaction_commit.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/test_rag_utils.py`, `tests/rag/ingestion/test_chunk_grouping.py`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (one named predicate); Option A placement; extractor omitted (no consumer) | `scripts/rag/utils.py` | 1 | AC-1 | `tests/rag/test_rag_utils.py` | Derived from confirmed evidence |
| REQ-002 | Problem (chunk_grouping restates the rule); confirmed at chunk_grouping.py | `scripts/rag/ingestion/chunk_grouping.py` | 2 | AC-2, AC-4 | `tests/rag/ingestion/test_chunk_grouping.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (all five ingestion sites); confirmed at transaction_commit.py and ingester.py | `scripts/rag/ingestion/document_manager.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (literal once); restated because crawler files are out of scope | `scripts/rag/ingestion/document_manager.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (all five ingestion sites); confirmed at transaction_commit.py and ingester.py | `scripts/rag/ingestion/transaction_commit.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (literal once); restated because crawler files are out of scope | `scripts/rag/ingestion/transaction_commit.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingestion_freshness.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (all five ingestion sites); confirmed at transaction_commit.py and ingester.py | `scripts/rag/ingestion/ingester.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (literal once); restated because crawler files are out of scope | `scripts/rag/ingestion/ingester.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (one named predicate); Option A placement; extractor omitted (no consumer) | `tests/rag/test_rag_utils.py` | 1 | AC-1 | `tests/rag/test_rag_utils.py` | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (rule unit tests, local-file regression) | `tests/rag/test_rag_utils.py` | 1 | AC-1 | `tests/rag/test_rag_utils.py` | Explicit in issue |
| REQ-002 | Problem (chunk_grouping restates the rule); confirmed at chunk_grouping.py | `tests/rag/ingestion/test_chunk_grouping.py` | 2 | AC-2 | `tests/rag/ingestion/test_chunk_grouping.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (rule unit tests, local-file regression) | `tests/rag/ingestion/test_chunk_grouping.py` | 2 | AC-2 | `tests/rag/ingestion/test_chunk_grouping.py` | Explicit in issue |
| REQ-006 | Documentation Impact; target rag_05_06 does not exist, re-pointed | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; target rag_05_06 does not exist, re-pointed | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; target rag_05_06 does not exist, re-pointed | `docs/21_rag/rag_02_05_ingestion_pipeline-document-manager.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-110544 -->

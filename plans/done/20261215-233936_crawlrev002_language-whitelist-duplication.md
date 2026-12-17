## Goal
- Make the accepted language set have one definition that the crawler's three rejection guards read through an import, derive the CLI hint domain from that definition, and pin the single source with a test so the inline copies cannot come back.

## Priority
Medium

## Scope
- **In-Scope**:
  - Replace the three inline `frozenset({"en", "ja"})` guards in `scripts/rag/ingestion/crawl_persister.py` (`:77`, `:145`) and `scripts/rag/ingestion/orchestrator.py` (`:309`) with an import of `_SUPPORTED_LANGS`.
  - Derive the hint domain from the accepted set: `_VALID_HINT_LANGS = _SUPPORTED_LANGS | {"auto"}` at `scripts/rag/ingestion/crawler_utils.py:31`, and make `--lang` `choices` read `sorted(_VALID_HINT_LANGS)` in `scripts/rag/ingestion/crawler.py`.
  - One comment at the constant definition that states whether the three guards are the enforcement point or a backstop for callers that bypass config validation.
  - Tests: the single-source identity assertion, and a characterization case for the orchestrator guard, which no test reaches today.
- **Out-of-Scope**:
  - Merging the crawler constant with `scripts/rag/ingestion/document_persistence.py:17`'s `_VALID_LANGS` — that file is the ingestion batch's allocation and its shared owner is an open question there.
  - Adding a language value (`zh` or any other); that requires `detect_lang`, `scripts/rag/ingestion/chunk_splitter.py`'s language branch, and the ingestion-side decision.
  - Unifying the three rejection log messages and levels.
  - The duplicated `auto` resolution (`scripts/rag/ingestion/crawl_persister.py:73-76` versus `scripts/rag/ingestion/language_resolver.py:25-32`), owned by `crawlrev011`.
  - Renaming `_SUPPORTED_LANGS`.
  - Any `docs/` change: the two documentation statements that name accepted values are confirmed, not edited.
- **Dependencies**: Should land before `crawlrev011` (merge crawler wrapper modules), which may delete `scripts/rag/ingestion/language_resolver.py` — the module whose docstring is the only reference to `_SUPPORTED_LANGS` today — so deciding the constant's owner first keeps the merge from inheriting literals. Pairs with `crawlrev012` (crawler docstring and CLI claims), which fixes the `scripts/rag/ingestion/crawler.py:5` docstring that names only `{en,ja}` for a CLI that accepts `auto`. Both are open issues, not Plans. No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`; no schema change.
  - **Depends on**: N/A: none (this Plan is a prerequisite for `crawlrev011`, not a consumer of it)

## Background
The accepted-language set has five spellings across four modules: the defined-but-never-read constant `_SUPPORTED_LANGS` (`scripts/rag/ingestion/crawler_utils.py:29`), three inline guards (`scripts/rag/ingestion/orchestrator.py:309`, `scripts/rag/ingestion/crawl_persister.py:77`, `:145`), and the hint domain written twice — `_VALID_HINT_LANGS` (`scripts/rag/ingestion/crawler_utils.py:31`) and argparse's `choices=["en", "ja", "auto"]` (`scripts/rag/ingestion/crawler.py:184`). The only place the dead constant appears in code is the `LanguageResolver.resolve_lang` docstring (`scripts/rag/ingestion/language_resolver.py:26`), which promises a `_SUPPORTED_LANGS` value that nothing enforces through that name. The import wiring already exists on both sides: `scripts/rag/ingestion/orchestrator.py:30-32` and `scripts/rag/ingestion/crawl_persister.py:23-26` import from `rag.ingestion.crawler_utils`, and cross-module import of a leading-underscore constant is existing practice here (`scripts/rag/ingestion/chunk_japanese.py:20` imports `_split_overlong`; `scripts/rag/llm_client.py:40-44` imports `_MQE_MAX_TOKENS` and the prompt-template constants).

## Problem
- Adding a language means editing five sites in four modules, and no gate notices a missed one: the inline copies are invisible to a search for `_SUPPORTED_LANGS`, and `uv run vulture scripts/ --min-confidence 80` reports nothing in these files, so the dead constant is invisible to the repository's dead-code gate as well.
- A reader who finds `_SUPPORTED_LANGS` believes it is the authority; the docstring reinforces that belief while no guard consults it.
- One policy outcome is observable in three shapes with three levels: `DEBUG` at `scripts/rag/ingestion/orchestrator.py:310`, `WARNING` at `scripts/rag/ingestion/crawl_persister.py:78-80`, `WARNING` at `:146`. `docs/21_rag/rag_05_04-error-handling-reference.md:128` documents the config-validation rejection (`ValueError`; skip URL group; `ERROR`), which is a different path from these three guards, so the guard divergence is not covered by that table.
- The CLI list at `scripts/rag/ingestion/crawler.py:184` is the only place the hint domain is written for the CLI, so a hint value added to `_VALID_HINT_LANGS` would still be rejected by `--lang`.
- The orchestrator guard has no test: the only test that exercises an unsupported lang is `tests/rag/ingestion/test_crawl_persister_lang.py:248` (`lang="de"`), which reaches `save_http()`, not the orchestrator. Without a test that reaches the orchestrator guard, the proposed mutation check proves only that the persister consults the constant.

## Reason for Change
- `issues/done/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` deferred this duplication to the crawler batch explicitly; this issue is that deferred item.
- `issues/done/20261214-204014_piprev014_stale-docstring-claims.md` filed the same class of problem on the query side (a claim the code does not enforce); here the claim is carried by a constant nothing imports.
- `crawlrev011` may delete the module whose docstring is the constant's only consumer, so the owner must be decided before that merge.

## Implementation Intent
- One definition, read through imports: `_SUPPORTED_LANGS` becomes the value the three guards consult, so the guards and the definition cannot disagree.
- The hint domain is expressed as the accepted set plus `auto`, and the CLI derives its `choices` from it, which makes the CLI domain equal to the config domain by construction. `sorted(_VALID_HINT_LANGS)` keeps the current accepted set exactly (`auto`, `en`, `ja`) and the current error-message ordering, so no message text changes.
- The guards are a backstop, not the enforcement point: `parse_target_urls` (`scripts/rag/ingestion/crawler_utils.py:318`) and `parse_targets_file` (`:80`) already reject a hint outside the hint domain, so the guards fire only for callers that bypass config validation — which tests do today (`tests/rag/ingestion/test_crawler_redirects.py:236`, `tests/rag/ingestion/test_robots.py:462-464`). State that in one comment at the constant definition rather than at each guard site, because after the change the guard reads the named constant, which is what makes the role visible at the site. Alternative: a comment at each of the three sites; compatibility impact: three comments to keep in sync, which is the same duplication this Plan removes.
- Behavior is unchanged: every accepted and rejected `(lang, text)` pair produces the same outcome and the same log level as today, and the three log messages keep their text and levels.
- Order: write the tests that pin the single source first (they fail), then replace one literal at a time — `scripts/rag/ingestion/crawl_persister.py` (`:145` then `:77`), `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py` — then the definition's derivation and comment, then run the gate set.

## Requirements
- `REQ-001`: `_SUPPORTED_LANGS` is the single definition of the accepted set in `scripts/rag/ingestion/`, and it has at least one import and one use.
- `REQ-002`: the hint domain has one definition, expressed as `_SUPPORTED_LANGS | {"auto"}`, and `scripts/rag/ingestion/crawler.py`'s `--lang` `choices` derive from it instead of restating it.
- `REQ-003`: the three rejection guards decide through that definition while keeping their current message text, log level, return value, and skip behavior.
- `REQ-004`: one comment at the definition states that the guards are a backstop for callers that bypass config validation, naming the hint validators that are the enforcement point.
- `REQ-005`: tests pin the single source — identity of the imported constant in `scripts/rag/ingestion/crawl_persister.py` and `scripts/rag/ingestion/orchestrator.py` — and reach the orchestrator guard, which no test reaches today.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify (add two tests, written before the refactor; existing tests unchanged) | The file is the owner of the lang-policy tests; it must gain the single-source identity assertion and the orchestrator-guard case that no test reaches today | `REQ-005` / AC-2, AC-5 | `test_unsupported_lang_returns_zero_and_writes_nothing` (`:181`) and `TestSaveHttpSkipContract` (`:241-271`, whose `test_skip_branches_return_none_and_write_nothing` at `:253` is parametrized on `lang="de"` at `:248`) are the existing characterization; `test_written_envelope_keys_come_from_the_canonical_constants` (`:107`) is the existing precedent for asserting a module reads the canonical constant; no `lang="de"` case exists anywhere else in `tests/rag/ingestion/` (checked in Step 2) | itself | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Two inline literals (`:77` local path, `:145` HTTP path) must read the imported constant while keeping the WARNING messages, the return values (`0`, `None`), and the skip contract | `REQ-001`, `REQ-003` / AC-1, AC-3 | `:77` `if resolved_lang not in frozenset({"en", "ja"})` with the `WARNING` at `:78-80`; `:145` `if lang not in frozenset({"en", "ja"})` with the `WARNING` at `:146`; the file already imports `detect_lang` and `url_to_slug` from `rag.ingestion.crawler_utils` at `:23-26`, so the import block gains one name and `ruff` rule `I` orders it (checked in Step 2) | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | The guard that decides whether to persist a crawled page must read the imported constant while keeping its `DEBUG` message and `return` shape | `REQ-001`, `REQ-003` / AC-1, AC-3 | `:309` `if resolved_lang not in frozenset({"en", "ja"})` with `logger.debug` at `:310`; the file already imports from `rag.ingestion.crawler_utils` at `:30-32` (checked in Step 2); the guard's message level differs from the persister's, which REQ-003 preserves | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | `--lang` `choices` must be derived from the single hint definition instead of restating the set | `REQ-002` / AC-4 | `choices=["en", "ja", "auto"]` at `:184` is the only CLI spelling of the hint domain; no test in `tests/` exercises `main()`'s `choices`, and no test asserts the help text (checked in Step 2); `main()` is imported by `tests/rag/ingestion/test_crawler_targets_file.py:11`, which stays green because the accepted set is unchanged | `tests/rag/ingestion/test_crawler_targets_file.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify (definition derivation and one comment) | The definition must become the authority: `_VALID_HINT_LANGS` is expressed as the accepted set plus `auto`, and one comment states that the guards are a backstop | `REQ-002`, `REQ-004` / AC-1, AC-4, AC-5 | `_SUPPORTED_LANGS` at `:29` is defined and read only by the `language_resolver.py:26` docstring (checked in Step 2); `_VALID_HINT_LANGS` at `:31` is read at `:80` and `:318`, and both error messages use `sorted(_VALID_HINT_LANGS)`, so the derivation keeps the message ordering (checked in Step 2) | `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/language_resolver.py` | Its `resolve_lang` docstring (`:26`) is the only place the constant is named today; after the change the promise is enforced by the guards, so no wording change is required there | `REQ-001`; Out-of-Scope decision recorded in Assumptions |
| `scripts/rag/ingestion/document_persistence.py` | `:17` is the only other copy of the set in the repository and the ingestion batch's allocation; the change must not merge the two | `REQ-001`; Out-of-Scope |
| `tests/rag/ingestion/test_crawler_targets_file.py` | `:47-53` pins the hint-domain rejection message that the derivation must not change | `REQ-002` / AC-4 |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Confirms the crawler required-key set is unaffected; the lang values are validated through `parse_target_urls`, not through config keys | `REQ-002` |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | `:82` names the accepted `crawl_file` values and `:87` the `en` fallback; both must still match the single owner after the change, and neither is edited | AC-6 |
| `docs/21_rag/rag_05_01-configuration-reference.md` | `:38` names `target_urls` as `[url, lang]` pairs without listing the accepted values, so the page cannot go stale from this change | AC-6 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | `:128` documents the config-validation rejection, not the three guard branches; read to confirm the log-level divergence stays as recorded | `REQ-003` / AC-3 |
| `pyproject.toml` | `[tool.coverage.run] omit` at `:175-176` excludes `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/crawler_utils.py`, which limits what `diff-cover` can measure for this Plan | Validation plan |
| `scripts/rag/utils.py` | `MIN_TEXT_LENGTH_FOR_DETECTION` is the settled threshold the guard backstop relies on; unchanged | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n 'frozenset\(\{"en", "ja"\}\)' scripts/rag/ingestion` returns exactly one hit (`scripts/rag/ingestion/crawler_utils.py:29`), and `rg -n "_SUPPORTED_LANGS" scripts/rag/ingestion` shows at least two importing modules plus the definition.
- AC-2 (`REQ-005`): the new identity assertion passes and names the constant as the object imported in `scripts/rag/ingestion/crawl_persister.py` and `scripts/rag/ingestion/orchestrator.py`; the new orchestrator-guard case passes.
- AC-3 (`REQ-003`): the three log messages and their levels are unchanged (`DEBUG` at `scripts/rag/ingestion/orchestrator.py:310`, `WARNING` at `scripts/rag/ingestion/crawl_persister.py:78-80` and `:146`), and the skip return values (`0`, `None`) are unchanged.
- AC-4 (`REQ-002`): `rg -n '"en", "ja", "auto"' scripts/rag/ingestion` returns only the definition line, and `--lang` `choices` accept the same set as the config hint validation.
- AC-5 (`REQ-004`): the definition carries one comment naming the guards as a backstop and naming `parse_target_urls` and `parse_targets_file` as the enforcement point.
- AC-6 (documentation): `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:82` and `docs/21_rag/rag_05_01-configuration-reference.md:38` match the single owner without being edited, and no `docs/` file changes in this Plan.
- AC-7 (behavior gate): `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_config_validation.py -q` is green with the existing test functions unmodified; `uv run pytest tests/rag/ingestion -q` is green at or above the recorded baseline `514 passed` and `uv run pytest tests/rag -q` at or above `1050 passed` (both measured at HEAD `d7e99d625b023b0a8c60392fed650058afff1efb`).
- AC-8 (`REQ-001`, `REQ-005`): mutation check — temporarily add `"de"` to `_SUPPORTED_LANGS` and confirm `test_unsupported_lang_returns_zero_and_writes_nothing` fails; revert. This is the check that proves the guards read the constant rather than a copy of it.

## Tests
- `REQ-005` (`tests/rag/ingestion/test_crawl_persister_lang.py`, written first): add the single-source assertion in the style of `test_written_envelope_keys_come_from_the_canonical_constants` — `crawl_persister._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS` and `orchestrator._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS` — and one case that reaches the orchestrator guard with an unsupported lang through `crawl_site`, asserting the skip shape (nothing persisted, `DEBUG` recorded). Both fail against the current implementation, which is the intended order.
- Characterization (existing, unmodified): `test_unsupported_lang_returns_zero_and_writes_nothing` (`:181`) and `test_skip_branches_return_none_and_write_nothing` (`:241-271`) must pass unmodified; they are the behavior lock for `REQ-003`.
- `REQ-002` (`tests/rag/ingestion/test_crawler_targets_file.py`, read only): `test_parse_targets_file_invalid_lang` (`:47-53`) keeps the message text, which is the check that the hint-domain derivation did not change the accepted set or its message ordering.
- Mutation check (AC-8) after Phase 5, with the change reverted before the commit.
- Run `uv run pytest tests/rag/ingestion -q` before and after; any delta other than the two new tests means the refactor was not mechanical. Then `uv run pytest tests/rag -q` for the impact-based suite.

## Documentation Impact
- N/A: no documentation must be updated. `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (the doc `docs/00_index.md`'s "Document References by Task" row for `crawler.py changes` names for the crawler pipeline) already states the accepted `crawl_file` values at `:82` and the `en` fallback at `:87`, and `docs/21_rag/rag_05_01-configuration-reference.md` does not enumerate the accepted lang values, so the change makes the code match the documentation rather than the reverse. Confirm the two pages read back against the single owner as AC-6; the `crawler.py:5` docstring claim that names only `{en,ja}` is `crawlrev012`'s scope, not this Plan's.

## Assumptions
- The three guard sites are a defensive backstop, not the enforcement point. This is the recommendation recorded for the issue's open question, taken on repository evidence: the hint validators (`scripts/rag/ingestion/crawler_utils.py:80`, `:318`) already reject a hint outside the domain, and the only known callers that bypass config validation are tests. It is a judgment, not an owner confirmation.
- Expressing the hint domain as `_SUPPORTED_LANGS | {"auto"}` keeps every observable value identical: `sorted()` of the derived set is the same list the literal produces, so the two error messages at `:82` and `:320` are unchanged. Recorded as the recommended answer to the issue's third open question.
- The crawler set stays separate from `scripts/rag/ingestion/document_persistence.py:17`; no assumption is made that the two stages should share one owner, because that decision belongs to the ingestion batch.
- `ruff` rule `I` (isort, selected at `pyproject.toml:110`) sorts the added name in the existing multi-name import blocks, so the import block text changes even though behavior does not; `uv run ruff check scripts/rag/ingestion` is the gate that shows it.
- The issue's constraint that the two named test files pass "unmodified" is read as: the existing test functions are unchanged, while `tests/rag/ingestion/test_crawl_persister_lang.py` gains the two new tests its own Testing Expectations request.
- `tests/rag/ingestion/test_crawler_targets_file.py` requires no change, so it is a reference row rather than a target row; the issue lists it among target areas, and this is the verification finding that resolves it.
- plan-to-implementation-procedure cycle findings (re-verified at HEAD): the source issue has moved to `issues/done/`, the only file the freshness check reports changed; the other 31 cited files are unchanged since the Evidence revision and every cited line re-reads as claimed (`scripts/rag/ingestion/crawler_utils.py:29`, `:31`, `:80`, `scripts/rag/ingestion/crawler.py:184`, `scripts/rag/ingestion/orchestrator.py:309`, `scripts/rag/ingestion/crawler_utils.py:318`, `scripts/rag/ingestion/crawl_persister.py:145-146`, `:77-80`, `docs/21_rag/rag_05_04-error-handling-reference.md:128`, `pyproject.toml:110` and `:175-176`). `tests/rag/ingestion` is green at 514 passed, `tests/rag/ingestion/test_crawl_persister_lang.py` at 15 passed; `radon cc -s -n C` reports the three recorded C (11) blocks and no C block in `crawl_persister.py`; the four recorded module sizes match. One citation defect was corrected: the bare `crawl_persister.py:73-76` in Scope, and the stale `Source issue` path. The five cross-plan overlaps naming this Plan (crawl_persister.py with crawlrev003/005/007/011, crawler.py with crawlrev003/004/006/008/011/012/013, crawler_utils.py with crawlrev010/011/012/013, orchestrator.py with crawlrev003/004/005/006/008/009/010/011/013, test_crawl_persister_lang.py with crawlrev003/007) are judged compatible: each sibling edits a different region of the same file and none touches the lang guards, the `choices` argument, or the two lang constants; this Plan lands first in the recommended order. Recorded in the generated documents' Assumptions. UNK-02 stays a recommendation needing owner confirmation before the implementation commit, so it is carried as a caveat in row 5's Assumptions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is a supported-language constant meant to be shared with the ingestion side (`scripts/rag/ingestion/document_persistence.py:17`), or does each stage own its own accepted set? | No document states a preference; the two sets are independent copies today | Recommendation recorded and taken per the owner instruction: each stage keeps its own set, because the crawler decides what to save and the ingester decides what to insert, and the ingestion batch's allocation is open. Revisit when that issue's plan names the shared owner | False |
| UNK-02 | Are the three guards enforcement or backstop? | No test pins either reading for the orchestrator guard | Recommendation recorded and taken: backstop, stated in one comment at the definition (`REQ-004`), with the enforcement point named in the same comment. Confirm with the owner before the implementation commit | False |
| UNK-03 | Should `_VALID_HINT_LANGS` be derived from `_SUPPORTED_LANGS` or stay a second literal? | No document states a preference | Recommendation recorded and taken: derive it (`REQ-002`), because it removes the possibility of the two lists disagreeing and the observable messages and accepted set stay identical. Compatibility impact of the alternative: the two definitions can drift, which is the defect this Plan exists to fix | False |
| UNK-04 | Whether `docs/21_rag/rag_05_04-error-handling-reference.md` should gain a row for the three guard branches, which it does not document today | `:128` documents only the `ValueError` config path; the guard branches are not in that table | Recommendation recorded and taken: no documentation change, because unifying the log shapes is out of scope and a table row for three divergent shapes would record the divergence the issue does not ask to fix. If the owner wants the divergence documented, that is a separate documentation issue | False |
| UNK-05 | `crawlrev011` may delete `scripts/rag/ingestion/language_resolver.py`, the module whose docstring names the constant | No plan exists for it yet; the issue remains in `issues/` | This Plan should land first so the merged module imports a constant that already has consumers. Recorded as `False` because this Plan does not need it done before implementation | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |

Blast radius basis: no signature, return type, or public API changes, so the code rows are Low. `scripts/rag/ingestion/crawler.py` is Medium because it is the CLI entry point read by 8 test modules, and `scripts/rag/ingestion/crawler_utils.py` is Medium because the definition is read by 8 importing modules plus the three test modules that exercise the hint validators. Import counts measured in Step 5: `crawl_persister` 2 scripts + 1 test, `orchestrator` 1 script + 1 test, `crawler_utils` 8 scripts + 3 tests.

## Design
- Consumer scan (`tools/scan_change_consumers.py --seed _SUPPORTED_LANGS`, run once in this cycle; candidates only, testmon state line read: `used`, state 2.6 days old). Recorded per `templates/plan.md`: the definition (`scripts/rag/ingestion/crawler_utils.py`) and the docstring reference (`scripts/rag/ingestion/language_resolver.py`) are rows above. Of the `[patch-or-import]` candidates, `tests/rag/ingestion/test_crawler_targets_file.py` is a reference row; `tests/rag/ingestion/test_crawler_network_policy.py` and `tests/rag/ingestion/test_crawler_redirects.py` are `not affected: they import other symbols from the module and assert address-policy behavior, which this change does not touch`. The nine testmon candidates are `not affected: the change is behavior-preserving, so their existing assertions stay valid`; they are the impact-based test set run by `uv run pytest tests/rag/ingestion -q` — `test_crawl_persister_lang.py` (target row 1), `test_crawler_config_validation.py` (reference), `test_crawler_integration.py`, `test_crawler_network_policy.py`, `test_crawler_redirects.py`, `test_crawler_retry_boundary.py`, `test_crawler_targets_file.py` (reference), `test_ingestion_freshness.py`, `test_robots.py`. None of them needs editing, so only the target row 1 and the two reference rows are recorded as rows.
- Single authority: the definition lives in `scripts/rag/ingestion/crawler_utils.py`, the module both guards already import from, so no new module or helper is introduced; adding a small module for one set would be a new abstraction with no consumer, which `Deletion-First` would reject. Alternative: move the set to `scripts/shared/` — compatibility impact: it creates a cross-layer import from `rag` to `shared`, which `.importlinter` permits but the issue's Constraints exclude (`No dependency on scripts/db/, scripts/shared/, or scripts/mcp_servers/`).
- Guard role: one comment at the definition, not three per-site comments, per Implementation Intent.
- Validation quality baseline (Step 5, all four tools run on the Python targets): `radon cc -s -n C` — `scripts/rag/ingestion/crawler_utils.py` C (11) at `resolve_and_classify`, `scripts/rag/ingestion/orchestrator.py` C (11) at `CrawlOrchestrator.crawl_site`, `scripts/rag/ingestion/crawler.py` C (11) at `main`, `scripts/rag/ingestion/crawl_persister.py` no C or higher block; the change adds no branch, so no grade moves. `vulture --min-confidence 80` — nothing in these four files, which is the finding that the dead constant is invisible to the repository's dead-code gate; the new identity test is the gate that replaces it. `bandit -c pyproject.toml` — no finding in the four files. `diff-cover` — measured per-file line coverage at HEAD: `crawl_persister.py` 92.42%, `orchestrator.py` 99.29%, `language_resolver.py` 69.23%, and `crawler.py` and `crawler_utils.py` are in `[tool.coverage.run] omit` (`pyproject.toml:175-176`), so changed lines in those two targets cannot be measured by `diff-cover`; the gate applies to `crawl_persister.py` and `orchestrator.py` only, and `crawl_persister.py` is the row closest to the 90% threshold.
- Predictable fallout check: module size — `crawl_persister.py` 6778 B, `orchestrator.py` 14309 B, `crawler_utils.py` 12178 B, `crawler.py` 9805 B, all far below the 32768 B gate, so no split row is required; skill size — N/A, no covered instruction file gains text; pinned counts — searched `tests/` for assertions pinning the accepted-language count, the `--lang` choices, or the help text: none found, so no test pins a count (checked in Step 2); tool inventory — N/A, no tool added or removed; generated blocks — `rg -n "_SUPPORTED_LANGS|_VALID_HINT_LANGS" docs/ tools/` returns nothing, so no generated-reference domain is touched and `tools/check_contract_drift.py` and `tools/generate_reference_table.py --check` see no change. `tools/check_docstrings_baseline.txt` already baselines `rag/ingestion/crawl_persister.py`, `rag/ingestion/crawler_utils.py`, `rag/ingestion/orchestrator.py` as `missing separator`; this Plan changes no docstring, so the baseline entries stay as they are.
- Import-layer contract: the change stays inside `rag.ingestion`; `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept, 0 broken at HEAD, and no new cross-layer import is introduced (the added imports are within `rag.ingestion.crawler_utils`, which both modules already import). Operational dependency inspection: N/A — no port, no DB file, no persisted schema, no dependency upgrade is involved.

## Implementation steps
1. **Phase 1: Pin the single source with failing tests**
   - [ ] Add the identity assertion and the orchestrator-guard case to `tests/rag/ingestion/test_crawl_persister_lang.py` (REQ-005; File Path row 1), leaving the existing test functions unmodified, and confirm both fail against the current implementation before Phase 2.
2. **Phase 2: Read the constant in the persister**
   - [ ] Add the import and replace the inline literal in `scripts/rag/ingestion/crawl_persister.py` at line 145, run `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q`, then replace the one at line 77 and run the same file again (REQ-001, REQ-003; File Path row 2). Do not change the message text, the level, or the return values.
3. **Phase 3: Read the constant in the orchestrator**
   - [ ] Add the import and replace the inline literal in `scripts/rag/ingestion/orchestrator.py` at line 309 (REQ-001, REQ-003; File Path row 3), keeping the `DEBUG` message and the `return` shape.
4. **Phase 4: Derive the CLI hint domain**
   - [ ] Replace the `choices` list in `scripts/rag/ingestion/crawler.py` at line 184 with `sorted(_VALID_HINT_LANGS)` and add the import (REQ-002; File Path row 4). Run `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py -q`, which exercises `main()`.
5. **Phase 5: Make the definition the authority**
   - [ ] Express `_VALID_HINT_LANGS` as the accepted set plus `auto` in `scripts/rag/ingestion/crawler_utils.py` and write the one backstop comment above the definitions at lines 29-31, naming `parse_target_urls` and `parse_targets_file` as the enforcement point (REQ-002, REQ-004; File Path row 5).
6. **Phase 6: Verification**
   - [ ] Run the mutation check of AC-8 and revert it.
   - [ ] Run `uv run ruff format --check`, `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80`, `uv run bandit -r scripts/ -c pyproject.toml` (all Requirement IDs; File Path rows 2-5).
   - [ ] Run `uv run pytest tests/rag/ingestion -q` then `uv run pytest tests/rag -q`; the new tests pass and the existing lang and targets-file tests pass unmodified, against the recorded baselines `514 passed` and `1050 passed`.
   - [ ] Run `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`, accepting that the two coverage-omitted targets are not measured (`pyproject.toml:175-176`).
   - [ ] Read back `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:82` and `docs/21_rag/rag_05_01-configuration-reference.md:38` against the single owner (AC-6); no documentation edit is expected.
   - [ ] Hand off to `skills/deploy/SKILL.md`: N/A, no `config/` or deploy line changes; the four Python targets are rsynced by `deploy/deploy.sh` as a whole and no service restart is required for a behavior-preserving refactor. No test pins the accepted set, so no CI gate re-check is needed beyond the commands above.
   - [ ] Record in the commit message which recommendations were taken (backstop role, derivation, separate stage ownership), and which test proves the single source.

### Release units
**Unit**: single-source language constant | **Phases**: 1, 2, 3, 4, 5 | **Reason**: Phase 1's tests assert identity that only exists after the imports land in phases 2, 3, and 4, so Phase 1 cannot be validated alone and no single member phase passes validation on its own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Red-first check | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` before Phase 2 | The two new tests fail; the existing functions pass |
| `scripts/rag/ingestion/crawl_persister.py` | Unit (skip branches, one literal at a time) | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after each replacement | Existing characterization tests pass unmodified; the identity assertion passes after Phase 2 |
| `scripts/rag/ingestion/orchestrator.py` | Unit (guard reached through `crawl_site`) | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_crawler_integration.py -q` | The new orchestrator-guard case passes and the existing skip-shape assertions stay green |
| `scripts/rag/ingestion/crawler.py` | Integration (`main()` through `tests/rag/ingestion/test_crawler_targets_file.py`) | `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py -q` | The rejected-value message text is unchanged; `--lang` accepts the same set |
| `scripts/rag/ingestion/crawler_utils.py` | Unit (hint validators) | `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_config_validation.py -q` | Green; `sorted(_VALID_HINT_LANGS)` produces the same list as before |
| All Python targets | Static analysis | `uv run ruff check scripts/rag/ingestion`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No new finding; the import block is isort-clean; 10 contracts kept |
| `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/orchestrator.py` | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Changed lines at or above 90%; the two omitted files are reported as not measured |
| `scripts/rag/ingestion/crawler_utils.py` | Mutation check | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` with `"de"` added to the constant, then reverted | The unsupported-lang test fails, proving the guards read the constant |
| Documentation | Read-back | `rg -n "en.*ja.*auto" docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | `:82` still matches the single owner; no edit made |
| Full suite | Regression | `uv run pytest tests/rag -q` | 1050 passed or more against the baseline measured at HEAD `d7e99d625b023b0a8c60392fed650058afff1efb` |

## Risks
- **Risk**: `ruff` rule `I` reports an unsorted import after the name is added → **Mitigation**: run `uv run ruff check scripts/rag/ingestion` after each import change, per the issue's AI Implementation Instruction; the import block is reformatted by `uv run ruff format` only if the added name changes its sort order.
- **Risk**: `sorted(_VALID_HINT_LANGS)` changes the order of the accepted values in the two error messages (`must be one of {sorted(...)}`), which `tests/rag/ingestion/test_crawler_targets_file.py:47-53` matches on text → **Mitigation**: the derivation produces the same members as today, and `sorted()` of the derived set yields the same ordering as `sorted()` of the literal, so the message is byte-identical; AC-4 and the targets-file test are the check.
- **Risk**: A test that asserts module-level identity can pass even when the guard uses a different copy, if the assertion is written against the definition rather than the imported name → **Mitigation**: write the assertion as `module._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS` for both modules, and confirm AC-8's mutation check fails after the refactor.
- **Risk**: `tests/rag/ingestion/test_crawl_persister_lang.py`'s file docstring declares a narrower scope than the two new tests (orchestrator guard, cross-module identity) → **Mitigation**: the file already covers dispatch through `WebCrawler.crawl()` at `:194-208`, so the new case is within its existing shape; if the file's scope line becomes inaccurate, update that docstring in the same change rather than opening a new test module.
- **Risk**: `crawl_persister.py` is the target closest to the 90% `diff-cover` threshold (92.42%), and the coverage-omitted targets cannot be measured → **Mitigation**: the change adds no new branch, so the measured line count does not grow; run the coverage gate and report the two omitted files explicitly rather than treating the gate as passed for them.
- **Risk**: The role decision (backstop) could be wrong if a production caller bypasses config validation → **Mitigation**: searched the repository for callers of `crawl_site` outside `WebCrawler.crawl()` (`scripts/rag/ingestion/crawler.py:143`) and found none under `scripts/`; the decision is recorded as a recommendation in Unknowns (UNK-02) and named in the commit message.
- **Risk**: `crawlrev011` may delete `scripts/rag/ingestion/language_resolver.py`, which is the only place the constant's name appears in code today → **Mitigation**: after this Plan the constant has real consumers, so the merge no longer depends on the docstring reference; the ordering is recorded in Scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing single-source and orchestrator-guard tests | Completed | — | 20261217-111516 |  |
| 2 | Read the constant in `scripts/rag/ingestion/crawl_persister.py`, one literal at a time | Completed | — | 20261217-111516 |  |
| 3 | Read the constant in `scripts/rag/ingestion/orchestrator.py` | Completed | — | 20261217-111516 |  |
| 4 | Derive the CLI hint domain in `scripts/rag/ingestion/crawler.py` | Completed | — | 20261217-111516 |  |
| 5 | Make the definition the authority in `scripts/rag/ingestion/crawler_utils.py` and write the role comment | Completed | — | 20261217-111516 |  |
| 6 | Mutation check, static-analysis gates, targeted and full pytest, coverage, documentation read-back | Completed | 20261217-111600 | 20261217-111600 | mutation check: adding fr to _SUPPORTED_LANGS made test_unsupported_lang_returns_zero_and_writes_nothing fail, reverted. Static gates green (ruff format/check, mypy 729 files, lint-imports 10 kept, check_docstrings no new violation, module size OK, vulture and bandit no finding in the four targets). tests/rag/ingestion 518 passed (baseline 514), tests/rag 1100 passed (baseline 1050), full suite 19844 passed 1 skipped, diff-cover 100 percent on measured changed lines. Docs read-back: rag_02_02:82 and rag_05_01:38 match the single owner, no docs edit. Taken recommendations UNK-01, UNK-02, UNK-03. Deploy handoff N/A. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261216-211255_01_tests_rag_ingestion_test_crawl_persister_lang.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261216-211255_02_scripts_rag_ingestion_crawl_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-211255_03_scripts_rag_ingestion_orchestrator.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-211255_04_scripts_rag_ingestion_crawler.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261216-211255_05_scripts_rag_ingestion_crawler_utils.py.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261214-221002_crawlrev002_language-whitelist-duplication.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-233936
- **Evidence revision**: d7e99d625b023b0a8c60392fed650058afff1efb
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawler_utils.py` — the full list of `File Path` values from `Implementation Target Files` above

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-005 |  | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1 | AC-2, AC-5 | `tests/rag/ingestion/test_crawl_persister_lang.py` |  |
| REQ-001 |  | `scripts/rag/ingestion/crawl_persister.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_crawl_persister_lang.py` |  |
| REQ-003 |  | `scripts/rag/ingestion/crawl_persister.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_crawl_persister_lang.py` |  |
| REQ-001 |  | `scripts/rag/ingestion/orchestrator.py` | 3 | AC-1, AC-3 | `tests/rag/ingestion/test_crawl_persister_lang.py` |  |
| REQ-003 |  | `scripts/rag/ingestion/orchestrator.py` | 3 | AC-1, AC-3 | `tests/rag/ingestion/test_crawl_persister_lang.py` |  |
| REQ-002 |  | `scripts/rag/ingestion/crawler.py` | 4 | AC-4 | `tests/rag/ingestion/test_crawler_targets_file.py` |  |
| REQ-002 |  | `scripts/rag/ingestion/crawler_utils.py` | 5 | AC-1, AC-4, AC-5 | `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_config_validation.py` |  |
| REQ-004 |  | `scripts/rag/ingestion/crawler_utils.py` | 5 | AC-1, AC-4, AC-5 | `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_config_validation.py` |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-211255 -->

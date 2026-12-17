## Goal
- Give the two sub-2 KB crawler wrapper modules one module home, and give the short-text language rule one owner, so each merged behavior has a test that names it.

## Priority
Medium

## Scope
- **In-Scope**:
  - New `scripts/rag/ingestion/page_content.py` holding `ContentExtractor` and `LanguageResolver`; `scripts/rag/ingestion/content_extractor.py` and `scripts/rag/ingestion/language_resolver.py` are deleted and the import sites in `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py` are repointed.
  - Option A taken: both classes kept, no signature change. Option B (dissolving `LanguageResolver` into `crawler_utils.py`) rejected with reasons in Assumptions.
  - The short-text/auto language rule gets one owner: `resolve_auto_lang(text)` in `scripts/rag/ingestion/crawler_utils.py` next to `detect_lang`, read by the resolver's `auto` branch and by `scripts/rag/ingestion/crawl_persister.py`'s `auto` branch. Behavior-preserving, equivalence verified in Design.
  - `min_chunk` becomes a required constructor parameter (the `= 0` default is removed).
  - The empty `if TYPE_CHECKING:` block and the `TYPE_CHECKING` import are deleted; `BeautifulSoup` stays a runtime import.
  - New characterization tests for the four behaviors the Issue names: title fallback, the `<pre>` length filter, the short-text `auto` rule, the non-`auto` fallthrough.
  - `tools/check_docstrings_baseline.txt` loses the two rows for the deleted files; the new module's docstring satisfies the separator rule instead of inheriting a grandfathered row.
- **Out-of-Scope**: the accepted-language constants and the CLI `choices` derivation (crawlrev002); `# noqa: E402` placement and PLC0415 (crawlrev005); `scripts/rag/ingestion/link_discovery.py`; `scripts/rag/ingestion/chunk_splitter.py`'s `min_chunk` validation; the crawler `min_chunk` versus chunk-stage `min_chunk` policy question; the facade attribute names `content_extractor` and `language_resolver`; `scripts/rag/utils.py`'s `MIN_TEXT_LENGTH_FOR_DETECTION` and `_CJK_RATIO_THRESHOLD` values.
- **Dependencies**: should land after crawlrev005 so the merged module's import block is a top-block runtime block with no suppression, rather than inheriting the false "avoid circular imports" rationale; and after crawlrev002, which decided the accepted-language constant's owner and explicitly handed the duplicated `auto` resolution to this Plan. Landing after crawlrev003 keeps `min_chunk` required consistent with the keyword-only constructor convention that plan establishes.
  - **Depends on**: plans/20261216-071041_crawlrev005_dead-e402-suppressions.md | phase all | crawlrev005 already names the three `# noqa: E402` suppressions in these two files; landing 011 first shrinks that plan's target list by two files and three suppressions, so one order must be recorded — this Plan takes 005 first
  - **Depends on**: plans/20261215-233936_crawlrev002_language-whitelist-duplication.md | phase all | crawlrev002 decides the accepted-set constant's owner before the merged module inherits it, and its Out-of-Scope section assigns the duplicated `auto` resolution to this Plan, which is the requirement REQ-004

## Background
`scripts/rag/ingestion/content_extractor.py` (1515 B, 48 lines) is one class that wraps `crawler_utils.extract_text` plus BeautifulSoup selection; `scripts/rag/ingestion/language_resolver.py` (1102 B, 32 lines) is a stateless class that adds a hint rule on top of `crawler_utils.detect_lang`. Each has exactly one production use in `scripts/rag/ingestion/orchestrator.py` (`extract_content` and `resolve_lang`), and both are constructed by `scripts/rag/ingestion/crawler.py`. `LanguageResolver` has no `__init__`, no cache, and no lifecycle; `ContentExtractor` holds one value, `min_chunk`, whose default `0` is unreachable because `crawler.py` reads the key from the required-keys set and `config/crawler.toml` sets 40.

Step 2 corrections to the Issue's wording:
- `rg -rn "ContentExtractor|LanguageResolver" tests` returns nothing at the evidence revision. The test contact is lowercase keyword arguments (`content_extractor=MagicMock()`, `language_resolver=MagicMock()`) plus two `MagicMock` attribute reads in `tests/rag/ingestion/test_crawler_retry_boundary.py`; no test constructs either class. The conclusion is unchanged, the quoted grep result is not.
- The duplicated length precondition produces the same observable answer for the same input: `detect_lang` returns `None` for text shorter than `MIN_TEXT_LENGTH_FOR_DETECTION`, so `detected or "en"` and `detected if detected is not None else hint_lang` reproduce the resolver's short-text branch exactly. The two modules do not disagree today; the resolver's guard is a redundant re-test, which is why REQ-004 can remove it without a behavior change.
- The Issue's `chunk_preparation.py` claim is false at the evidence revision: that module contains no language code, so the second consumer of `detect_lang` is `scripts/rag/ingestion/crawl_persister.py`, and its `auto` branch is the duplication crawlrev002 handed here.
- `uv run mypy scripts` reports 508 source files at the re-measured revision `5e8a0d425` (512 at the original evidence revision, not the Issue's 516); after this change it reports 507 (two files deleted, one added), so the pinned count is restated as "green with no new files".
- The Issue's `# noqa` acceptance criterion (`16 → 13`) is only true if this Plan lands before crawlrev005. Under the chosen order crawlrev005 removes all 16 first, so the criterion here is stated as: the merged module contains no `# noqa: E402` suppression and no "avoid circular imports" comment.
- The 2 KB criterion is satisfiable only by Option A. Option B's `page_content.py` would hold `ContentExtractor` alone, about 1.5 KB, and would itself be under 2048 B, re-failing the same criterion. No tool enforces a lower size bound; the enforced gate is `tools/check_module_size.py`'s 32768 B baseline gate, and `tools/check_module_size_baseline.txt` has no `rag/ingestion` rows.

## Problem
- Two modules and two classes carry four public names and one production line each; the wrapper is thinner than what it wraps.
- No test constructs either class, so a change to either file cannot be verified by a test that names the changed behavior. That absence is why the redundant length re-test has survived.
- The `auto` rule is written twice: `scripts/rag/ingestion/crawler_utils.py` (`detect_lang` plus its length guard) and `scripts/rag/ingestion/crawl_persister.py` (`detect_lang(content) or "en"`), and the resolver's `auto` branch is a third spelling of the same fallback.
- `ContentExtractor`'s `min_chunk = 0` default encodes a policy the configuration never allows ("keep every `<pre>` block").
- The empty `if TYPE_CHECKING: pass` block is the only such block in the package and reads like a deleted import that left its host behind.
- `LanguageResolver` is a stateless class, so the orchestrator's collaborator graph shows five collaborators where two are stateless adapters.

## Reason for Change
- The ingestion batch explicitly declined to file this merge and named this batch as the filer, so the 2 KB sweep needs an action on the only pair it identified in the crawler's allocation.
- crawlrev002 handed the duplicated `auto` resolution to this Plan; resolving it here gives the rule one owner instead of a comment.
- The untested-wrapper finding is the same class as the docstring-class-miscount finding: a stated structure (one concern per module) with nothing that verifies the concern.

## Implementation Intent
Write the characterization tests first against the current two files and run them green; they are the merge's only safety. Then create `scripts/rag/ingestion/page_content.py` by moving the two class bodies, repoint the import sites, delete the two files, and re-run the targeted suite. The single-owner change for the `auto` rule is its own commit after the move is green, so a rule change is never entangled with a file move. The `min_chunk` contract change and the `TYPE_CHECKING` block deletion are separate commits from the move. Order: tests → move → housekeeping (`TYPE_CHECKING`, `min_chunk`) → `auto` single owner → baseline and gates.

## Requirements
- `REQ-001`: Create `scripts/rag/ingestion/page_content.py` containing `ContentExtractor` and `LanguageResolver`; delete `scripts/rag/ingestion/content_extractor.py` and `scripts/rag/ingestion/language_resolver.py`; repoint the import sites in `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py`. The new module's imports are top-block runtime imports with no `# noqa: E402` suppression and no "avoid circular imports" comment (the shape crawlrev005 established), and its module docstring is in the separator form (`scripts/rag/ingestion/page_content.py` em-dash description) rather than the grandfathered two-line form.
- `REQ-002`: Delete the empty `if TYPE_CHECKING:` block and the `TYPE_CHECKING` import; `BeautifulSoup` remains a runtime import because `extract_code_blocks` annotates it.
- `REQ-003`: `ContentExtractor.__init__` takes `min_chunk` as a required parameter with no default; `scripts/rag/ingestion/crawler.py` is the only production caller and already passes the configured value.
- `REQ-004`: One owner for the `auto` rule: `resolve_auto_lang(text) -> str` in `scripts/rag/ingestion/crawler_utils.py` next to `detect_lang`, returning `detect_lang(text) or "en"`. `LanguageResolver.resolve_lang` calls it for `hint_lang == "auto"` and keeps its non-`auto` fallthrough; `scripts/rag/ingestion/crawl_persister.py`'s `auto` branch calls it instead of restating `detect_lang(content) or "en"`. The merged module no longer imports `MIN_TEXT_LENGTH_FOR_DETECTION`, so the constant has one use site under `scripts/rag/ingestion/`. Behavior-preserving; the equivalence is the verified table in Design.
- `REQ-005`: Signatures and names that tests read stay: `ContentExtractor`, `extract_content`, `extract_code_blocks`, `LanguageResolver`, `resolve_lang`, the orchestrator constructor parameters `content_extractor` and `language_resolver`, and the facade attributes `crawler.content_extractor` and `crawler.language_resolver`. The orchestrator keeps five collaborators; no collaborator is dissolved.
- `REQ-006`: New `tests/rag/ingestion/test_page_content.py` characterizes the title fallback, the `<pre>` length filter under and over `min_chunk`, body text excluding extracted code blocks (the order dependency), the short-text `auto` rule, a 100-character Japanese text resolving to `ja`, and the non-`auto` fallthrough; plus one test that the shared `auto` owner answers for both call sites. `tests/rag/ingestion/test_crawler_retry_boundary.py` passes unmodified.
- `REQ-007`: `tools/check_docstrings_baseline.txt` loses the rows for the two deleted paths and gains none, because the new module satisfies the separator rule; the baseline edit and the new file land in the same commit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/page_content.py` | New (create) | Holds `ContentExtractor` and `LanguageResolver`, moved from the two deleted modules, with a separator-form module docstring and top-block runtime imports | REQ-001, REQ-002, REQ-004, REQ-005; AC-1, AC-2, AC-4 | Sizes measured at the evidence revision (1515 B and 1102 B); merged module estimated about 2.3 KB from the two bodies plus one header, which must be measured after the move; `tools/check_module_size_baseline.txt` has no `rag/ingestion` rows; the module's docstring must satisfy the separator rule instead of inheriting a baseline row | `tests/rag/ingestion/test_page_content.py` | Verified |
| `scripts/rag/ingestion/content_extractor.py` | Delete | Module removed by the merge; its only consumers are `crawler.py` and `orchestrator.py` | REQ-001, REQ-007; AC-2, AC-7 | Consumer scan for `ContentExtractor` returns the definition, the docstring line, the `crawler.py` import and construction, and the two orchestrator import and annotation sites; file coverage 79% (uncovered lines in `extract_code_blocks`) | `tests/rag/ingestion/test_page_content.py` | Verified |
| `scripts/rag/ingestion/language_resolver.py` | Delete | Module removed by the merge; its only consumers are `crawler.py` and `orchestrator.py` | REQ-001, REQ-004, REQ-007; AC-2, AC-3, AC-7 | Consumer scan for `LanguageResolver` returns the definition, the docstring line, the `crawler.py` import and construction, and the two orchestrator import and annotation sites; file coverage 69% (uncovered lines are the detection branch) | `tests/rag/ingestion/test_page_content.py` | Verified |
| `scripts/rag/ingestion/crawler.py` | Modify | Import lines repointed to the merged module; construction sites and the facade attributes unchanged | REQ-001, REQ-003, REQ-005; AC-2, AC-4 | Verified: two import lines, construction of both classes, and the facade docstring that lists the five components; `min_chunk` is read from the required-keys set, so the construction always passes a value | `tests/rag/ingestion/test_crawler_retry_boundary.py` (reads `crawler.language_resolver`), `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Import blocks repointed to the merged module; the annotations and the two internal carriers stay | REQ-001, REQ-005; AC-2, AC-4 | Verified: two import blocks that carry `# noqa: E402` pragmas today (removed by crawlrev005's decision, and the merged module inherits the top-block shape), two parameter annotations, two stored fields, and the two use sites in `crawl_site`; extraction and language resolution order stays (the language gate follows the resolver) | `tests/rag/ingestion/test_robots.py` (constructor doubles), `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Add `resolve_auto_lang` next to `detect_lang` as the single owner of the `auto` fallback | REQ-004; AC-3 | `detect_lang` already returns `None` for text shorter than `MIN_TEXT_LENGTH_FOR_DETECTION`, which is the verified basis of the equivalence table; module is 12378 B under the 32768 B gate and is in `pyproject.toml`'s coverage `omit` list, so changed lines there cannot be measured by `diff-cover`; crawlrev002's target row reads the accepted-set definitions in the same module (compatible, different concern) | `tests/rag/ingestion/test_page_content.py`, `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Its `auto` branch calls `resolve_auto_lang` instead of restating the fallback | REQ-004; AC-3 | Verified: the `auto` branch is `detect_lang(content) or "en"`, equal to the shared owner for every input; the file already imports from `rag.ingestion.crawler_utils`, and its non-`auto` branch (hint wins, no detection) is a genuine difference from `resolve_lang` and stays as written | `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_page_content.py` | Verified |
| `tests/rag/ingestion/test_page_content.py` | New (create) | Characterization tests for the four behaviors the Issue names, written before the move | REQ-006; AC-4, AC-5 | No test constructs either class today; test contact is `MagicMock` constructor doubles and two `MagicMock` attribute reads, so the behaviors have no direct test; changed lines must meet the `rules/toolchain.md` §7 `diff-cover` threshold of 90% | itself | Verified |
| `tools/check_docstrings_baseline.txt` | Modify | Remove the two rows for the deleted paths; add none | REQ-007; AC-7 | Rows for `rag/ingestion/content_extractor.py` and `rag/ingestion/language_resolver.py` both read `missing separator` at the evidence revision; the tool's rule is an em-dash separator plus a path prefix and a non-empty description | `uv run python tools/check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_crawler_retry_boundary.py` | The only test that reaches the real `resolve_lang` through the facade; it patches the attribute on the facade object, so it survives the move but not a class dissolution; must pass unmodified | REQ-005, AC-5 |
| `tests/rag/ingestion/test_robots.py` | Constructs the orchestrator with `MagicMock` doubles for both classes; argument-shape agnostic, so no modification is required | REQ-005 |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | `test_auto_short_text_falls_back_to_english` already guards the `auto` branch that REQ-004 redirects; it is the pass/fail signal for that commit | REQ-004, AC-3 |
| `scripts/rag/utils.py` | `MIN_TEXT_LENGTH_FOR_DETECTION` value and consumers; the value must not change, only the number of use sites | REQ-004, AC-3 |
| `config/crawler.toml` | `min_chunk` is a required key with value 40; the value and meaning must not change | REQ-003 |
| `scripts/rag/ingestion/chunk_splitter.py` | Reads the same `min_chunk` key with a different meaning (`min_chunk <= max_chunk` validation); out of scope, read to confirm no coupling is broken | REQ-003, Out-of-Scope |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | The Language Detection bullet states the short-text hint fallback; it names neither class, so the wording must still match after REQ-004 | REQ-004, AC-6 |
| `docs/21_rag/rag_01_system_overview.md` | The Language Detection row names `detect_lang()` as the programmatic point; confirm the wording still matches, no edit expected | REQ-004, AC-6 |
| `docs/00_index.md` | Task-scope mapping for the docs read-back (crawler pipeline doc) | AC-6 |

## Acceptance Criteria
- `AC-1` (REQ-001): `wc -c scripts/rag/ingestion/*.py` shows no file at or under 2048 bytes other than `__init__.py`; the merged module's measured size is recorded in the implementation commit, and if it lands under 2048 B the measurement is reported rather than the module split to satisfy the heuristic.
- `AC-2` (REQ-001): `rg -n "ContentExtractor|LanguageResolver" scripts/rag/ingestion` reports both class names from one module file only, and `rg -n "content_extractor|language_resolver" scripts/rag/ingestion` reports only the orchestrator carriers and the facade attributes.
- `AC-3` (REQ-004): `rg -n "MIN_TEXT_LENGTH_FOR_DETECTION" scripts/rag/ingestion` reports one use site (`crawler_utils.py`), and the `auto` fallback is written once, in `resolve_auto_lang`.
- `AC-4` (REQ-006): the six behaviors are each named by a test in `tests/rag/ingestion/test_page_content.py`, and each fails under its recorded mutation check (decompose/extract order swapped, fallback changed from the last path segment to the full URL, the short-text owner removed).
- `AC-5` (REQ-005): `tests/rag/ingestion/test_crawler_retry_boundary.py` passes unmodified; the orchestrator constructor still takes five collaborators; `tests/rag/ingestion/test_robots.py` passes unmodified.
- `AC-6` (REQ-004): the two reference docs' language wording still matches the implementation after the change, read back without editing.
- `AC-7` (REQ-007): `uv run python tools/check_docstrings.py` is green with no row for `scripts/rag/ingestion/page_content.py`, `uv run python tools/fix_docstring_paths.py --dry-run` reports nothing, and the baseline file no longer lists the deleted paths.
- `AC-8` (REQ-001, REQ-004): `uv run pytest tests/rag/ingestion -q` is green (530 existing plus the tests this Plan adds); `uv run pytest tests/rag -q` passes the 1112 existing tests unmodified; `uv run mypy scripts` is green with no new files; `PYTHONPATH=scripts uv run lint-imports` reports the same 10 kept contracts (verified at the evidence revision: the contracts are package-level and name no file inside `rag.ingestion`); `uv run python tools/check_module_size.py` reports no baseline change; the `diff-cover` gate is measured on the test and `crawl_persister.py` rows, since `crawler_utils.py` is coverage-omitted.

## Tests
- `REQ-006` (characterization first, run against the current two files before anything moves, in `tests/rag/ingestion/test_page_content.py`):
  - HTML without `<title>` yields the last path segment as the title.
  - A `<pre>` block shorter than `min_chunk` is not returned; a block at or above `min_chunk` is returned. Construct the extractor with an explicit value (the configured 40), not the default.
  - Body text excludes the extracted code blocks — the assertion that fails when `extract_code_blocks` and `extract_text` are swapped.
  - `resolve_lang("", "auto")` is `en`.
  - A 100-character Japanese text resolves to `ja`.
  - `resolve_lang(short_text, "ja")` is `ja` (non-`auto` fallthrough).
  - One test that `resolve_auto_lang` answers identically for the resolver's `auto` branch and `crawl_persister.py`'s `auto` branch on short and long input.
- `REQ-005`: `tests/rag/ingestion/test_crawler_retry_boundary.py` and `tests/rag/ingestion/test_robots.py` pass unmodified; the retry-boundary test is the guard that the facade attribute names survive the move.
- Mutation checks (recorded as validation evidence, not left in the suite): swap `extract_text(soup)` and `extract_code_blocks(soup)` — a test must fail; change the title fallback from `url.split("/")[-1]` to `url` — a test must fail; remove the length guard from `detect_lang` while keeping the resolver's own guard removed by REQ-004 — a test must fail (this is the check that proves the single owner is the only remaining expression).
- Coverage: the new test file is the only coverage for the moved lines; `diff-cover --fail-under=90` must be met on the changed lines, which is currently 79% and 69% for the two source files, so the new tests must cover the detection branch, the code-block filter, and the title fallback.

## Documentation Impact
- No edit required: no file under `docs/` names `ContentExtractor` or `LanguageResolver` today (verified by `grep -rn` across `docs/`), so the move changes no prose path. The two reference rows (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` Language Detection bullet, `docs/21_rag/rag_01_system_overview.md` Language Detection row) are read-back only; confirm they still match after REQ-004.
- The Issue's request to record the 2 KB sweep result in the crawler document is not taken: `skills/DESIGN.md` Docs content policy puts file-size measurements and implementation-location mapping in the remove category. The sweep result and the near-miss measurement (`link_discovery.py` at 2598 B) stay in this plan as evidence.

## Assumptions
- Landing order assumption: crawlrev005 lands first, so at the landing baseline the merged module has no `# noqa: E402` suppression and the import blocks are top-block runtime imports; crawlrev002 lands first, so the merged module inherits a constant that already has consumers rather than a docstring-only name. If either lands after, the acceptance criteria that read the import block or the constant's use sites are re-checked against the landing baseline.
- Behavior-preserving merge: the returned triple, the title fallback rule, the `<pre>` filter, the `<pre>` decompose side effect (the DOM mutation must stay before `extract_text`), and `resolve_lang`'s four return shapes do not change. REQ-004 is behavior-preserving by the verified equivalence table, not by assertion.
- The module name follows the Issue (`page_content.py`); it holds two concerns, which is acceptable here because no rule states one concern per file (see UNK-01).
- The 2 KB threshold is a review heuristic, not an enforced gate; the enforced gate is `tools/check_module_size.py`'s 32768 B baseline gate.
- Testmon state is present (3.3 days old); the impact set is the consumer-scan candidate list plus the recorded testmon counts.
- Step 8b overlap judgments (`tools/finalize_plan.py --stage post-freeze`, 6 findings, judged here): `content_extractor.py` and `language_resolver.py` with crawlrev005 — **compatible only under the recorded order** (005 first): 005 moves these import blocks to the top and deletes the pragmas, and this Plan deletes the files, so if 011 lands first 005's two rows shrink to nothing. `crawl_persister.py` with crawlrev002, crawlrev003, crawlrev005, crawlrev007 — **compatible**: those plans change the language guard, the constructor shape, the import block, and the payload builder; this Plan redirects only the `auto` branch. `crawler.py` with crawlrev002, crawlrev003, crawlrev004, crawlrev006, crawlrev008 — **compatible**: this Plan changes two import lines only. `crawler_utils.py` with crawlrev002 and crawlrev010 — **compatible**: the language-set definitions, the hop vocabulary, and this Plan's `resolve_auto_lang` are three separate symbols in the same module. `orchestrator.py` with nine plans — **compatible**: this Plan repoints two import blocks and two annotations; the language guard, constructor values, session fields, and origin derivation belong to the other plans. Compatibility does not remove the ordering recorded in the `Depends on` bullets. `tests/rag/ingestion/test_robots.py` is shared with crawlrev002 and crawlrev010 only through read-back rows; this Plan does not edit it. Later judgment (2026-12-17, after `mcpsrvrev005` froze): `plans/20261217-074829_mcpsrvrev005_delete-dead-github-common.md` also targets `tools/check_docstrings_baseline.txt` — it removes the `mcp_servers/github/github_server_common.py` row while this Plan removes the two `rag/ingestion/` rows; distinct rows of one file, compatible, no ordering added; each implementer locates rows by module-path token. Also (2026-12-17, `mcpsrvrev006`): `plans/20261217-075234_mcpsrvrev006_delete-dead-github-formatter.md` removes the `mcp_servers/github/formatter.py` row (`:147` at that Plan's evidence revision) of the same file — same rule, distinct rows, compatible. Also (2026-12-17, `mcpsrvrev007`): `plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md` removes the four `mcp_servers/github/github_server_{file,issues,pull_requests,repository}.py` rows (HEAD `:157-160`) of the same file — same rule, distinct rows, compatible. Also (2026-12-17, `mcpsrvrev008`): `plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md` removes the `shared/action_result.py` row (HEAD `:232`) of the same file — distant, distinct rows, compatible.
- `check_evidence_freshness.py` recorded `No findings`; `pyan3` and `universal-ctags` are not installed, so grimp is the graph authority in this cycle.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the module-per-concern rule in this package a written convention or an observed habit? | `grep -rn -i "one concern per\|concern per module" rules/ skills/ docs/` returns nothing; the package already holds a 12378 B `crawler_utils.py` with many concerns, and 14 of its modules are in the docstring baseline | Recommendation recorded and taken: it is an observed habit, not a rule, so a module holding two concerns is permitted and the merge does not violate any documented convention; the docstring rule that is enforced is the separator rule, which REQ-007 satisfies on the new path | False |
| UNK-02 | Does `LanguageResolver` need to be a class at all? | No config key suggests a planned language behavior (`config/crawler.toml` has no language default key); the class has no state, no cache, no lifecycle, and one call site | Recommendation recorded and taken: keep the class (Option A). Dissolving it breaks the Issue's own constraint, because `tests/rag/ingestion/test_crawler_retry_boundary.py` patches `resolve_lang` on the facade object and cannot patch a module-level function through that seam; the class is the test seam, not a data owner. Revisit only if a second language behavior is planned | False |
| UNK-03 | Should the crawler's `min_chunk` and the chunk stage's `min_chunk` validation be one policy with one owner? | They read the same config key with different meanings; no document states an intended single policy; the chunk allocation owns `chunk_splitter.py` | Recommendation recorded and taken: not decided here — this Plan only removes the unreachable default, and the policy question stays with the chunk allocation as the Issue's Out-of-Scope states | False |
| UNK-04 | Which order does the repository want for import-placement changes, 005 then 011 or 011 then 005? | Neither document declares precedence | Recommendation recorded and taken: 005 then 011, matching the order already recorded in crawlrev005's plan ("must land before or with 221011"), so the merged module does not inherit the false circular-import rationale | False |
| UNK-05 | Does the merged module satisfy the Issue's size criterion after the move? | The merged size cannot be measured before the file exists; estimated about 2.3 KB from the two bodies plus one header, close to the 2048 B threshold | Recommendation recorded and taken: measure at implementation and report the number; if it lands under 2048 B, record the measurement instead of splitting the module to satisfy a heuristic that no tool enforces | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/page_content.py` | Create | Medium: the only home of both behaviors after the move and the test seam for both | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/rag/ingestion/content_extractor.py` | Delete | Low: deleted; two import consumers only | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/language_resolver.py` | Delete | Low: deleted; two import consumers only | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler.py` | Modify | Low: import lines repointed, no contract change | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Low: import blocks and annotations repointed, no contract change | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Medium: new shared function read by two modules, same file as crawlrev002 and crawlrev010 targets | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Medium: one redirected branch changes the single-owner point, its language guard stays | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_page_content.py` | Create | Low: new test file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: two baseline rows removed | 9 | High (100% single author) | not applicable (not rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): the new module is Medium because it is the only place the two behaviors live after the move and the test seam for both is now its public classes; `crawler.py` and `orchestrator.py` are Low (import lines and annotations only, no contract change); `crawler_utils.py` and `crawl_persister.py` are Medium because a new function and one redirected branch change the single-owner point that crawlrev002 and crawlrev010 also read; the new test row is Low, and the baseline row is Low (two rows removed, no behavior). `scripts/`, `tests/`, and `docs/` are rsynced whole by `deploy/deploy.sh`; `tools/` is not rsynced, so the baseline row's `deploy.sh Impact` reads `not applicable (not rsynced)`. Churn, Bus Factor, and `deploy.sh Impact` are the tool's mechanical columns, measured at the evidence revision.

## Design
- Path B: nine targets, a file move plus one new shared function and one cross-plan handoff decision; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed): no cycle touches these modules. `rag.ingestion.content_extractor` fan-in 2 fan-out 1; `rag.ingestion.language_resolver` fan-in 2 fan-out 2. The "avoid circular imports" comment above both import blocks is false: `crawler_utils` imports neither module, so the merge adds no edge. After the move the single module has fan-in 2 and fan-out 1, and the `rag.utils` edge disappears with REQ-004. Alternatives rejected: folding `ContentExtractor` into `crawler_utils.py` (the largest module in the package, 12378 B, and the Issue's own constraint), and merging `link_discovery.py` (above the threshold, and shared with crawlrev008 and crawlrev010). `lint-imports` contracts stay green because they are package-level and name no file inside `rag.ingestion` (10 contracts, verified).
- Consumer scan (`tools/scan_change_consumers.py`): `ContentExtractor` and `LanguageResolver` each have seven candidates — definition, docstring line, `crawler.py` import and construction, orchestrator import and annotation. No test constructs either class; the test candidates are `MagicMock` doubles and two `MagicMock` attribute reads, recorded as reference rows. `MIN_TEXT_LENGTH_FOR_DETECTION` has three consumers (definition, `crawler_utils.detect_lang`, the resolver's guard); REQ-004 leaves one. `resolve_auto_lang` has no candidates (new symbol). `extract_code_blocks` has no consumer outside its own module, so its public status is an internal helper today.
- Data ownership: the merged module owns page-content state (`min_chunk`); the `auto` fallback rule moves to `crawler_utils.py`, the module that already owns `detect_lang` and the length constant; `crawl_persister.py` keeps its language guard (`resolved_lang not in _SUPPORTED_LANGS`) and the WARNING, since that guard is crawlrev002's ownership decision and the merged module does not own language acceptance.
- Public contracts: `extract_content`, `extract_code_blocks`, `resolve_lang`, and the orchestrator constructor shape are unchanged; `ContentExtractor.__init__` loses its default (REQ-003), and `resolve_auto_lang` is a new public name in `crawler_utils.py`.
- Error handling and lifecycle: none change. Neither module raises, logs, or owns a resource; `ContentExtractor` has a `logger` and a `logging` import it never uses — recorded as an observation, not removed here (out of the merge's behavior-preserving scope).
- Predictable fallout checks: module size — the two deleted paths leave no baseline row, the new module is far below the 32768 B gate; docstring baseline — two rows removed, none added; `fix_docstring_paths.py --dry-run` reports nothing because the new path is written correctly rather than renamed. `radon cc -s -n C` shows no C or worse block in these two modules (highest is A, the class block); `vulture --min-confidence 80` reports nothing for them, which is why the unreachable default is invisible to the dead-code gate; `bandit -c pyproject.toml` reports 0 findings. Coverage at the evidence revision (`tests/rag/ingestion`): content_extractor 79% (43-47), language_resolver 69% (29-32), package 96%; `crawler_utils.py` is coverage-omitted by `pyproject.toml`, so changed lines there are not measured by `diff-cover`. Test baseline: `tests/rag/ingestion` 530 collected, `tests/rag` 1112 collected at `5e8a0d425` (re-measured in Step 3a).

## Implementation steps
1. **Phase 1: Characterization tests against the current files**
   - [ ] Write `tests/rag/ingestion/test_page_content.py` covering the six behaviors listed in Tests and run `uv run pytest tests/rag/ingestion -q`; they must pass against `content_extractor.py` and `language_resolver.py` before anything moves (REQ-006, AC-4). Run the three mutation checks and record which test fails for each.
2. **Phase 2: Move the two class bodies**
   - [ ] Create `scripts/rag/ingestion/page_content.py` with the separator-form docstring, move both class bodies verbatim, keep the `<pre>` decompose order, repoint the import sites in `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/orchestrator.py`, delete `scripts/rag/ingestion/content_extractor.py` and `scripts/rag/ingestion/language_resolver.py`, and run the targeted suite (REQ-001, REQ-005; AC-1, AC-2, AC-5).
3. **Phase 3: Housekeeping in the merged module**
   - [ ] Delete the empty `if TYPE_CHECKING:` block and the `TYPE_CHECKING` import (REQ-002), make `min_chunk` a required parameter (REQ-003), and run the targeted suite. Each is its own commit, separate from the move.
4. **Phase 4: Single owner for the `auto` rule**
   - [ ] Add `resolve_auto_lang` next to `detect_lang` in `scripts/rag/ingestion/crawler_utils.py`, redirect `resolve_lang`'s `auto` branch and `scripts/rag/ingestion/crawl_persister.py`'s `auto` branch to it, drop the merged module's `MIN_TEXT_LENGTH_FOR_DETECTION` import, and run `tests/rag/ingestion/test_page_content.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, and `tests/rag/ingestion/test_crawler_retry_boundary.py` (REQ-004; AC-3).
5. **Phase 5: Baseline housekeeping**
   - [ ] Remove the two `tools/check_docstrings_baseline.txt` rows in the same commit as the new file, then run `uv run python tools/check_docstrings.py` and `uv run python tools/fix_docstring_paths.py --dry-run` (REQ-007; AC-7).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q` (1112 existing unmodified plus the added tests), `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, and the full coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7); read back the two reference docs and record the merged module's measured size (REQ-001, REQ-004, REQ-006; AC-1, AC-6, AC-8).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` whole and the two deleted files must be removed on the deployed side (REQ-001).

### Release units
N/A: no release unit — every phase leaves the targeted suite green on its own, and the Issue's step discipline requires the tests to pass before the move.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_page_content.py` | New characterization tests, run before the move | `uv run pytest tests/rag/ingestion/test_page_content.py -q` | Green against the current two files; each mutation check fails one test |
| `scripts/rag/ingestion/page_content.py` | Targeted suite after each phase | `uv run pytest tests/rag/ingestion -q` | 530 existing plus the added tests, green at every phase |
| `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py` | Import repoint read-back | `rg -n "content_extractor import\|language_resolver import" scripts/rag/ingestion` | No hit; both names come from the merged module |
| `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/crawl_persister.py` | Single-owner read-back plus existing guard tests | `rg -n "MIN_TEXT_LENGTH_FOR_DETECTION" scripts/rag/ingestion`; `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` | One use site; the short-text `auto` test stays green |
| `tools/check_docstrings_baseline.txt` | Baseline consistency | `uv run python tools/check_docstrings.py`, `uv run python tools/fix_docstring_paths.py --dry-run` | Green, no row for the new path, no stale path |
| Module size gate | Gate read-back | `uv run python tools/check_module_size.py` | No baseline change; `wc -c` shows only `__init__.py` at or under 2048 B |
| Whole change | Import contract | `PYTHONPATH=scripts uv run lint-imports` | 10 kept contracts, unchanged |
| Whole change | Diff-scoped coverage | `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Meets the threshold on the measured rows; `crawler_utils.py` is coverage-omitted, so its changed lines are not measured |

## Risks
- **Risk**: the move is the first change to these files that can be verified, so a mis-ordered DOM mutation or a changed fallback would pass today's suite → **Mitigation**: Phase 1 writes the tests first and runs the three mutation checks; Phase 6 re-runs coverage with `diff-cover --fail-under=90`.
- **Risk**: the Issue's Option B cannot satisfy its own size criterion (`page_content.py` alone would be about 1.5 KB) and breaks the retry-boundary patch seam → **Mitigation**: Option B is rejected in Assumptions and UNK-02; the class stays, and the rule ownership is resolved through `resolve_auto_lang` instead of through dissolving the class.
- **Risk**: landing before crawlrev005 or crawlrev002 would carry a suppression block that another plan already deletes, or inherit a docstring-only constant → **Mitigation**: recorded `Depends on` bullets; `tools/compute_plan_dependency_order.py` gates this plan until they land.
- **Risk**: `resolve_auto_lang`'s equivalence depends on `detect_lang` keeping its length guard, so a later change to `detect_lang` moves the resolver's short-text answer → **Mitigation**: REQ-004 states the dependency in `resolve_auto_lang`'s docstring, and the mutation check that removes `detect_lang`'s guard must fail a test.
- **Risk**: `ContentExtractor`'s `logger` and `logging` import become dead code in the merged module (they are dead today too) → **Mitigation**: recorded as an observation in Design; removal is out of this plan's behavior-preserving scope and `vulture` reports nothing, so no gate catches it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterization tests against the current files | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |
| 2 | Move the two class bodies | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |
| 3 | Housekeeping in the merged module | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |
| 4 | Single owner for the `auto` rule | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |
| 5 | Baseline housekeeping | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |
| 6 | Verification and deployment hand-off | In Progress | — | — | Procedures generated 20261217-154908_01..09; implementation pending; execute after crawlrev005 procedures |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-154908_01_scripts_rag_ingestion_page_content.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261217-154908_02_scripts_rag_ingestion_content_extractor.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261217-154908_03_scripts_rag_ingestion_language_resolver.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261217-154908_04_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261217-154908_05_scripts_rag_ingestion_orchestrator.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261217-154908_06_scripts_rag_ingestion_crawler_utils.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261217-154908_07_scripts_rag_ingestion_crawl_persister.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261217-154908_08_tests_rag_ingestion_test_page_content.py.md | 1,4 | Procedure | Pending | — | — |
| implementations/20261217-154908_09_tools_check_docstrings_baseline.txt.md | 5 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-161542
- **Evidence revision**: 5e8a0d425cb2961c6f591ca5d2d01fb474251f63
- **Related target files**: `scripts/rag/ingestion/page_content.py`, `scripts/rag/ingestion/content_extractor.py`, `scripts/rag/ingestion/language_resolver.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/crawl_persister.py`, `tests/rag/ingestion/test_page_content.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent Option A; confirmed at Step 2: sizes 1515 B and 1102 B, consumer scan shows no test constructs either class, `check_module_size_baseline.txt` has no `rag/ingestion` rows, `lint-imports` is package-level | `scripts/rag/ingestion/page_content.py`, `scripts/rag/ingestion/content_extractor.py`, `scripts/rag/ingestion/language_resolver.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py` | 2 | AC-1, AC-2, AC-8 | targeted suite, import grep read-back, `PYTHONPATH=scripts uv run lint-imports` | Confirmed by repository evidence |
| REQ-002 | Problem, empty `if TYPE_CHECKING: pass` block, verified as the only such block in the package; `BeautifulSoup` is imported at runtime | `scripts/rag/ingestion/page_content.py` | 3 | AC-2 | targeted suite green after the deletion | Confirmed by repository evidence |
| REQ-003 | Problem, dead `min_chunk = 0` default; confirmed: `crawler.py` reads the key from the required-keys set, `config/crawler.toml` sets 40, `vulture --min-confidence 80` reports nothing for the file | `scripts/rag/ingestion/page_content.py`, `scripts/rag/ingestion/crawler.py` | 3 | AC-4 | new `<pre>` filter test constructs the extractor with an explicit value | Confirmed by repository evidence |
| REQ-004 | Handoff from crawlrev002's Out-of-Scope; confirmed at Step 2: `detect_lang` returns `None` for short text, `crawl_persister.py`'s `auto` branch is `detect_lang(content) or "en"`, and the resolver's guard is redundant (equivalence verified); `chunk_preparation.py` contains no language code | `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/page_content.py`, `scripts/rag/ingestion/crawl_persister.py` | 4 | AC-3, AC-6 | new single-owner test, `test_crawl_persister_lang.py`, mutation check on `detect_lang`'s guard | Confirmed by repository evidence |
| REQ-005 | Constraints; confirmed at Step 2: the facade attribute patch seam in `test_crawler_retry_boundary.py`, the `MagicMock` constructor doubles in `test_robots.py`, the orchestrator constructor annotations | `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py` | 2 | AC-5 | `test_crawler_retry_boundary.py` and `test_robots.py` pass unmodified | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; confirmed at Step 2: no test constructs either class, coverage 79% and 69% for the two files, `diff-cover --fail-under=90` applies to the measured rows | `tests/rag/ingestion/test_page_content.py` | 1, 6 | AC-4, AC-8 | the six new tests, three mutation checks, coverage run | Confirmed by repository evidence |
| REQ-007 | Testing Expectations, docstring baseline; confirmed at Step 2: two baseline rows read `missing separator`, the checker requires the em-dash separator plus path prefix and a non-empty description | `tools/check_docstrings_baseline.txt` | 5 | AC-7 | `uv run python tools/check_docstrings.py`, `uv run python tools/fix_docstring_paths.py --dry-run` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-154908 -->

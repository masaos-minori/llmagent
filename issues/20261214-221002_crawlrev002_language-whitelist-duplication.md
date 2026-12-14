# The supported-language set is spelled inline four times while its one defined constant is never used

## Priority
Medium

## Summary
`crawler_utils.py:29` defines `_SUPPORTED_LANGS = frozenset({"en", "ja"})` and no code reads it;
the same set is re-typed inline at `orchestrator.py:309`, `crawl_persister.py:77`, and
`crawl_persister.py:145`, and the hint domain `{"en", "ja", "auto"}` exists both as
`_VALID_HINT_LANGS` (`crawler_utils.py:31`) and as a second literal list in argparse's
`choices` (`crawler.py:184`). One accepted value set therefore has five spellings across four
modules, and the one name that could hold it is dead. Make the set a single imported constant
and delete the inline copies.

## Background
Verified 2026-12-14, every place the crawler package decides whether a language is acceptable:

| Site | Form | Role |
|---|---|---|
| `crawler_utils.py:29` | `_SUPPORTED_LANGS: frozenset[str] = frozenset({"en", "ja"})` | defined, never read |
| `orchestrator.py:309` | `if resolved_lang not in frozenset({"en", "ja"})` | rejects a page before persisting |
| `crawl_persister.py:77` | `if resolved_lang not in frozenset({"en", "ja"})` | rejects a local file in `save()` |
| `crawl_persister.py:145` | `if lang not in frozenset({"en", "ja"})` | rejects an HTTP page in `save_http()` |
| `crawler_utils.py:31` | `_VALID_HINT_LANGS = frozenset({"en", "ja", "auto"})` | validates config and targets-file hints (`:80`, `:318`) |
| `crawler.py:184` | `choices=["en", "ja", "auto"]` | validates `--lang` |

`_SUPPORTED_LANGS` appears in exactly one non-definition place: the docstring of
`LanguageResolver.resolve_lang` (`language_resolver.py:26`), which promises "returns a
`_SUPPORTED_LANGS` value" - a promise no code enforces through that constant. The only other
repository copy of the same set is `document_persistence.py:17`
(`_VALID_LANGS: frozenset[str] = frozenset({"en", "ja"})`), which belongs to the ingestion
allocation reviewed in
`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`; that issue already notes
(this file's) duplication at its `:112-113`.

Import wiring makes the fix cheap rather than architectural: `orchestrator.py:30-32` already
imports from `rag.ingestion.crawler_utils`, and `crawl_persister.py:23-26` already imports
`detect_lang` and `url_to_slug` from the same module. Cross-module import of a leading-underscore
constant is existing practice in this repository (`chunk_japanese.py:20` imports `_split_overlong`
from `chunk_utils`; `rag/llm_client.py:40-42` imports `_MQE_MAX_TOKENS`, `_MQE_TEMPERATURE`,
`_REFINER_PROMPT_TEMPLATE`).

The three inline guards are not all reachable from the same input. `parse_target_urls`
(`crawler_utils.py:294-322`) and `parse_targets_file` (`:51-85`) already reject a hint outside
`_VALID_HINT_LANGS`, and `LanguageResolver.resolve_lang` (`language_resolver.py:25-32`) returns a
hint value unchanged when the text is short, so the guard at `orchestrator.py:309` can only fire
for a caller that bypasses config validation - which tests do: `crawl_site` is called directly at
`tests/rag/ingestion/test_crawler_redirects.py:236` and
`tests/rag/ingestion/test_robots.py:462-464`, while production reaches it only through
`WebCrawler.crawl` (`crawler.py:132-144`) after `_ensure_rag_db_for_http` and `parse_target_urls`.

## Problem
- Adding a language (the obvious next step is `zh`, or a `detect_lang` value other than `ja`)
  means editing five sites in four modules, and there is no gate that notices a missed one: the
  inline copies are structurally identical to each other and invisible to a search for
  `_SUPPORTED_LANGS`.
- The unused constant is worse than no constant: a reader who finds `_SUPPORTED_LANGS` believes
  it is the authority, and the docstring at `language_resolver.py:26` reinforces that belief.
- Three copies of one decision produce three different log messages for one rejection
  (`orchestrator.py:310` logs at DEBUG "lang=%r not supported", `crawl_persister.py:78-80` at
  WARNING "skipping local file", `:146` at WARNING "skipping save"), so the same policy outcome
  is observable in three shapes with different levels - `docs/21_rag/rag_05_04-error-handling-reference.md`
  documents distinct log classes per rejection, and this divergence is what makes that mapping hard
  to verify.
- `crawler.py:184`'s list is the only place the *hint* domain is written for the CLI, so a hint
  value added to `_VALID_HINT_LANGS` would still be rejected by `--lang`.

## Reason for Change
- `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md:112-113` deferred this
  duplication to the crawler batch explicitly: "its language whitelist duplication is also listed
  there (`crawler_utils.py:29,31`)". This issue is that deferred item.
- `issues/20261214-204014_piprev014_stale-docstring-claims.md` filed the same class of problem on
  the query side (a claim the code does not enforce); here the claim is carried by a constant
  nothing imports.
- `011` (`issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`) may delete
  `language_resolver.py`, the module whose docstring is the only consumer of `_SUPPORTED_LANGS`;
  deciding the constant's owner first keeps that merge from carrying the duplication forward.

## Implementation Intent
- Import `_SUPPORTED_LANGS` in `orchestrator.py` and `crawl_persister.py` and replace the three
  inline `frozenset({"en", "ja"})` literals with it.
- Keep `_VALID_HINT_LANGS` as the hint domain, and derive the argparse list from it rather than
  restating it: `choices=sorted(_VALID_HINT_LANGS)` at `crawler.py:184`, which keeps the CLI
  domain equal to the config domain by construction.
- Decide, and state in one comment, whether the three guards are the enforcement point or a
  defensive backstop for unvalidated `crawl_site` callers. If they are a backstop, say so at each
  site; if they are enforcement, the hint validation in `parse_target_urls`/`parse_targets_file`
  is the redundancy to document, not the guards.
- Do not merge the crawler set with `document_persistence.py:17`'s `_VALID_LANGS` in this change:
  that file is the ingestion batch's allocation, and the shared owner is an open question there
  (`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`).

## Target Files or Areas
- `scripts/rag/ingestion/crawler_utils.py` (`:29-31`, the constant's definition and comment)
- `scripts/rag/ingestion/orchestrator.py` (`:309-311`)
- `scripts/rag/ingestion/crawl_persister.py` (`:77-81`, `:145-147`)
- `scripts/rag/ingestion/crawler.py` (`:182-189`)
- `scripts/rag/ingestion/language_resolver.py` (docstring wording only)
- `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_targets_file.py`

## Required Changes
- No `frozenset({"en", "ja"})` literal remains in `scripts/rag/ingestion/` outside the single
  constant definition.
- `_SUPPORTED_LANGS` has at least one import and one use.
- The `--lang` choices and the config hint validation accept the same set.
- The three rejection logs keep their current messages and levels unless the owner decides to
  unify them; a log-text change is a separate decision, not a side effect of this one.

## Constraints
- Behavior must not change: every accepted and rejected `(lang, text)` pair must produce the same
  outcome and the same log level as today. The characterization is already in tests -
  `test_crawl_persister_lang.py:181` (`test_unsupported_lang_returns_zero_and_writes_nothing`)
  and `:246-265` (`test_skip_branches_return_none_and_write_nothing`, parametrized on
  `lang="de"`) - and those tests must pass unmodified.
- Do not add a new language value in this change; adding `zh` or any other value requires
  `detect_lang` (`crawler_utils.py:271-282`), `chunk_splitter.py`'s language branch, and the
  ingestion-side `_VALID_LANGS` decision, none of which are in scope.
- Do not rename `_SUPPORTED_LANGS` unless the ingestion side is renamed in the same change, so the
  two names do not drift further apart.
- `LanguageResolver.resolve_lang`'s `en`-fallback semantics (`language_resolver.py:27-32`) are the
  landed behavior recorded at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:87`; this issue
  does not re-open them.

## Acceptance Criteria
- `rg -n 'frozenset\(\{"en", "ja"\}\)' scripts/rag/ingestion` returns exactly one hit
  (`crawler_utils.py:29`), and `rg -n "_SUPPORTED_LANGS" scripts/rag/ingestion` shows at least two
  importing modules.
- `rg -n '"en", "ja", "auto"' scripts/rag/ingestion` returns only the `_VALID_HINT_LANGS`
  definition line.
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_config_validation.py -q` is green with those
  test files unmodified.

## Testing Expectations
- Run `uv run pytest tests/rag/ingestion -q` before and after; the change is behavior-preserving,
  so any test delta means the refactor was not mechanical.
- Add one test that names the shared owner: a case that asserts
  `crawl_persister.save_http(..., lang="de")` and `orchestrator`'s rejection both consult
  `_SUPPORTED_LANGS` - for example a monkeypatch-free assertion that
  `frozenset` identity is the same object imported in both modules
  (`from rag.ingestion import crawl_persister, orchestrator; assert crawl_persister._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS`).
  This is the assertion that keeps the copies from coming back.
- Mutation check: temporarily add `"de"` to `_SUPPORTED_LANGS` and confirm
  `test_unsupported_lang_returns_zero_and_writes_nothing` fails; if it passes, the guard is still
  not consulting the constant.

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:82` states the accepted `crawl_file`
  values; confirm it still matches `_VALID_HINT_LANGS` and `_SUPPORTED_LANGS` after the change.
- `docs/21_rag/rag_05_01-configuration-reference.md`: if the `target_urls`/`--lang` rows name the
  accepted values, confirm they match the single owner.
- No new document is needed.

## Out of Scope
- Merging `document_persistence.py`'s `_VALID_LANGS` with the crawler constant - the ingestion
  batch owns that file
  (`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`).
- The duplicated `auto` resolution: `crawl_persister.save()` resolves `auto` with
  `detect_lang(content) or "en"` (`crawl_persister.py:73-76`) while the HTTP path resolves it in
  `LanguageResolver.resolve_lang` (`language_resolver.py:25-32`). Owning that rule once belongs to
  `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`.
- Unifying the three rejection log messages and levels.
- `detect_lang`'s threshold (`_CJK_RATIO_THRESHOLD`, `crawler_utils.py:33`) and
  `MIN_TEXT_LENGTH_FOR_DETECTION` (`rag/utils.py:19`), both settled values.

## Dependencies
- Should land before `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`, so the
  merged module imports a constant that already exists instead of inheriting literals.
- Pairs with `issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md`, which fixes the
  `crawler.py:5` docstring that names only `{en,ja}` for a CLI that accepts `auto` too.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: is a supported-language constant meant to be shared with the ingestion side
  (`document_persistence.py:17`), or does each stage own its own accepted set? The crawler decides
  what to save; the ingester decides what to insert, and today they are independent copies.
- 不明: are the three guards enforcement or backstop? The hint validators already reject unknown
  hints, so the guards only fire for callers that bypass config - and only tests are known to do
  that today.
- 不明: should the `_SUPPORTED_LANGS` and `_VALID_HINT_LANGS` relationship be expressed as one
  definition (`_VALID_HINT_LANGS = _SUPPORTED_LANGS | {"auto"}`), which removes the possibility of
  the two lists disagreeing but also makes `auto` visibly derived? No document states a preference.

## AI Implementation Instruction
Import the constant first in `crawl_persister.py` (one literal at a time, `:145` then `:77`), run
`uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after each, then do
`orchestrator.py:309`, then `crawler.py:184`. Add the identity assertion test last. Run
`uv run ruff check scripts/rag/ingestion` - an unused import or an unsorted import will show up
here, not in a later gate.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221002
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/language_resolver.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

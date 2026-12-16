# `content_extractor.py` and `language_resolver.py` are the two sub-2 KB modules left, and neither has a test of its own

## Priority
Medium

## Summary
The ingestion batch measured every module in the package and handed the only substantive sub-2 KB pair
to this batch: `content_extractor.py` (1515 B) and `language_resolver.py` (1102 B)
(`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md:32-33`, `:110-112`). Each file is
one class that wraps one or two functions that already live in `crawler_utils.py` (`extract_text`,
`detect_lang`), and neither class has a test that calls it directly - the only test contact is through
`MagicMock` attributes on the orchestrator and crawler. Merge them into one module and decide whether
`LanguageResolver` needs to be a class at all.

## Background
The two files in full (verified 2026-12-14). `content_extractor.py` is 48 lines:

```
25  class ContentExtractor:
26      """Owns HTML content extraction: title, body text, code blocks."""
28      def __init__(self, min_chunk: int = 0) -> None:
31      def extract_content(self, html: str, url: str) -> tuple[str, str, list[str]]:
33          soup = BeautifulSoup(html, "lxml")
34          title = soup.title.get_text(strip=True) if soup.title else url.split("/")[-1]
35          code_blocks = self.extract_code_blocks(soup)
36          text = extract_text(soup)          # crawler_utils.extract_text
41      def extract_code_blocks(self, soup: BeautifulSoup) -> list[str]:
```

`language_resolver.py` is 32 lines and holds no state:

```
22  class LanguageResolver:
23      """Owns CJK-ratio-based language detection."""
25      def resolve_lang(self, text: str, hint_lang: str) -> str:
27          if len(text) < MIN_TEXT_LENGTH_FOR_DETECTION:
28              return "en" if hint_lang == "auto" else hint_lang
29          detected = detect_lang(text)        # crawler_utils.detect_lang
30          if hint_lang == "auto":
31              return detected or "en"
32          return detected if detected is not None else hint_lang
```

There is no `__init__`: `crawler.py:111` constructs `LanguageResolver()` with no arguments and passes it
to the orchestrator (`crawler.py:117`, `orchestrator.py:80`, `:87`), where exactly one line uses it
(`orchestrator.py:308`). The class carries no configuration, no cache, and no lifecycle.

Both files import their wrapped function through the "avoid circular imports" shape this batch already
filed (`issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`): `content_extractor.py:19-22`
(one name, one `# noqa: E402`), `language_resolver.py:13-19` (two names, two `# noqa: E402`).
`content_extractor.py:14-15` also contains an empty `if TYPE_CHECKING:` block containing only `pass` -
the only such block in the package, and 005 already lists it as dead.

The length precondition is expressed twice. `language_resolver.py:27` tests
`len(text) < MIN_TEXT_LENGTH_FOR_DETECTION` and returns `en`/`hint_lang` without calling `detect_lang`;
`crawler_utils.detect_lang` (`:271-281`) tests the same constant (`:278`) and returns `None`. The same
constant is therefore consulted by two modules with two different answers for the same input
(`"en"` vs `None`), and the resolver's branch is what makes the difference invisible in production.

`ContentExtractor`'s default is unreachable: `crawler.py:83` reads `int(cfg["min_chunk"])` for a key in
`_REQUIRED_KEYS` (`crawler.py:39-48`), so the constructor always receives a value; `config/crawler.toml:52`
sets `min_chunk = 40`. The `min_chunk: int = 0` default at `content_extractor.py:28` is dead by the same
argument `003` makes about the facade's dead attributes
(`issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md`), and the
value 0 would mean "keep every `<pre>` block regardless of length".

No test constructs either class. `rg -rn "ContentExtractor|LanguageResolver" tests` finds only:

- `tests/rag/ingestion/test_robots.py:373,375` (`MagicMock()` passed as the two constructor arguments),
  `:438,441,443` (a `MagicMock` resolver whose `resolve_lang` return value is stubbed to `"en"`);
- `tests/rag/ingestion/test_crawler_retry_boundary.py:241,248` (patches `crawler.language_resolver.resolve_lang`
  to a stub, keeping the real one for the fallthrough case).

So the title fallback (`content_extractor.py:34`), the code-block length filter (`:45`), the
short-text language rule (`language_resolver.py:27-28`), and the `hint_lang != "auto"` fallthrough
(`:32`) have no direct test at all: they are exercised only end-to-end through `WebCrawler.crawl_file` /
`orchestrator` paths, which do not name those behaviors in an assertion.

The sizes, re-measured 2026-12-14 with `wc -c scripts/rag/ingestion/*.py`:

| File | Bytes |
|---|---|
| `__init__.py` | 90 |
| `language_resolver.py` | 1102 |
| `content_extractor.py` | 1515 |
| `link_discovery.py` | 2598 |
| `document_persistence.py` | 3347 |

`__init__.py` is the package marker (must stay, per
`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md:95`), and the next smallest file
(`link_discovery.py`) is above 2 KB, so this pair is the whole 2 KB sweep for this batch.

## Problem
- Two files, two classes, four public names, and one line of production use each
  (`orchestrator.py:301` and `:308`). The module-per-concern split has reached a size where the wrapper
  is thinner than what it wraps: `LanguageResolver` adds a 4-line hint rule on top of `crawler_utils.detect_lang`,
  and `ContentExtractor` adds BeautifulSoup selection on top of `crawler_utils.extract_text`.
- Because neither class is tested directly, the merge is currently unsafe in the ordinary sense: a
  change to either file cannot be verified by running a test that names the changed behavior. The same
  absence is why the duplicated length rule (`language_resolver.py:27` vs `crawler_utils.py:278`) has
  survived - no test would notice if one side changed.
- `LanguageResolver` being a class with no state makes the orchestrator's dependency graph look like it
  has five collaborators when two of them are stateless adapters
  (`orchestrator.py:75-88`, `crawler.py:101-121`), which is the framing problem `003` and `009` also run
  into when they reason about constructor shapes.
- The empty `if TYPE_CHECKING: pass` block (`content_extractor.py:14-15`) reads like a deleted import
  that left its host behind - a merge is the moment to decide whether the block is wanted at all.
- `ContentExtractor`'s dead `min_chunk = 0` default encodes a policy ("keep every code block") that the
  configuration never allows, so a reader of the class alone gets a rule the deployed crawler does not
  have.

## Reason for Change
- `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` explicitly declines to file
  this merge and names this batch as the filer (`:110-112`); not filing it here would leave the requested
  2 KB sweep with no action on the only pair it identified in the crawler's allocation.
- `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md` will move three of the five `# noqa:
  E402` comments in these two files if it lands first; merging first removes those three suppressions and
  one empty `TYPE_CHECKING` block outright, so the two issues must be sequenced rather than both editing
  the same lines.
- The untested-wrapper finding is the same class as
  `issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md`: the stated structure (one
  concern per module, a docstring that names it) is not backed by anything that verifies the concern.

## Implementation Intent
- Option A (recommended, smallest) - one module, both classes kept: create
  `scripts/rag/ingestion/page_content.py` containing `ContentExtractor` and `LanguageResolver` unchanged,
  delete the two files, and repoint the five import sites (`crawler.py:21`, `:29`, `orchestrator.py:24-25`,
  `:39-40`). This satisfies the 2 KB sweep with zero behavior change and no signature change.
- Option B (smaller code) - also dissolve `LanguageResolver`: move `resolve_lang` into
  `crawler_utils.py` as a function next to `detect_lang` (`:271-281`), where the length precondition it
  duplicates already lives, delete the class, and have `orchestrator.py:308` call the function. The
  orchestrator's constructor loses one collaborator and `crawler.py:111` disappears. Take A or B
  explicitly; do not do B silently as part of A.
- Do not fold `ContentExtractor` into `crawler_utils.py`: `crawler_utils.py` is already 12178 B, the
  largest module in the package, and `extract_content` is the only place `BeautifulSoup` is parsed for
  content - moving it would grow the largest module instead of removing a small one.
- Whichever option is taken, delete the empty `if TYPE_CHECKING: pass` block (`content_extractor.py:14-15`)
  and make the `TYPE_CHECKING` import in the merged module import what it annotates
  (`BeautifulSoup` is imported at runtime today at `:12`, so no `TYPE_CHECKING` import is needed).
- Make `min_chunk` a required constructor parameter (drop the `= 0` default) so the value the deployed
  config always provides is the only way to build the extractor.
- Remove the duplicated length rule as part of Option B: express `resolve_lang` as
  `detect_lang(text)` plus the `hint_lang` rule, letting `detect_lang`'s `None` for short text be the
  single short-text signal. Under Option A, note the duplication in a comment instead of changing behavior.

## Target Files or Areas
- `scripts/rag/ingestion/content_extractor.py` (deleted or moved)
- `scripts/rag/ingestion/language_resolver.py` (deleted or moved)
- `scripts/rag/ingestion/page_content.py` (new, under Option A or B)
- `scripts/rag/ingestion/crawler.py` (`:21`, `:29`, `:103`, `:111`, `:115-117`)
- `scripts/rag/ingestion/orchestrator.py` (`:24-25`, `:39-40`, `:78`, `:80`, `:85`, `:87`, `:301`, `:308`)
- `scripts/rag/ingestion/crawler_utils.py` (under Option B: `:271-281` neighborhood)
- `tests/rag/ingestion/test_robots.py` (`:373-375`, `:438-443`), `tests/rag/ingestion/test_crawler_retry_boundary.py` (`:241-248`)

## Required Changes
- No module under `scripts/rag/ingestion/` except `__init__.py` is at or under 2 KB:
  `wc -c scripts/rag/ingestion/*.py` must show no file in `1..2048` bytes other than the package marker.
- `rg -n "ContentExtractor|LanguageResolver" scripts/rag/ingestion` reports both classes (Option A) or
  `ContentExtractor` only (Option B), all from one module file.
- `rg -n "MIN_TEXT_LENGTH_FOR_DETECTION" scripts/rag/ingestion` reports one use site (Option B) or two
  uses with a comment explaining why the crawler side re-tests it (Option A).
- Each merged behavior has a test that names it: the title fallback, the `<pre>` length filter with the
  configured `min_chunk`, the short-text `auto` rule, and the non-`auto` fallthrough.

## Constraints
- Behavior-preserving: `extract_content`'s returned triple, the title fallback rule (`url.split("/")[-1]`),
  the `<pre>` decompose side effect on the soup (`content_extractor.py:47` - the DOM mutation matters
  because `extract_text` runs after it at `:36`, and reordering those two lines changes the body text),
  and `resolve_lang`'s four return shapes must not change.
- Public signatures stay under Option A: `ContentExtractor(min_chunk)`, `extract_content(html, url)`,
  `extract_code_blocks(soup)`, `LanguageResolver()`, `resolve_lang(text, hint_lang)`. Under Option B the
  deleted class is the only signature change, and `orchestrator.py` is the only caller.
- Attribute names on the facade stay (`crawler.py:103`, `:111` are read as `crawler.content_extractor`
  and `crawler.language_resolver` by `tests/rag/ingestion/test_crawler_retry_boundary.py:241,248`); a
  rename would be a separate decision.
- `orchestrator.py:301-308`'s order - extract, then resolve language from the extracted text, then the
  language gate at `:309-312` - is what makes the crawl skip unsupported-language pages; do not reorder
  extraction and resolution while moving code.
- Do not change the value or meaning of `min_chunk` (`config/crawler.toml:52`), and do not touch
  `chunk_splitter.py:165-173`'s `min_chunk` validation (`min_chunk <= max_chunk`), which reads the same
  config key from the chunk side.
- Do not change `MIN_TEXT_LENGTH_FOR_DETECTION` (`scripts/rag/utils.py:19`, value 100) or
  `_CJK_RATIO_THRESHOLD`; both are shared constants with other consumers.
- `docs/21_rag/` names neither class today (`rg -n "ContentExtractor|LanguageResolver" docs/21_rag/*.md`
  is empty), so no doc rewrite is required by the move - but any doc that lists the ingestion modules by
  path (`docs/21_rag/rag_01_system_overview.md`'s pipeline table) must be re-checked.

## Acceptance Criteria
- `wc -c scripts/rag/ingestion/*.py` shows exactly one file at or under 2048 bytes: `__init__.py`.
- `rg -c "noqa" scripts/rag/ingestion` drops from 16 to 13 (the three `E402` suppressions in these two
  files are gone), and `rg -n "if TYPE_CHECKING" -A 1 scripts/rag/ingestion/content_extractor.py` returns
  nothing because the file no longer exists.
- New tests exist for the four behaviors listed in Required Changes, and they fail when the corresponding
  rule is mutated (title fallback, `<pre>` filter, short-text rule, non-`auto` fallthrough).
- `uv run pytest tests/rag/ingestion -q` green; `uv run pytest tests/rag -q` matches the 1050-passed
  baseline; `uv run mypy scripts` green at 516 files; `PYTHONPATH=scripts uv run lint-imports` reports the
  same 10 kept contracts (the `.importlinter` contracts are package-level, so a file rename inside
  `rag.ingestion` must leave them untouched - verify rather than assume).

## Testing Expectations
- Write the characterization tests before moving anything: a new
  `tests/rag/ingestion/test_page_content.py` (or `test_content_extractor.py` + `test_language_resolver.py`)
  that covers: HTML with no `<title>` (fallback to the last path segment), `<pre>` blocks under and over
  the configured `min_chunk`, body text that excludes the extracted code blocks (which fails if the
  decompose/extract order is inverted), `resolve_lang("", "auto") == "en"`, a 100-character Japanese text
  resolving to `"ja"`, and `resolve_lang(short_text, "ja") == "ja"`.
- Keep `tests/rag/ingestion/test_crawler_retry_boundary.py:241-248` unmodified; it is the only test that
  reaches the real `resolve_lang` through the facade, and it is the guard that the facade's attribute
  names survive the move.
- Mutation checks (one per new test): swap `extract_text(soup)` and `extract_code_blocks(soup)` and confirm
  a test fails; change the fallback `url.split("/")[-1]` to `url` and confirm a test fails; delete the
  short-text branch in `resolve_lang` and confirm a test fails. Any surviving mutation means the new
  tests are the merge's only real safety, so they must be written first.
- After the move, run `uv run python tools/check_module_size.py` and `uv run python tools/check_docstrings.py`:
  a new file needs no size-baseline entry today (`tools/check_module_size_baseline.txt` has no
  `rag/ingestion` entries, measured 2026-12-14), and the new module's docstring must satisfy the separator
  rule rather than inherit the grandfathered entry
  (`tools/check_docstrings_baseline.txt:205-220` lists both old file paths, which must be replaced by the
  new path in the same commit, the same way file deletions are handled elsewhere in this repository).

## Documentation Impact
- No `docs/21_rag/` page names either class, so the merge changes at most module paths in prose; re-check
  `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `docs/21_rag/rag_01_system_overview.md` for
  module-path lists.
- Record the 2 KB sweep result in the crawler document the way the ingestion batch recorded its own
  negative result (`issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md:174`): the
  measured sizes, `__init__.py` as the excluded package marker, and `link_discovery.py` (2598 B) as the
  near-miss that is deliberately not merged.
- If Option B is taken, the orchestrator's collaborator list in prose (if any is added later by
  `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`) must describe four
  collaborators, not five.

## Out of Scope
- The `frozenset({"en", "ja"})` inline copies and the CLI `choices` list -
  `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`, which also owns the `auto`
  fallback wording in `crawler.py:184`.
- The `# noqa: E402` placement decision for the remaining files, and whether the language resolver's
  `from rag.utils import MIN_TEXT_LENGTH_FOR_DETECTION` raises PLC0415 once moved -
  `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`.
- Merging `link_discovery.py` (2598 B): it is above the 2 KB threshold and it is the file `008` and `010`
  both change, so absorbing it here would collide with two open issues.
- The chunk stage's own code-block detection (`chunk_splitter.py`'s `_looks_like_source_code`) and the
  question of whether the crawler's `<pre>` rule and the chunker's heuristic should agree - the chunk
  allocation's subject.
- The `resolve_auto_lang` / `detect_lang` shape used by `chunk_preparation.py` on the chunk side, which is
  a second consumer of `crawler_utils.detect_lang` and is not in this batch's allocation.

## Dependencies
- Sequence with `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`: land 005 first and this
  merge inherits three relocated import blocks; land this first and 005's target-file list shrinks by two
  files and three suppressions. Pick one order and record it in both issues' commit messages.
- Should land after `issues/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` if Option B is
  taken: dissolving a collaborator while constructors still take the raw config dict leaves the facade
  mixing two injection styles.
- Independent of `001`, `004`, `006`, `007`, `009`, `010`, `012`, `013`.

## Unresolved Questions
- 不明: is the module-per-concern rule in this package a written convention or an observed habit? No
  document states it, `docs/21_rag/` names neither class, and the package already contains a 12 KB
  `crawler_utils.py` that holds many concerns - so "merge these two" and "keep one concern per file"
  cannot both be rules, and which one governs is undeclared.
- 不明: is `LanguageResolver` a class because a second language behavior is planned (a per-host hint, a
  configured fallback language), or is it shape copied from the other four components? Nothing in the
  config keys suggests a planned behavior (`config/crawler.toml` has no language default key).
- 不明: should the crawler's `min_chunk` (40, used to decide which `<pre>` blocks are kept) and the chunk
  stage's `min_chunk` validation (`chunk_splitter.py:165-173`) be one policy with one owner? They read the
  same config key with different meanings, and today a code block of exactly 40 characters is kept by the
  crawler and then sits at the chunk stage's lower bound.
- 不明: which order - 005 then 011, or 011 then 005 - does the repository want for import-placement
  changes? Both touch the same suppression comments and neither document declares precedence.

## AI Implementation Instruction
Write the new characterization tests first and run them against the current two files
(`uv run pytest tests/rag/ingestion -q`); they must pass before anything moves. Then create
`page_content.py` by moving the two class bodies verbatim, update the five import sites, delete the two
old files, and re-run the same command. Under Option B, do the `LanguageResolver` dissolution in its own
commit after Option A's merge is green, so a behavior change is never entangled with a file move. Do not
delete `tools/check_docstrings_baseline.txt` entries without running
`uv run python tools/check_docstrings.py --update-baseline` in the same commit.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221011
- **Related target files**: `scripts/rag/ingestion/content_extractor.py`, `scripts/rag/ingestion/language_resolver.py`, `scripts/rag/ingestion/page_content.py`, `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_robots.py`, `tools/check_docstrings_baseline.txt`

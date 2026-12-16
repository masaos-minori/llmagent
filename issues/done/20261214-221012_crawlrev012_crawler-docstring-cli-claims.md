# The crawler's own docstrings and CLI text describe an older artifact and an older CLI, and two validation paths in `crawler_utils` are unreachable or unused

## Priority
Medium

## Summary
`crawler.py`'s module docstring (`:1-11`) and its argparse description (`:172`) state three things the
code no longer does: the `--lang` choices are written as `{en,ja}` while the parser accepts
`{en,ja,auto}` (`:181-183`), the output name is written as `rag-src/{timestamp}-{slug}.json` and
`rag-src/yyyymmddhhmmss-{slug}.json` while the writer appends a `-hash8` segment
(`crawl_persister.py:118-127`), and the payload is described as eight fields while the artifact carries
twelve (`pipeline_utils.CrawlJsonPayload`, `:56-69`). `_ensure_rag_db_for_http`'s docstring ends with an
empty cross-reference (`crawler.py:155` "one loud startup error (see)."). In `crawler_utils.py`, two
`isinstance` guards in `parse_target_urls` cannot be reached (`:308-315`), `host_is_public` is not called
by any production path (`:222-251`, its own docstring says so), and `parse_targets_file` (`:51-85`) and
`parse_target_urls` (`:294-323`) validate the same entry shape twice with different error texts and two
different URL validators.

## Background
The claims, as written (verified 2026-12-14):

```
crawler.py:4    BFS web crawler that saves extracted text and code blocks to rag-src/.
crawler.py:5    Entry point: uv run python scripts/rag/ingestion/crawler.py [--url URL ...] [--lang {en,ja}]
crawler.py:7    Output: rag-src/{timestamp}-{slug}.json — JSON payload (not plain text).
crawler.py:8    Fields: url, title, lang, fetched_at, content, code_blocks, etag, last_modified.
crawler.py:172  description="BFS crawler: saves documents to rag-src/yyyymmddhhmmss-{slug}.json"
crawler.py:181-183 --lang choices=["en", "ja", "auto"]
```

The artifact the same file produces has twelve keys - the eight listed at `:8` plus the four envelope keys
`schema_version`, `artifact_type`, `created_by`, `generation_id`
(`pipeline_utils.py:56-69`, and both writers at `crawl_persister.py:94-107` and `:157-171`), and the file
name is `yyyymmddhhmmss-{slug}-{hash8}.json`, where `hash8` is the collision guard that
`tests/rag/ingestion/test_crawl_persister_lang.py:214-222`
(`test_long_prefix_urls_produce_distinct_paths`) exists to pin.

The empty citation:

```
150  def _ensure_rag_db_for_http(self, targets) -> None:
151      """Raise if any target is an HTTP URL but rag_db_path is unconfigured.
155      ... This converts a silent per-URL collapse into one loud startup error (see).
```

`rg -n "(see)" scripts/rag/ingestion` reports this single hit; no other module, issue, or document is
named, and `rg -n "see " scripts/rag/ingestion/crawler.py` shows no other citation in the file.

The unreachable guards, in `parse_target_urls`:

```
306      url_raw, lang_raw = str(entry[0]), str(entry[1])
307
308      if not isinstance(url_raw, str):
309          raise ValueError(f"target_urls entry must be [str, str], got [{type(url_raw).__name__}, ...")
312      if not isinstance(lang_raw, str):
313          raise ValueError(f"target_urls entry must be [str, str], got [{type(url_raw).__name__}, ...")
```

`str(entry[0])` returns a `str` for every input, so both branches are dead: the "got [...]" message they
produce can never appear. The shape check that does run is `isinstance(entry, list | tuple)` plus
`len(entry) != _TARGET_URL_ENTRY_LENGTH` (`:297-305`), which already reject the cases the dead guards
describe. `tests/rag/ingestion/test_crawler_config_validation.py` asserts the messages that are reachable
(`:53`), not these.

The unused public helper:

```
222  async def host_is_public(host: str) -> bool:
231      """...
234      This is a pre-request classification helper: the crawl fetch path judges hosts
235      with :func:`resolve_and_classify` and connects to :func:`pinned_url`, so it
236      does not call this function.
```

`rg -n "host_is_public" scripts` reports only the definition (`crawler_utils.py:222`); every other hit is
a test - `tests/rag/ingestion/test_crawler_redirects.py:112-150` (nine assertions in
`TestHostIsPublic`) and `tests/conftest.py:750`, whose comment names `host_is_public` as a
`getaddrinfo`-stubbing seam. The docstring is honest about being uncalled, which makes it the only
accurate claim in this group.

The two entry validators, side by side:

| Concern | `parse_target_urls` (`:294-323`, config path) | `parse_targets_file` (`:51-85`, `--targets-file` path) |
|---|---|---|
| entry shape | `isinstance(entry, list \| tuple)`, then `len(entry) != 2` (two separate `ValueError`s, identical text) | one combined check, message names the entry index |
| str coercion then type check | `str()` at `:306`, then two unreachable `isinstance` checks | `str()` at `:74`, no type check |
| URL validator | `rag.utils.validate_url` (rejects `file://`) | `_validate_target_url` (`:39-48`, accepts `file://`) |
| lang whitelist | `_VALID_HINT_LANGS` (`:319-321`) | `_VALID_HINT_LANGS` (`:78-81`) |
| error text style | "Each entry in target_urls must be ..." / "Unsupported lang ... in target_urls" | "targets-file entry [i]: unsupported lang ..." |

`_validate_target_url` is used (once, at `:76`), and its docstring explains why it exists separately from
`validate_url` - it accepts `file://`. What is not explained is why the same `[url, lang]` entry shape is
validated by two functions with different messages, since both consume the same TOML shape
(`parse_targets_file`'s docstring at `:55-58` says "the same shape as `target_urls = [[url, lang], ...]`
in `config/crawler.toml`").

The `--lang` claim matters operationally: `crawler.py:5` is the line an operator copies, and it omits the
`auto` value that `:181-183` and the `--lang` help text (`:184-186`, "'auto' detects per-page language by
CJK character ratio") both offer. The duplicated language vocabulary is already filed as its own finding
in `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`, which asks for
`choices=sorted(_VALID_HINT_LANGS)`; this issue is about the prose that contradicts the parser.

## Problem
- The module docstring is the file's contract for a reader who opens `crawler.py` first, and all three of
  its factual claims are stale: a CLI value the parser accepts is missing, the artifact name is missing a
  segment that exists to prevent collisions, and half of the payload's keys are unlisted. A reader who
  trusts `:8` will write a consumer that ignores `generation_id`, which is the key the chunk stage reads
  (`pipeline_utils.validate_envelope`, `:71-107`).
- Two different names for one artifact are in circulation: the docstring's `{timestamp}-{slug}`, the
  argparse description's `yyyymmddhhmmss-{slug}`, and the writer's `yyyymmddhhmmss-{slug}-{hash8}`.
  `007` records that `docs/21_rag/rag_01_system_overview.md` carries the same claim without `hash8`, so
  the wrong name appears in a docstring, an argparse description, and two documentation pages at once.
- `(see)` at `:155` is a broken citation on a startup guard that raises `RuntimeError`: the sentence
  explains the guard's purpose by pointing at nothing, so the reason the guard exists (the per-URL
  fallback `006` documents at `http_fetcher.py:329-349`) survives only as a hint.
- The unreachable `isinstance` guards in `parse_target_urls` carry a `ValueError` message no run can
  produce, which means the pair looks like a type-validation layer while the code that actually validates
  types is the `str()` call above them. `str(entry[0])` will happily turn an int or a dict into `"42"` or
  `"{'a': 1}"` and hand it to `validate_url` - so the message promises type rejection the code does not
  perform.
- `host_is_public` is 30 lines of async DNS logic with nine tests and no production caller. It is a public
  name in a crawler package that the address-policy documentation never mentions as an API, and its
  docstring's honesty ("it does not call this function") makes the maintenance question explicit rather
  than hidden: either it is an API for callers outside the crawl path, or it is the pre-policy version of
  `resolve_and_classify` left behind.
- Two entry validators with two error-vocabulary families means an operator sees different messages for
  the same malformed entry depending on whether it came from `crawler.toml` or a `--targets-file`, and a
  fix to the entry shape has to be made in both places.

## Reason for Change
- `issues/20261214-221007_crawlrev007_crawl-persister-write-duplication.md` names the artifact-name
  documentation fix in its `Documentation Impact` and offers to hand it here; taking the claim here and the
  write-path merge there keeps one owner per claim (`docs/21_rag/rag_01_system_overview.md:56`, `:83`).
- `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` is the finding that explains
  what `(see)` at `:155` is pointing at (the per-URL conditional-header fallback), and its Required
  Changes already ask for the citation to be filled in or deleted - this issue is where the prose fix
  physically lands if 006 is not taken first.
- `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md` owns the language vocabulary
  (`_SUPPORTED_LANGS`, `_VALID_HINT_LANGS`, the CLI `choices` list); the `{en,ja}` text in `crawler.py:5`
  is that finding's documentation face and must be corrected in step with it.
- Stale-contract prose is what this review filed for other allocations
  (`issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md` in the ingestion batch, and
  the pipeline-docstring findings in `issues/20261214-204007_piprev007_...`); the crawler's version is
  worse because two of the three claims are in text users execute.

## Implementation Intent
- Correct the three claims in `crawler.py`'s module docstring and argparse description in one edit:
  `--lang {en,ja,auto}`, one artifact name that includes `-hash8` (matching
  `crawl_persister.make_crawl_filepath`, `:118-127`), and either list all twelve payload keys or drop the
  field list and cite `pipeline_utils.CrawlJsonPayload` (`:56-69`) as the authority. Dropping the list is
  recommended: a docstring that duplicates a TypedDict is a second copy of a contract.
- Resolve `(see)` at `:155`: name the fallback it replaced (the conditional-header lookup path, i.e.
  `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`) or delete the sentence. Do not
  leave an empty parenthetical.
- Delete the two unreachable `isinstance` guards and their `ValueError` messages in `parse_target_urls`
  (`:308-315`). If type rejection is wanted, make it real: validate `entry[0]`/`entry[1]` before coercing
  with `str()`, so the message describes what actually happened.
- Decide `host_is_public` explicitly rather than leaving a tested-but-uncalled public function: either
  (A) document it as the package's pre-request classification API for callers outside the crawl path, with
  a `docs/21_rag/` row that names it, or (B) delete it together with `TestHostIsPublic`
  (`tests/rag/ingestion/test_crawler_redirects.py:112-150`) and the `tests/conftest.py:750` seam comment,
  on the basis that `resolve_and_classify` is the only judgment that decides whether a request is made.
- Merge the two entry validators into one private function that takes an origin label (`"target_urls"` or
  `f"targets-file entry [{i}]"`) and a scheme validator, so the shape rules exist once while the messages
  keep naming where the entry came from (`:51-85`, `:294-323`). Keep `file://` accepted only on the
  `--targets-file` path, which is the path that reads local files.

## Target Files or Areas
- `scripts/rag/ingestion/crawler.py` (`:1-11`, `:150-155`, `:170-186`)
- `scripts/rag/ingestion/crawler_utils.py` (`:39-48`, `:51-85`, `:222-251`, `:294-323`)
- `scripts/rag/ingestion/crawl_persister.py` (`:118-127`) - reference only, to match the artifact name
- `scripts/rag/ingestion/pipeline_utils.py` (`:56-69`) - reference only, as the payload authority
- `tests/rag/ingestion/test_crawler_config_validation.py`, `tests/rag/ingestion/test_crawler_targets_file.py`
- `tests/rag/ingestion/test_crawler_redirects.py` (`:112-150`), `tests/conftest.py` (`:750`)
- `docs/21_rag/rag_01_system_overview.md` (`:56`, `:83`), `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`,
  `docs/21_rag/rag_05_01-configuration-reference.md`

## Required Changes
- `rg -n "\{en,ja\}" scripts/rag/ingestion/crawler.py` returns no hit, and the docstring's `--lang` list
  matches the parser's accepted values.
- `rg -n "\(see\)" scripts/rag/ingestion` returns no hit, and the startup guard's docstring names what it
  replaced or says nothing about it.
- `rg -n "isinstance\(url_raw|isinstance\(lang_raw" scripts/rag/ingestion` returns no hit; a `str`-coercion
  followed by a type check is not a validation strategy.
- `host_is_public` either has a documented caller outside the tests or does not exist; a public async
  helper with no production caller is not an acceptable resting state.
- One entry-shape validator exists in `crawler_utils.py`, and the two error-message families that name the
  entry's origin still name it.

## Constraints
- The artifact filename itself (`crawl_persister.py:118-127`, `yyyymmddhhmmss-{slug}-{hash8}.json`) must
  not change in this issue - only the prose about it. `tests/rag/ingestion/test_crawl_persister_lang.py:214-222`
  pins the name shape, and `007` owns any change to it.
- The CLI surface stays: `--url`, `--targets-file`, `--lang` with the same defaults (`default="en"`,
  `nargs="+"`) and the same mutual-exclusion error (`:198-199`). `tests/rag/ingestion/test_crawler_targets_file.py`
  and `tests/rag/ingestion/test_crawler_config_validation.py` assert CLI behavior; they must stay green.
- `file://` acceptance stays limited to `parse_targets_file`: `crawler.py:138-139` routes `file://` targets
  to `crawl_file`, and `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md` already owns the
  `file://` predicate sites - do not change which path accepts `file://` here.
- Do not touch `resolve_and_classify` (`crawler_utils.py:171-206`) or `pinned_url` (`:209-219`) - the address
  policy is pinned by `tests/rag/ingestion/test_crawler_network_policy.py` and by
  `issues/20261214-221001_crawlrev001_cross-host-hop-policy.md`'s constraints. Deleting `host_is_public`
  must not remove `_ip_is_public` if `resolve_and_classify` uses it (verify with
  `rg -n "_ip_is_public" scripts/rag/ingestion/crawler_utils.py` before deleting anything).
- Do not change `_VALID_HINT_LANGS`'s contents in this issue - `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`
  owns that set.
- Keep both validators' rejection of non-list entries and of `lang` values outside the whitelist; the
  messages may be reworded to share one template, but the existing reachable messages are asserted by
  `tests/rag/ingestion/test_crawler_config_validation.py:53` and must survive.

## Acceptance Criteria
- Reading `crawler.py`'s first eleven lines and running `--help` produce the same statement about accepted
  languages and output file names; `uv run python scripts/rag/ingestion/crawler.py --help` output can be
  diffed against the docstring's claims in the review record.
- `rg -c "schema_version|artifact_type|created_by|generation_id" scripts/rag/ingestion/crawler.py` reports
  either zero (field list replaced by a reference to `CrawlJsonPayload`) or four (the list completed) - not
  a four-key omission.
- Deleting the two `isinstance` guards leaves `parse_target_urls` green under
  `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q`, and the tests that exercise the
  `--targets-file` path (`test_crawler_targets_file.py`) still assert an index-bearing message.
- `uv run pytest tests/rag/ingestion -q` green, `uv run pytest tests/rag -q` matches the 1050-passed
  baseline, `uv run mypy scripts` green at 516 files (mypy is the tool that can confirm no caller of
  `host_is_public` exists: after deletion the suite must show no missing import).

## Testing Expectations
- Add one test that the CLI and the whitelist agree: assert `parser.choices["lang"] == sorted(_VALID_HINT_LANGS)`
  (or the equivalent reached through `main()`), so the `{en,ja}` style claim cannot return. Coordinate with
  `002`: if `002` lands first the assertion uses its imported constant; if this lands first, write the
  assertion against the literal list and let `002` replace the literal.
- Add the missing validation tests that make the merge of the two entry validators safe: an entry of length
  3, an entry that is a string (not a list), and a `lang` value outside the whitelist, asserted once per
  entry source (`target_urls` in config, `--targets-file`). Today only the reachable messages are asserted;
  the merge must not change which of the three rejections fires first.
- For the dead guards: before deleting them, prove they are dead by running `uv run ruff check --select B015,B018 --select F841 scripts/rag/ingestion/crawler_utils.py`
  plus a targeted experiment - pass `[123, "en"]` through `parse_target_urls` and confirm the error names
  the URL, not the type (which is what `str()` coercion does today). Record that output in the commit
  message as the evidence the message was unreachable.
- If Option B for `host_is_public` is taken, the deletion commit must show the test count change
  (`uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` before and after) so the nine
  assertions' removal is visible rather than silent, and `tests/conftest.py:750`'s comment must be updated
  in the same commit.

## Documentation Impact
- `docs/21_rag/rag_01_system_overview.md:56` and `:83`: the artifact name must gain the `-hash8` segment
  (or the code must lose it, which `007` decides - this issue only aligns prose with whichever name survives).
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: confirm the CLI description and the targets-file
  description match the merged validator's messages; add the `--lang auto` value if the page lists CLI
  values at all.
- `docs/21_rag/rag_05_01-configuration-reference.md`: the `target_urls` and `--targets-file` rows keep
  their shape description; if the entry-validator messages are unified, the reference's quoted error text
  (if any) must be re-checked.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: if `host_is_public` is deleted, remove any row that
  presents it as a live failure path; if it is kept as an API, it needs one.

## Out of Scope
- The language whitelist constants and the inline `frozenset({"en", "ja"})` copies -
  `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`.
- The `rag_db_path` startup guard's behavior - it stays a `RuntimeError` either way
  (`issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md`).
- The `file://` predicate sites (`crawler.py:138-139`, `crawl_persister.py:82`) -
  `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md`.
- `LinkDiscovery`'s repeated `normalize_url(urljoin(...))` per anchor -
  `issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md`, which already owns that
  call pair's implementation.
- The artifact filename and the payload write path themselves -
  `issues/20261214-221007_crawlrev007_crawl-persister-write-duplication.md`.
- The `_USER_AGENT` / `_HEADERS` duplication - `issues/20261214-221013_crawlrev013_user-agent-headers-duplication.md`.

## Dependencies
- Pairs with `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md` on the `--lang` claim;
  land them together or accept a window where the docstring and the parser disagree in a different way.
- Pairs with `issues/20261214-221007_crawlrev007_crawl-persister-write-duplication.md` on the artifact
  name: 007 decides the writer, this issue aligns the three places that describe it.
- Pairs with `issues/20261214-221006_crawlrev006_conditional-header-dead-fallback.md` on the `(see)`
  citation; whichever lands first fills it.
- No dependency on config files, `scripts/db/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: is `host_is_public` a supported API for callers outside the crawl path (an MCP tool or an operator
  script that wants a pre-flight check), or is it the superseded pre-`resolve_and_classify` implementation?
  `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` describes the address policy but never names it, and
  deleting it assumes no external caller.
- 不明: what did `(see)` at `crawler.py:155` originally point to - a document that was rewritten, an issue
  number that was dropped, or a sentence that lost its target during the ragrev019 config-validation change?
  Git history would answer it, but no current artifact does.
- 不明: should `parse_target_urls` and `parse_targets_file` accept the same URL schemes? Today the config
  path rejects `file://` (`validate_url`) and the targets-file path accepts it
  (`_validate_target_url:39-48`), so a `[file://..., ja]` entry is valid in one file and invalid in the
  other; whether that asymmetry is intended is not recorded anywhere.
- 不明: should the payload field list live in module docstrings at all, or is `CrawlJsonPayload` plus the
  ingestion documentation the only place it should appear? `007` and this issue both touch descriptions of
  the same 12 keys, and a third copy exists in `docs/21_rag/`.

## AI Implementation Instruction
Prose first, deletions second, merges last. Fix the three docstring/CLI claims and the `(see)` citation, run
`uv run pytest tests/rag/ingestion -q` (it should not move at all - a docstring change that breaks a test
means a test asserts prose, which is worth knowing). Then delete the two unreachable `isinstance` guards and
re-run `tests/rag/ingestion/test_crawler_config_validation.py`. Then merge the two entry validators. Leave
`host_is_public` for its own commit with its test-count delta recorded, because whether it is an API or
residue is an owner decision, not a mechanical one.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221012
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/pipeline_utils.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/conftest.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

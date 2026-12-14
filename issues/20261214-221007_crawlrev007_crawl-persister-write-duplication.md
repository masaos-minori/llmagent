# `CrawlPersister` writes the same payload twice and keeps an import nothing uses

## Priority
Medium

## Summary
`CrawlPersister` builds, serializes, and logs a crawl artifact in two near-identical bodies
(`save` at `crawl_persister.py:91-114` and `save_http` at `:154-176`), stores a class attribute
`self.CrawlJsonPayload` (`:52-55`) that no line ever reads, and re-imports four envelope constants on
every write call (`:31-37`) to avoid a circular import that the import graph does not contain. The
same module also spells three different datetime idioms, including a naive local-time filename
timestamp (`:124`) next to UTC payload timestamps (`:85`, `:162`). Consolidate the write path into one
private method and delete the dead import state.

## Background
The two write bodies, side by side (verified 2026-12-14):

| Step | `save` (local file) | `save_http` (HTTP page) |
|---|---|---|
| lang decision | `detect_lang(content) or "en"` for `auto` (`:73-76`) | none - `lang` arrives resolved (`:145`) |
| lang rejection | `frozenset({"en", "ja"})` inline (`:77-81`), returns `0` | same inline set (`:145-147`), returns `None` |
| other skip guards | missing file (`:64-66`), unreadable file (`:69-71`) | `code_blocks` not a list (`:148-150`), empty content (`:151-153`) |
| envelope | `_crawl_envelope(url, ...)` (`:91-93`) | `_crawl_envelope(url, content, code_blocks)` (`:156`) |
| payload literal | 12 keys, 4 of them copied from `env` (`:94-107`) | 12 keys, 4 of them copied from `env` (`:157-171`) |
| mkdir | `self._rag_src_dir.mkdir(parents=True, exist_ok=True)` (`:108`) | same (`:154`) |
| path | `self.make_crawl_filepath(url)` (`:109`) | `self.make_crawl_filepath(url)` (`:155`) |
| serialize | `orjson.dumps(payload, option=orjson.OPT_INDENT_2)` (`:110`) | same (`:172`) |
| log | `logger.info("saved local file", extra={"url": url, "source_type": "file"})` (`:111-114`) | `logger.info("saved", extra={"url": url, "source_type": "http"})` (`:173-176`) |
| return | `int` (1 / 0) | `Path \| None` |

`orchestrator.py:314` consumes `save_http`'s `Path`; `crawler.py:126` returns `save`'s `int` from
`crawl_file`. Both return conventions are therefore pinned by callers.

The dead attribute:

```
17  if TYPE_CHECKING:
18      from rag.ingestion.pipeline_utils import CrawlJsonPayload
...
50  def __init__(self, config: dict) -> None:
51      self._rag_src_dir: Path = Path(config.get("rag_src_dir", "rag-src"))
52      # Re-import here to avoid circular imports
53      from rag.ingestion.pipeline_utils import CrawlJsonPayload
54
55      self.CrawlJsonPayload = CrawlJsonPayload
```

The two payload annotations (`:94`, `:157`) resolve against the `TYPE_CHECKING` import at `:17-18`
because the module declares `from __future__ import annotations` at `:7`, so `self.CrawlJsonPayload`
is written once and never read - `rg -n "self\\.CrawlJsonPayload" scripts tests` shows only the
assignment.

The per-call import in `_crawl_envelope`:

```
29  def _crawl_envelope(url: str, content: str, code_blocks: list[str]) -> dict[str, str]:
30      """Return the artifact envelope of a crawl payload, with its generation id."""
31      # Local import: pipeline_utils is imported lazily in this module (see above).
32      from rag.ingestion.pipeline_utils import (
33          ARTIFACT_TYPE_CRAWL, CREATED_BY_BY_TYPE, ENVELOPE_SCHEMA_VERSION, compute_crawl_generation_id,
36      )
```

The comment's premise is wrong in two ways: nothing above imports `pipeline_utils` at runtime (the
only non-local import of it is `TYPE_CHECKING`-only at `:17-18`), and there is no cycle to avoid -
`uv run python tools/scan_import_graph.py scripts/rag/ingestion/crawl_persister.py ...` reports
`rag.ingestion.crawl_persister: fan-in 2 fan-out 2 -> ['rag.ingestion.crawler_utils',
'rag.ingestion.pipeline_utils']` and `cycles touching the named modules: none`, while
`pipeline_utils.py:17-21` imports only `shared.logger`, `rag.exceptions`, `rag.models_data`, and
`rag.models_result`. The same false rationale is catalogued across the package in
`issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`.

Repeated expression inside one function: `"" if is_python else content` and `[content] if is_python
else []` appear twice each (`:92` and `:99-100`), so a change to how a `.py` file is represented has
to be made twice in the same method.

Three datetime idioms in one module:

- `:85` `datetime.fromtimestamp(stat.st_mtime, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")` (payload
  `fetched_at` / `last_modified` for files),
- `:124` `datetime.now().strftime("%Y%m%d%H%M%S")` (the filename prefix),
- `:162` `datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")` (payload `fetched_at` for HTTP pages).

`orchestrator.py:313` uses the third idiom for the value it passes in, and `file_routing.py:65,77,291,300`
uses `datetime.datetime.now(datetime.UTC)`. Only the filename prefix is naive and host-timezone-dependent.

## Problem
- Any change to the artifact payload - a new envelope key, a new content field, a serialization option
  - has to be applied to two 12-key literals. `docs/21_rag/rag_01_system_overview.md:56` and `:83`
  advertise the crawl artifact as the contract between the crawler and the chunker, and the
  `CrawlJsonPayload` TypedDict (`pipeline_utils.py:56`) is the only place that shape is written down;
  two literals make that shape drift-prone.
- The envelope already exists as a helper (`:29-44`) yet both call sites still hand-copy four keys out
  of it (`:103-106`, `:167-170`), so the helper does not actually remove the duplication.
- `self.CrawlJsonPayload` is dead state on a public class with an attribute name that shadows a type
  name (`CrawlJsonPayload` is a class, assigned as an instance attribute) - a reader cannot tell
  whether the class exposes the payload type as a public surface.
- `_crawl_envelope` re-resolves four module objects on every page saved, justified by a rationale the
  import graph disproves. Function-level imports that claim a cycle they do not have are how a package
  ends up with a second, undocumented import contract.
- The duplicated ternaries in `save` mean the `.py`-as-code-block rule is expressed twice inside one
  function body; the second pair is the one the payload writes.
- A naive `datetime.now()` filename prefix sorts correctly only within one host timezone, while the
  payload's own `fetched_at` is UTC. Two artifacts written by two hosts (or across a DST boundary)
  get filenames whose ordering does not match their recorded `fetched_at` order - relevant because
  `pipeline_utils.build_manifest` sorts entries by `p.name` (`pipeline_utils.py:377-380`) and the
  chunk stage consumes that order.

## Reason for Change
- `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` enumerated the ingestion
  batch's 2KB merge candidates and explicitly handed `content_extractor.py`, `language_resolver.py`,
  and `link_discovery.py` to this crawler batch; this issue is the crawler-side cleanup of the module
  that actually writes the crawl artifact, so that a later merge does not have to carry two payload
  literals into a bigger file.
- `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md` establishes the import-graph evidence
  (`cycles touching the named modules: none`) that this module's two "avoid circular imports" comments
  contradict; the comments and the function-level import should be decided once, not per file.
- The payload-shape drift risk is the same class as
  `issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md`: the contract a reviewer
  reads (docs plus TypedDict) is not the thing the code enforces.

## Implementation Intent
- Option A (recommended) - one write path: add a private method
  `_write_crawl_payload(url: str, payload: CrawlJsonPayload) -> Path` that does mkdir,
  `make_crawl_filepath`, `orjson.dumps(..., OPT_INDENT_2)`, the `extra={"url", "source_type": ...}` log,
  and returns the path; have both `save` and `save_http` build the payload and call it. Keep the two
  public signatures, skip guards, log messages, and return types exactly as they are.
- Merge the envelope into the payload in one place: either spread it (`{**content_fields, **env}`)
  inside a small builder used by both methods, or add an envelope helper to `pipeline_utils.py` next to
  `compute_crawl_generation_id` (`:109`) and spread its result. The goal is one list of the four
  envelope keys in the crawler package.
- Move the four envelope-constant imports from `_crawl_envelope` (`:32-37`) and the `CrawlJsonPayload`
  import to module level together with the placement cleanup in
  `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`; keep `TYPE_CHECKING` only for names
  that are annotation-only.
- Delete `self.CrawlJsonPayload` (`:52-55`) and its comment.
- Compute the `.py`-as-code-block split once in `save` (`:90-93`) and reuse the values in the payload.
- Decide the filename timestamp explicitly: either `datetime.now(UTC).strftime("%Y%m%d%H%M%S")`
  (matches the payload's UTC `fetched_at`) or keep naive local time with a comment stating that the
  prefix is an operator-facing label and not an ordering key.

## Target Files or Areas
- `scripts/rag/ingestion/crawl_persister.py` (`:17-26`, `:29-44`, `:50-55`, `:57-115`, `:117-127`, `:129-177`)
- `scripts/rag/ingestion/pipeline_utils.py` (only if an envelope builder is added next to `:109`)
- `tests/rag/ingestion/test_crawl_persister_lang.py` (`:87-140`, `:214-230`, `:253-286`)
- `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_ingestion_freshness.py`

## Required Changes
- Exactly one place in the crawler package writes a crawl artifact file (mkdir + serialize + path
  selection + log), and it is called by both public save methods.
- The four envelope keys appear in one list, not in two 12-key literals.
- `rg -n "self\\.CrawlJsonPayload" scripts` returns no hit, and no function-level `from rag.ingestion.pipeline_utils import` remains in `crawl_persister.py`.
- The module uses one datetime idiom for "now", chosen deliberately, and the other one is commented
  as the file-mtime conversion it actually is (`:85`).

## Constraints
- Behavior-preserving at the artifact level: the written JSON keys, their order-insensitive content,
  and the filename format `yyyymmddhhmmss-{slug}-{hash8}.json` (`:118-127`) must not change.
  `tests/rag/ingestion/test_crawl_persister_lang.py:107-128`
  (`test_written_envelope_keys_come_from_the_canonical_constants`) and `:214-222`
  (`test_long_prefix_urls_produce_distinct_paths`, which pins the `hash8` suffix) must pass unmodified.
- Return-type contracts stay: `save` returns `1`/`0` (`crawler.py:124-126` propagates it as
  `crawl_file`'s int), `save_http` returns `Path | None` (`orchestrator.py:314-327` uses the path).
- Skip-branch behavior stays silent-and-zero / silent-and-None, with the same log messages and levels
  (`tests/rag/ingestion/test_crawl_persister_lang.py:181-194`, `:253-271`).
- The `extra={"url": ..., "source_type": ...}` log fields must stay: `docs/21_rag/rag_05_03-logging.md:42`
  documents `url` and `source_type` as structured fields for the ingestion stages.
- Do not change the artifact envelope semantics owned by `pipeline_utils.py` (`ENVELOPE_SCHEMA_VERSION`,
  `ARTIFACT_TYPE_CRAWL`, `CREATED_BY_BY_TYPE`, `compute_crawl_generation_id`) - the generation-id and
  envelope-validation decisions are recorded outcomes; only the crawler-side *call shape* changes.
- Changing the filename timestamp to UTC is a visible artifact change (file names shift on non-UTC
  hosts); it must be a stated decision in its own commit, not a side effect of the write-path merge.

## Acceptance Criteria
- `rg -c "orjson.dumps" scripts/rag/ingestion/crawl_persister.py` is `1`, and
  `rg -c "mkdir(parents=True" scripts/rag/ingestion/crawl_persister.py` is `1`.
- `rg -n "CrawlJsonPayload" scripts/rag/ingestion/crawl_persister.py` shows one module-level import
  and two annotation uses, with no `self.` assignment.
- `uv run mypy scripts` is green at 516 files (2026-12-14 baseline) - the payload annotations must
  still resolve against the imported TypedDict.
- `uv run pytest tests/rag/ingestion -q` is green, and `uv run pytest tests/rag -q` matches the 1050
  passed baseline.

## Testing Expectations
- Write the characterization first: one test per save method that captures the full written JSON
  object and compares it key-by-key (extend `test_crawl_persister_lang.py:87-105`, which already
  asserts both payload shapes carry the envelope). With those two tests in place, the merge is a
  mechanical refactor.
- Add one test that proves a single write path exists: monkeypatch `CrawlPersister._write_crawl_payload`
  (the new private method) and assert both `save` and `save_http` route through it - that assertion
  is what stops a third copy from appearing later.
- Keep `test_long_prefix_urls_produce_distinct_paths` (`:214-222`) and
  `test_simulated_save_writes_one_file_per_url` (`:224-251`) unmodified; they are the artifact-shape
  guard.
- Mutation check: delete the `hash8` suffix from `make_crawl_filepath` and confirm
  `test_long_prefix_urls_produce_distinct_paths` fails - proof the filename contract is actually
  tested before the datetime decision is made.
- If the timestamp decision changes the prefix, run `uv run pytest tests/rag -q` (not just
  `tests/rag/ingestion`): `test_ingestion_freshness.py` and the chunk-stage tests consume artifact
  filenames end to end.

## Documentation Impact
- `docs/21_rag/rag_01_system_overview.md:56` and `:83` document the artifact name as
  `rag-src/yyyymmddhhmmss-{slug}.json`, which omits the `-hash8` suffix the code has appended since
  the collision fix; align them in this change (they describe exactly this method) or hand them to
  `issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md`, which already collects the
  same claim in `crawler.py:172`'s argparse description.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the artifact-naming paragraph must match the
  chosen timestamp convention if the prefix changes.
- `docs/21_rag/rag_05_03-logging.md:42`: confirm the `source_type` field values (`file` / `http`) are
  unchanged.

## Out of Scope
- The `frozenset({"en", "ja"})` inline copies in this file - `issues/20261214-221002_crawlrev002_language-whitelist-duplication.md`, which also
  owns the duplicated `auto` resolution rule (`:73-76`).
- The `file://` prefix construction at `:82` - already filed at
  `issues/20261214-215048_ingestrev004_file-url-predicate-sites.md`.
- Merging `content_extractor.py` and `language_resolver.py` - `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`.
- Chunk-side artifact naming, manifests, and generation pointers (`pipeline_utils.py:360-395`) - the
  chunk allocation's subject.
- `save_http`'s `fetched_at` fallback (`:161-162`) versus the caller-supplied value at
  `orchestrator.py:313-314`: which layer owns the timestamp is recorded under the crawl-session issue
  below, not here.

## Dependencies
- Land together with, or after, `issues/20261214-221005_crawlrev005_dead-e402-suppressions.md`:
  deleting the function-level imports here is the same import-placement decision, and the two issues
  share the graph evidence.
- Feeds `issues/20261214-221009_crawlrev009_crawl-session-parameter-plumbing.md`: a single write path
  is the natural place to pass a per-crawl timestamp instead of `save_http`'s fallback.
- Independent of `001`, `003`, `004`, `006`, `008`, `010`.

## Unresolved Questions
- 不明: is the `yyyymmddhhmmss` filename prefix meant to be a sort key at all? Nothing parses it
  (`rg -n "yyyymmddhhmmss|%Y%m%d%H%M%S" scripts` finds only the two docstrings and `datetime.now()`),
  and the chunk stage sorts by file name (`pipeline_utils.py:377-380`), so whether UTC-vs-local matters
  depends on an intent no document records.
- 不明: is `self.CrawlJsonPayload` (`:55`) intended to expose the payload type as a public attribute
  for external scripts, or is it residue from a module-level-function era? No caller reads it today;
  deleting it assumes nothing outside the repository reads it.
- 不明: should the two save methods converge on one return type (`Path | None`), given `save`'s `int`
  is only propagated by `crawler.py:126`'s CLI-facing `crawl_file`? A return-type change would touch
  `tests/rag/ingestion/test_crawler_targets_file.py` and the CLI exit-code meaning.
- 不明: should `save` compute the `.py`-as-code-block split with the same helper the chunk stage uses,
  or is the crawler's rule (`path.suffix == ".py"`, `:90`) intentionally independent from the chunker's
  code detection? Both currently exist and neither references the other.

## AI Implementation Instruction
Do the deletions first (`self.CrawlJsonPayload` at `:52-55`, then the function-level import at
`:31-37` moved to module level), run `uv run pytest tests/rag/ingestion -q` after each, then extract
`_write_crawl_payload` and convert `save_http` (the simpler body), run the suite again, then convert
`save`. Stop after the first failure and read it: the payload literals are the risky half, and a
missing key shows up as a `test_written_envelope_keys_come_from_the_canonical_constants` failure rather
than as a type error. Do not decide the timestamp question in the same commit as the write-path merge.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion crawler review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-221007
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/orchestrator.py`, `scripts/rag/ingestion/crawler.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

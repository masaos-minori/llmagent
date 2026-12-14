# The routing journal is read in full on every route call and grows with no retention policy

## Priority
Medium

## Summary
`FileRouter` reads and parses the entire `rag-src/journal.jsonl` at the start of every `route()`
call, and the journal grows by one line per move attempt forever: no prune, rotation, compaction, or
size gate exists in code, configuration, or documentation. The read cost of a run therefore grows
with the cumulative history of every run since installation, and the artifact has no documented
deletion policy while its sibling artifacts do.

## Background
The journal exists to make retried runs idempotent. The module docstring states the purpose: "Every
move attempt returns one RoutingResult and appends one line to the append-only
rag-src/journal.jsonl, so a retried run never re-attempts a completed move"
(`scripts/rag/ingestion/file_routing.py:7-11`), and `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:123-127`
documents the same contract: each attempt appends one line, a journal write failure is logged without
stopping routing, and "An attempt already recorded as `moved` is not re-attempted".

The mechanism in code:

- `file_routing.py:240-242` - `_journal_path()` returns `self._chunk_dir.parent / "journal.jsonl"`,
  i.e. `/opt/llm/rag-src/journal.jsonl` for the configured layout.
- `file_routing.py:244-258` - `_journal_moved_sources()` reads the whole file
  (`journal_path.read_bytes().splitlines()`, `:247`), parses every line with `orjson.loads` (`:253`),
  silently skips unparsable lines (`:254-255`), and returns the set of `source` values whose status
  is `moved` (`:256-257`).
- `file_routing.py:124-125` - `route()` calls it once per invocation, before either loop, and consults
  the set at `:130-132` and `:183-185`.
- `file_routing.py:85-100` - `append_journal_entry()` opens the file in append mode and writes one
  JSON line per attempt; a write failure is logged and ignored.
- `file_routing.py:73-82` - each entry carries `run_id`, `timestamp`, `source`, `destination`,
  `status`, and `failure_reason`.

Verified 2026-12-14:

- `FileRouter` is constructed once per ingestion run (`scripts/rag/ingestion/ingester.py:184`) and
  caches nothing: the full read happens inside every `route()` call. `route()` is reached once or
  twice per URL group (`ingester.py:398` skip path, `:446` partial-embedding-failure path, `:522`
  commit path) plus once per grouping-rejection batch (`ingester.py:266` through
  `_route_group_failed`, `:530`). With `G` groups the journal is fully read and parsed up to about
  `2G + 1` times in one run.
- Every attempt appends, including attempts that will certainly be retried: a `skipped_conflict`
  leaves the source file where it is (`file_routing.py:129-140`, `:203-212`) and does not record
  `moved`, so the same file is re-attempted and re-appended on every later run. `exit_code()` does
  not count `skipped_conflict` as a failure (`ingester.py:144-154`, and
  `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:129-132`), so such a run reports success while
  appending forever.
- Nothing prunes, rotates, compacts, or size-gates the journal: no code under `scripts/` references
  `journal.jsonl` except `file_routing.py`, no key in `config/ingester.toml` concerns it, and
  `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:32-36` lists a Deletion Policy for the crawl
  artifacts, the chunk/manifest/pointer artifacts, and `registered/` - `journal.jsonl` is not a row in
  that table. `docs/21_rag/rag_01_system_overview.md:73` states the retention position for
  `registered/` ("No automated retention or cleanup ... adding cleanup requires a separate design
  decision") without extending it to the journal.
- Chunk artifact names are generation-scoped (`pipeline_utils.py:360-362`,
  `{stem}-{generation_id}-{idx:04d}.json`) and generation ids are deterministic over the grouping-key
  fields including `fetched_at` (`pipeline_utils.py:116-127`: "a rebuild of identical content yields
  the same id"). Assumption, not verified as reachable in a deployed run: because the skip test is a
  source-path string match against a history that is never expired, a source path that legitimately
  reappears in `chunk/` after an earlier completed move would be reported as `moved` without being
  moved, leaving the file in `chunk/` while the run reports success. No document states which
  scenario the journal is designed for, so the reachability is unresolved (see Unresolved Questions).

## Problem
- Read cost is proportional to lifetime history, not to the work of the current run: a run that routes
  40 files parses every journal line the installation has ever written, up to about `2G + 1` times.
- Growth has no bound and no owner. A permanently conflicting file appends a line every run and never
  changes the exit status, so the journal can grow while every run reports success.
- The artifact is undocumented as an artifact: it is written under `rag-src/` but is absent from the
  File Lifecycle table that the pipeline uses to state where files come from and who removes them.
- The parse step discards damage silently: unparsable lines are skipped (`:254-255`), so a truncated
  or corrupted journal degrades into "no recorded moves" with no signal, which is exactly the state
  the idempotence mechanism exists to avoid.

## Reason for Change
- The pipeline already treats unbounded `rag-src/` growth as a design decision that must be made
  explicitly (`docs/21_rag/rag_01_system_overview.md:73`); the journal is a second growing file in the
  same directory that never went through that decision.
- `issues/20261214-215053_ingestrev009_error-metadata-write-observability.md` and this issue touch the
  same `route()` body: the routing result shape and the journal write path should be settled once,
  together.
- Cost and clarity, not correctness: nothing here corrupts data today, but the mechanism's guarantee
  silently weakens as the file grows or is damaged.

## Implementation Intent
- Make the journal read once per run: build the already-moved set when the `FileRouter` is created or
  on the first `route()` call and reuse it, appending new entries to the in-memory set as they are
  recorded. This removes the repeated full read without changing any routing decision.
- Then decide the journal's retention, in this order of preference:
  - Option A: state a retention policy and implement the smallest one that satisfies it (for
    example, drop entries whose source path no longer exists under `chunk/` when the journal is
    loaded, and rewrite the file once per run).
  - Option B: declare the journal a bounded operational record and document an operator runbook for
    truncating it, similar to the manual-cleanup wording used for `registered/`.
  - Option C: replace the mechanism with the fact it is approximating - a source path that was moved
    no longer exists in `chunk/` - and document why the journal is still needed. Do not choose this
    without first answering the reachability question below, because the journal exists precisely for
    the reappearance case.
- Report journal damage instead of skipping it silently: a line that fails to parse should produce one
  WARNING per run (not per line) naming the file.
- Add `journal.jsonl` to the File Lifecycle table with an explicit Deletion Policy, whichever option
  is chosen.

## Target Files or Areas
- `scripts/rag/ingestion/file_routing.py`
- `scripts/rag/ingestion/ingester.py` (`FileRouter` construction, `:184`)
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
- `docs/21_rag/rag_01_system_overview.md` (retention wording only)
- `tests/rag/ingestion/test_file_routing.py`

## Required Changes
- Load the already-moved set at most once per `FileRouter` instance, keeping the recorded entries
  updated as attempts are appended.
- Implement the chosen retention behavior, or document the manual policy and the operator command.
- Emit one warning when the journal contains unparsable content.
- Add a `journal.jsonl` row to the File Lifecycle table with Created By, Content, and Deletion Policy.

## Constraints
- Routing decisions must not change: the already-moved skip (`file_routing.py:130-132`, `:183-185`),
  the destination-conflict rule (`:129-140`, `:203-212`), and the per-attempt `RoutingResult` contract
  documented at `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:117-132` stay as they are.
- A retried run must still complete routing for files whose move failed in an earlier run
  (`docs/21_rag/rag_05_02-execution-guide.md:46`); a caching or retention change must not make a
  pending file look already-moved.
- Journal write failures must stay non-fatal (`file_routing.py:85-100`).
- Do not add a retention default (an age, a line count, or a size) without approval: numeric defaults
  in this repository are gated by the SHARED-006 confirmation rule
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
- No `scripts/db/` change: the journal is a filesystem artifact, not a store, and the capacity metrics
  in `config/ingester.toml` measure `rag.sqlite`, not `rag-src/`.

## Acceptance Criteria
- `rg "journal_path.read_bytes|_journal_moved_sources" scripts/rag/ingestion` shows one read per
  `FileRouter` lifetime, asserted by a test that calls `route()` twice and counts reads.
- `journal.jsonl` appears in `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`'s File Lifecycle
  table with a stated Deletion Policy.
- A corrupted journal line produces a visible warning at least once per run instead of being silently
  ignored.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, and `uv run mypy` are clean.

## Testing Expectations
- Add a test that two `route()` calls on one `FileRouter` read the journal once, and that an entry
  appended by the first call is honored by the second.
- Add a test for the chosen retention behavior: entries whose source no longer exists under `chunk/`
  are dropped (Option A) or the documented manual truncation path keeps working (Option B).
- Add a test that a journal containing a truncated line still routes correctly and logs one warning.
- Keep the existing journal tests in `tests/rag/ingestion/test_file_routing.py` (already-moved skip,
  conflict behavior, journal field names) green.
- Mutation check: removing the `already_moved` skip must fail an existing test; if none fails, the
  skip has no coverage and that gap must be reported.

## Documentation Impact
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`: add the `journal.jsonl` row to the File
  Lifecycle table and extend the Retention note (`:40`) to name it.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: state when the journal is read, what a
  corrupt journal means, and the chosen retention rule.
- `docs/21_rag/rag_01_system_overview.md`: extend the "Retention" paragraph (`:73`) only if the
  decision covers `rag-src/` as a whole.

## Out of Scope
- `registered/` and `failed/` retention, which the existing documents already declare as an open design
  decision (`docs/21_rag/rag_01_system_overview.md:73`).
- The journal-entry schema redesign and the `run_id` semantics; the field list stays as documented.
- The `.error.json` sidecar write path - tracked in
  `issues/20261214-215053_ingestrev009_error-metadata-write-observability.md`.
- The chunk generation lifecycle (manifest, pointer, `cleanup_other_generations`) - chunk review batch.
- Log rotation for `/opt/llm/logs/ingest.log`, which is a different artifact with its own policy.

## Dependencies
- Sequence with `issues/20261214-215053_ingestrev009_error-metadata-write-observability.md`: both change
  `route()`'s body and its reporting; doing them in one plan avoids two rewrites.
- The Option C evaluation depends on the chunk-generation answer from the chunk review batch
  (`chunk_file_name` and `compute_chunk_generation_id`).
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: which real scenario is the journal's already-moved skip designed for, given that a completed
  move removes the source file from `chunk/`? Whether a source path can legitimately reappear with the
  same name (identical-content rebuild, manual restore, interrupted run) is not stated in any document
  and could not be confirmed from the source.
- 不明: is a bounded journal an accepted operational requirement, and who owns truncation - the
  pipeline, the deploy scripts, or the operator?
- 不明: should `skipped_conflict` eventually become a reported failure when the same conflict repeats
  across runs, or is a permanent conflict an accepted steady state that `exit_code()` must keep
  reporting as success?
- 不明: does a journal write failure that is currently logged without stopping routing need to be
  visible in the run summary?

## AI Implementation Instruction
Cache the already-moved set first, verify the routing tests are unchanged, then handle retention as a
separate decision with the user. Do not introduce a numeric retention default. Do not replace the
journal with a filesystem check until the reappearance scenario is answered; the skip exists for a case
the current documents do not name.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215054
- **Related target files**: `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`, `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `tests/rag/ingestion/test_file_routing.py`

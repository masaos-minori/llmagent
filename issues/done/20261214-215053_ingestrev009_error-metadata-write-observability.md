# FileRouter's error-metadata method names a write it does not perform, and a failed sidecar write leaves no trace

## Priority
Medium

## Summary
`FileRouter.write_error_metadata` builds a dictionary; the `.error.json` write happens elsewhere in
`route()`, and when that write fails the failure is logged and nothing else records it - not the
routing result, not the journal, not the run summary, and not the exit code. The method's name and
docstring, the module docstring, and the two function-level `import shutil` statements should be
restated so the module describes what it actually does.

## Background
`scripts/rag/ingestion/file_routing.py` routes every chunk file after the ingestion decision and
appends one journal line per move attempt (module docstring, `:7-11`). Its metadata path is split
across two places:

- `scripts/rag/ingestion/file_routing.py:267-315` - `write_error_metadata(path, failure_reason)`
  reads the payload (`:277-278`), returns either the generic unreadable-payload dict (`:286-293`)
  or the payload-derived dict (`:295-315`). Its body contains no write; its docstring begins "Write
  .error.json metadata for a failed chunk; a sidecar is always returned", and it is a public method
  that tests call directly (`tests/rag/ingestion/test_file_routing.py:56`,
  `tests/rag/ingestion/test_ingester.py:1671`).
- `scripts/rag/ingestion/file_routing.py:187-198` - `route()` calls it, and only here does the file
  get written: `error_path = failed_dir / f"{path.stem}.error.json"` (`:189`) and
  `error_path.write_bytes(orjson.dumps(error_metadata))` (`:191`), with an `except OSError` that
  logs a WARNING and continues (`:192-198`).

Verified 2026-12-14:

- Two docstrings state the write as unconditional: `FileRouter`'s class docstring "writes error
  metadata" (`file_routing.py:104`) and `route()`'s "a .error.json sidecar always written for each
  failed file" (`:114`), while the write at `:191` is inside a block whose `except OSError` continues
  the loop (`:192-198`).
- After a sidecar write failure the code proceeds to the move (`:203-236`), so the chunk file lands
  in `failed/` with no `.error.json`, and the `RoutingResult` appended for that file carries
  `MOVED` (`:232-235`) with the original failure reason - nothing records the missing sidecar.
- `routing_failures` counts only `RoutingStatus.FAILED` and `DB_COMMITTED_ROUTING_PENDING`
  (`scripts/rag/ingestion/ingester.py:573-578`), so a sidecar failure cannot change the counter, the
  summary, or `exit_code()` (`ingester.py:144-154`).
- The journal records move attempts only (`_record_attempt`, `file_routing.py:260-265`); a sidecar
  failure produces no journal line.
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:112-116` describes the sidecar as written
  "for every file the group routes", and the module docstring at `:9` says "Error metadata
  (.error.json) written for failed chunks". Neither states the failure case.
- The module imports `datetime`, `os`, `orjson`, `pathlib` at module level (`:13-27`) but not
  `shutil`; `import shutil` appears inside `route()` twice, once per loop iteration path
  (`:142` before the `shutil.move` at `:144`, `:214` before the `shutil.move` at `:216`). Both
  statements execute on every file attempt.
- `write_error_metadata` re-reads and re-validates the payload (`:278`), the third full parse of the
  same file in one run, which is the cost tracked in
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`.

## Problem
- The name promises an effect the method does not have, and the docstring mixes the effect with what
  the method returns: "a sidecar is always returned" is a statement about a dict, not about a file
  existing on disk. A reader who calls the method expecting a file gets none.
- The only real write site is silent on failure. An operator auditing `failed/` cannot distinguish
  "no sidecar because the payload was unreadable" (the generic dict is still written, `:286-293`)
  from "no sidecar because the write failed" (nothing is written), and the run reports success for
  that file.
- The two function-level `import shutil` statements are inconsistent with the module's own import
  style and re-enter the import machinery per attempted file, while the module docstring claims the
  move mechanism is `shutil.move` as a documented contract
  (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:119`).

## Reason for Change
- This is the module that owns the operator-visible artifacts (`registered/`, `failed/`,
  `.error.json`, `journal.jsonl`); its vocabulary should be exact, in the same spirit as
  `issues/20261214-204014_piprev014_stale-docstring-claims.md` on the query side.
- A silent artifact failure contradicts the pipeline's stated failure model, where every move
  attempt has a recorded status and the exit code reports routing failures
  (`docs/21_rag/rag_05_02-execution-guide.md`).
- Fixing the vocabulary is a precondition for the parse-once change: that issue wants
  `write_error_metadata` fed from an already-validated document, which is easier to specify once the
  method's role (build vs write) is settled.

## Implementation Intent
- Move `import shutil` to module level and delete both function-level statements.
- Choose one honest shape for the metadata path and apply it:
  - Option A: rename the builder to `build_error_metadata` and keep the write in `route()`, then
    report a write failure explicitly - extend `RoutingResult` with a distinct status, or record it
    in the journal entry, so the run summary and exit code reflect it.
  - Option B: make the method perform the write (take the destination directory), return the
    written path or a failure marker, and let `route()` map that outcome into the result it already
    appends.
- Under either option, state in `route()`'s docstring and in
  `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` what happens when the sidecar cannot be
  written, and keep the documented rule that a move failure never blocks the rest of the run.
- Do not add a new `RoutingStatus` value without checking the status vocabulary already documented in
  `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:117-121` and the journal field list.

## Target Files or Areas
- `scripts/rag/ingestion/file_routing.py`
- `scripts/rag/ingestion/ingester.py` (`_record_routing`, `_build_summary`, if a new status is added)
- `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingester.py`
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

## Required Changes
- Module-level `import shutil`; delete `file_routing.py:142` and `:214`.
- Rename or relocate the metadata write so no method name claims an effect its body does not
  perform, and correct the method docstring's "Write ... is always returned" wording.
- Make a failed `.error.json` write observable through at least one of: the `RoutingResult` status,
  the journal entry, or the run summary.
- Correct the module docstring's unconditional "written for failed chunks" wording (`:9`), the class
  docstring's "writes error metadata" (`:104`), and `route()`'s "sidecar always written for each
  failed file" (`:114`) to match the failure behavior chosen.

## Constraints
- `shutil.move` stays the move mechanism (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:119`);
  no change to move semantics, destination conflict rules (`:129-132`), or the journal's
  already-moved skip (`file_routing.py:130-132`, `:183-185`).
- The `.error.json` key rules must stay as documented: envelope keys plus the `rag_ingester`
  creator always, payload-derived keys only when the payload is readable, `chunk_index` as an
  integer (`file_routing.py:270-275`).
- `RoutingStatus` values are a published vocabulary in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:117-121`
  and in the journal; adding one requires updating that list in the same change, and changing
  `exit_code()` semantics requires explicit approval.
- A sidecar failure must not stop routing or raise into `ingest_url_group`: the current continue-on-error
  behavior is documented and must be preserved.
- `RoutingResult` is a frozen dataclass consumed by `_record_routing` (`ingester.py:535-537`); any new
  field must keep the existing positional construction sites working or be updated in all of them.

## Acceptance Criteria
- `rg "import shutil" scripts/rag/ingestion` shows exactly one module-level statement in
  `file_routing.py`.
- No public method name implies a side effect its implementation does not perform.
- A test proves that a failing `.error.json` write is visible in the run's reported outcome (the
  status, the journal, or the summary) while the move still completes.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, and `uv run mypy` are clean.

## Testing Expectations
- Add a test that patches the sidecar write to raise `OSError` and asserts the documented outcome:
  the file still moves to `failed/`, the failure is reported through the chosen channel, and the run
  does not crash.
- Keep the existing sidecar content assertions in `tests/rag/ingestion/test_file_routing.py` and the
  unreadable-payload generic sidecar case.
- Mutation check: removing the `except OSError` at `file_routing.py:192` must fail a test (today the
  branch is untested for its observable consequence).
- If Option A renames the method, update both test call sites in the same commit; do not keep a
  compatibility alias without an explicit decision.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the sidecar wording (who writes it, what a
  write failure means) and the status list if a new status is introduced.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: add the sidecar-write failure case to the
  ingestion failure table only if it becomes an observable outcome.
- `docs/21_rag/rag_05_02-execution-guide.md`: mention the new exit-status consequence only if
  `exit_code()` changes.

## Out of Scope
- The third parse of the payload inside the metadata path - tracked in
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`.
- Journal retention and the per-`route()` full journal read - tracked in
  `issues/20261214-215054_ingestrev010_moved-source-journal-growth.md`.
- The unreachable guards inside `write_error_metadata` (`:303-309`) - tracked in
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`.
- `registered/`, `failed/` directory layout changes, and any cleanup tool for orphaned files.

## Dependencies
- Pairs with `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`: settle
  build-vs-write here before feeding that issue's validated document into the metadata path.
- Related vocabulary issue: `issues/20261214-204010_piprev010_stage-name-vocabulary-mix.md`
  (published status vocabularies that code and docs must agree on).

## Unresolved Questions
- 不明: is a missing `.error.json` today an accepted operational state (the WARNING in
  `/opt/llm/logs/ingest.log` is considered sufficient), or should it be a reported routing failure
  that changes the exit code? No document decides this.
- 不明: should `write_error_metadata` remain part of `FileRouter`'s public surface, given only tests
  call it from outside the class?
- 不明: is the function-level `import shutil` a deliberate import-cost choice (for example a packaging
  or Nuitka constraint) or an artifact of the class extraction? No comment states a reason.

## AI Implementation Instruction
Do the import move first and re-run the suite; then handle the build-vs-write decision with the user
before changing any status vocabulary. Keep every documented key rule of the sidecar payload intact,
and never let a sidecar failure raise or stop routing.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215053
- **Related target files**: `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_file_routing.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

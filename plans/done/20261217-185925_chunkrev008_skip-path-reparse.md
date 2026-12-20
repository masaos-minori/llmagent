## Goal
- Remove the full source parse from the already-chunked skip branch of `ChunkSplitter.process_file`, make the skip record carry the stem and the active generation id in its message text, and keep the skip classification, the return value and every written artifact unchanged.

## Priority
Low

## Scope
- **In-Scope** (recommendation taken in UNK-01: drop the parse): `scripts/rag/ingestion/chunk_splitter.py` (the skip branch of `process_file`; `_generation_is_active` renamed and given a `str | None` result; its one other caller in `_write_chunk_files`); `tests/rag/ingestion/test_chunk_splitter.py` (skip tests); one sentence in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`.
- **Out-of-Scope**: the cost of `validate_generation` on the skip path (documented behavior); classifying a missing source file separately from `skipped` (UNK-03); counting an unreadable source with an active generation as `failed` (UNK-02); the discard-record contract and the formatter limitation; any chunk, manifest or pointer behavior.
- **Dependencies**: after the chunkrev007 Plan, which edits the digest computation in the same function that holds the other caller of the helper.
  - **Depends on**: plans/20261217-185816_chunkrev007_chunk-metadata-key-duplication.md | phase 2 | that phase edits the metadata and digest statements in `_write_chunk_files`, which also calls the helper renamed here

## Background
On the skip branch (`force=False` and an active valid generation) `process_file` calls `_read_source_data`, which runs `read_crawl_json` (read, JSON decode, envelope and field validation) and builds a `ChunkDocument`, only to log its `url`; the document is then discarded and the function returns 0.

Verified at the evidence revision (HEAD `eefad5978`):
- The skip branch reads and validates the whole source for one log field; it runs for every unchanged source on every run.
- The Issue states that an unreadable source on this branch is silent. That is wrong: `_read_source_data` already logs `ERROR "skip <name>: <error>"` on `FileNotFoundError` or `ChunkFormatError` before returning `None`, so the case is visible today. The Issue's third change (add a log line for the unreadable case) targets a state that does not exist, and it cannot coexist with removing the read: without a read the branch cannot know the source is unreadable.
- The `url` on the skip record is passed through `extra=`; the shared formatter does not serialize it to the JSON line (documented in `docs/21_rag/rag_05_03-logging.md`), and the message text `skip (already chunked)` contains no url, so the field is not observable in the log file today. No consumer of the skip record exists in `scripts/`, `tools/`, `docs/` or `deploy/` (`rg`).
- `_generation_is_active` has two callers (the skip branch and `_write_chunk_files`), reads the pointer, validates the generation and returns a `bool`, discarding the generation id.
- The skip classification is locked by `TestRunAllAndMainExitStatus` and the layout tests; no test asserts the skip log.

Step 2 corrections to the Issue's wording: see above (the silent case is not silent; the `url` field is already unobservable). Dropping the parse therefore costs one existing signal: an unreadable crawl artifact that still has a valid active generation is no longer reported with an ERROR on every skip run. The chunks of that generation remain valid and ingestible, and the artifact is read (and reported) whenever the stage needs it (`--force`, no active generation). The trade-off is recorded as UNK-01 and taken as recommended; keeping the parse is the alternative.

## Problem
- A full read and validation of every unchanged source on every run, for a log field that does not reach the log file.
- The skip record identifies nothing useful: no stem, no generation.

## Reason for Change
- The skip branch is the steady-state hot path of the chunk stage.
- Reporting the active generation id makes the skip line and the "already active" line of the write path speak about the same identifier.

## Implementation Intent
Tests first (a skip test that currently passes only because the parse succeeds is not needed; the new tests assert the final behavior and are written together with the change in Phase 2, after a Phase 1 baseline test of the existing classification). Then: rename `_generation_is_active` to `_active_generation_id` returning the generation id or `None`, use it on the skip branch with a message that carries the stem and the generation id, delete the `_read_source_data` call there, and adapt the write path's condition.

## Requirements
- `REQ-001`: The skip branch performs no source-file read and builds no `ChunkDocument`; `process_file` still returns 0 for it and `run_all` still classifies it as `skipped`; `force=True` behavior is unchanged.
- `REQ-002`: `_generation_is_active` becomes `_active_generation_id(stem) -> str | None` (the validated active generation id, or `None` when the pointer is absent or the generation does not validate; the existing WARNING for an invalid generation stays); `_write_chunk_files` keeps its condition (`read_pointer(...) == generation_id` and the id is active).
- `REQ-003`: The skip record is an `INFO` record whose message text names the stem and the generation id (format arguments, so the JSON log line carries them); no `url` extra is attached.
- `REQ-004`: Tests: (a) a re-run with `force=False` over a source with an active valid generation emits exactly one skip record naming the stem and the generation id and performs no read of the source (the crawl reader is patched to raise on the second run); (b) an active-generation source whose crawl file has become invalid JSON is still classified `skipped` and the run does not fail; (c) the existing classification tests pass unmodified.
- `REQ-005`: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states what a skip identifies (source stem and active generation) and that the skip decision does not read the source file; intent-level wording.
- `REQ-006`: Mutation check recorded as evidence: restoring the `_read_source_data` call on the skip branch fails (a); returning `True` instead of the id fails the record assertion.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Skip branch; helper rename and result type; write-path condition | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | Verified: the skip branch parses the source for a log field; `_read_source_data` already logs an ERROR on failure; the helper has two callers and returns `bool`; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Skip record and no-read tests | REQ-004, REQ-006; AC-3 | Verified: `_CaptureHandler` exists; no test asserts the skip record (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | One sentence on what the skip identifies | REQ-005; AC-4 | Verified: the skip rule is stated without the record content (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/21_rag/rag_05_03-logging.md` | Documents the formatter limitation and the discard-record contract; read back, no edit | REQ-003 |
| `scripts/rag/ingestion/pipeline_utils.py` | `read_pointer` and `validate_generation`; unchanged | REQ-002 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "_read_source_data" scripts/rag/ingestion/chunk_splitter.py` shows no call on the skip branch; test (a) passes with the crawl reader patched to raise.
- `AC-2` (REQ-002): `rg -n "_generation_is_active" scripts tests` finds nothing; mypy accepts both call sites.
- `AC-3` (REQ-003, REQ-004, REQ-006): the skip record names the stem and generation id; (b) passes; `TestRunAllAndMainExitStatus` and the layout tests pass unmodified; the mutations fail.
- `AC-4` (REQ-005): the doc sentence reads back at intent level.
- `AC-5` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-004`: `TestSkipPath` in `tests/rag/ingestion/test_chunk_splitter.py` using `_CaptureHandler`: (a) first run writes a generation, second run with `force=False` and `read_crawl_json` patched to raise emits one skip record with the stem and the generation id in its message and no ERROR record; (b) a corrupted source with an active generation is `skipped` in `run_all` and no exception escapes.
- Phase 1 baseline: the existing classification tests are run unchanged before the edit.
- Kept unmodified: `TestRunAllAndMainExitStatus`, `TestGenerationScopedLayout`.
- Mutation checks recorded as evidence: restore the read on the skip branch; return `True` from the helper.
- Coverage: the changed lines are covered.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: the skip rule states that the decision uses only the pointer and the generation validation (no source read) and that the skip record names the source stem and the active generation.
- `docs/21_rag/rag_05_03-logging.md`: no change (no field contract is added).

## Assumptions
- No log consumer depends on the skip record's `url` (none found, and the field never reached the JSON line).
- Losing the per-run ERROR for an unreadable artifact with a valid active generation is acceptable (UNK-01); the chunks stay valid and the artifact is reported when the stage reads it.
- Step 8b overlap judgments: the chunkrev007 Plan edits the digest statements of the same function (sequenced by the structured dependency); the chunkrev001, 005 and 006 Plans edit other functions of `chunk_splitter.py`; `rag_02_03` and `test_chunk_splitter.py` are edited by other chunk Plans at other places: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is dropping the parse (and with it the per-run ERROR for an unreadable artifact with an active generation) acceptable? | The Issue's premise that the case is silent is false; no document states the intended reporting | Recommendation recorded and taken: drop the parse; the alternative is to keep it and log explicitly (keeps the cost) | False |
| UNK-02 | Should an unreadable artifact with an active generation count as `failed` instead of `skipped` (it changes the exit status)? | Not decided | Left unchanged; owner question | False |
| UNK-03 | Should a missing source file be classified separately from `skipped`? | Not decided | Left unchanged; owner question | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: skip branch and helper | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: new test class | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: one sentence | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (three rows); the four analyses ran: no new import edge; the helper's two callers are in one module; the skip record has no consumer; operationally the stage reads fewer files per unchanged source.
- Predictable fallout checks: `radon` for `process_file` falls; `vulture` none; module size roughly unchanged.
- Release units: none.

## Implementation steps
1. **Phase 1: Baseline**
   - [ ] Run `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` and record the classification tests green (REQ-004).
2. **Phase 2: Tests and skip branch**
   - [ ] Add `TestSkipPath` to `tests/rag/ingestion/test_chunk_splitter.py`; rename and retype the helper in `scripts/rag/ingestion/chunk_splitter.py`, rewrite the skip branch and the write-path condition; run the tests and both mutations (REQ-001, REQ-002, REQ-003, REQ-004, REQ-006).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; run the docs gates (REQ-005).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Skip path | Unit and file-based | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green; mutations fail |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: an operator relied on the per-run ERROR for corrupted artifacts → **Mitigation**: recorded as UNK-01; the artifact is still reported when read; the alternative is named.
- **Risk**: the helper rename misses a caller → **Mitigation**: `rg` and mypy; two callers only.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Baseline | Pending | — | — | |
| 2 | Tests and skip branch | Completed | — | 20261219-093932 |  |
| 3 | Documentation | Completed | — | 20261219-093932 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-230741_01_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-230741_03_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004508_chunkrev008_skip-path-reparse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185925
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the source read from the skip branch; keep semantics) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Required Changes (surface the generation id from the active-generation check) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (skip record names stem and generation); message-text carrier derived from the formatter limitation | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations (captured-log test; unreadable-source test reinterpreted because the unreadable case is already logged by the reader) | `tests/rag/ingestion/test_chunk_splitter.py` | 2 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-006 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 2 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-4 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-230741 -->

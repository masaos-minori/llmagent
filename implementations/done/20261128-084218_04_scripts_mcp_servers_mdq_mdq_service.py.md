## Goal

Make the MDQ read paths report their consistency state as structured metadata, keep the display wording separate from that state, and give `get_chunk` a text-plus-metadata return (`REQ-003` machine-readable read consistency, `REQ-004` `get_chunk` metadata).

## Scope
**Release unit**: N/A: not part of a release unit

- `search_docs()` (148-155) and `grep_docs()` (442-488) fill the consistency fields in the metadata they already return; the Step 3 citations 141-144 and 409-418 are drift.
- `get_chunk()` (157), `outline()` (191-244), and `stats()` (378-410) change from a `str` return to the text-plus-metadata pair; the Step 3 citations 146, 205-234, 330-351 are drift.
- The warning text (154) and `stale_warning` (227, 242-243) stay as display output only; the citations 143, 216, 231-232 are drift.
- `index_paths()` (294) and `refresh_index()` (314) advance the generation counter when a run completes; `index_paths()` also fills the consistency fields in the metadata it already returns.

## Assumptions

- `refresh_in_progress` comes from `self._is_indexing` (108 at HEAD, set at 305 and 325, cleared at 312 and 334; citations 100, 288, 298, 293, 305 are drift); it is the existing source, not a new flag.
- The consistency fields are declared `NotRequired` on the shared `ConsistencyMetadata` base that the shapes inherit (owner decision, 2026-11-29). Required fields would make the shape-level constructors in `scripts/mcp_servers/mdq/search.py` (143, 187, 195), `db_grep.py` (174), and `indexer.py` (311) mypy findings, and those three files are not rows of the Plan's frozen target table, so the fill stays in this row's target file and the shapes state the fields as optional at their own construction sites while the service always writes them. Recorded as a Step 3b finding; `plans/done/20261127-184702_mdqmcp008_mdq-schema-scope-consistency.md` is archived and cannot be amended, so this is recorded here and in the Final Report.
- `index_generation` is a service-level counter incremented when a refresh completes, per the plan default in the Plan's UNK-05; nothing persisted carries a generation (`index_state` holds `mtime:<path>` keys only and `stats()` no longer reads them (its docstring, line 380-386 at HEAD; citation 355 is drift, says the raw dict is not part of the response)), so a read after a restart reports the unknown case with a nullable field rather than an invented value. A read during a run reports the generation the read is looking at (the last completed one), and the write path reports the generation its own run produced, because the counter is advanced at completion before the metadata is returned.
- The `get_chunk` truncation fields are the persisted columns owned by the mdqmcp004 plan and the read-time cap that was applied; this row reads them, it does not define or extend them. The per-file status and reason vocabulary owned by the mdqmcp003 plan is consumed unchanged.
- Because three read methods change return shape, the handler unpacking in `scripts/mcp_servers/mdq/mdq_server.py` must cover `outline` and `stats` as well as `get_chunk` (row 03), and the tests that treat the returned value as text must read the pair instead: rows 08, 09, and the two rows added by the Plan's 2026-11-28 fallout amendment (`tests/mcp_servers/mdq/test_mdq_stale_detection.py`, `tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py`).
- `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:136,149,158` and `tests/mcp_servers/mdq/test_mdq_path_jail.py:171` call these methods only inside exception assertions, so the shape change does not affect them; they are verification dependencies, not targets.

## Design decisions

- Return the metadata as the second element of the pair, the pattern `search_docs()` and `grep_docs()` already use, rather than encoding the state into the returned text; that is what keeps `AC-5` true — a wording change cannot change the state.
- Keep `stale_warning` and the refresh warning as display text for the human-facing output, with the metadata as the authoritative state, so `docs/22_mcp/mcp_04_04_mdq.md:129` remains accurate once row 14 restates it.

## Alternatives considered

- Keep `str` returns and read the state through a separate accessor on the service: rejected, the audit detail and the dispatch result need the state per call, and an accessor would reintroduce a second source for the same fact.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_service.py`

### Procedure
1. Add `refresh_in_progress` and `index_generation` to the metadata each read path returns.
2. Change `get_chunk()`, `outline()`, and `stats()` to return the text plus the metadata built from the consistency state.
3. Increment the generation counter when a refresh completes (inside the existing `_is_indexing` block), and report it as nullable when no refresh has completed in this process.
4. Leave the warning strings appended to the display text as they are.

### Method

- The metadata shapes are the `TypedDict` declarations from row 01 (`SearchDocsMetadata`, `OutlineMetadata` (new), `StatsMetadata` (new), `GetChunkMetadata` (new), `GrepDocsMetadata`, `IndexPathsMetadata`); this row only fills them. Row 01's shapes now inherit the `ConsistencyMetadata` base, so the two fields are written once per call through one service helper (`_read_consistency()` plus `_with_consistency()`, which needs a `cast` because the merge is a plain dict at static typing) rather than being repeated in each read path.
- `refresh_index()` returns `RefreshSummary` from `scripts/mcp_servers/mdq/index_counters.py`, which is not one of the shapes row 01 declares, so this row does not add the consistency fields to it; the generation that run produced is reported by the reads that follow it. `PlannedOutcomeMetadata` carries no consistency fields either, so a preview call is not filled.
- `stats()` has no metadata path: at the evidence revision it built a display dict from raw
  `index_state` rows; at current HEAD that dict is gone, so the new metadata carries only the
  consistency fields.
- `get_chunk()` reports `truncated`, `truncation_char_count`, `char_count` plus the consistency fields; the read-time cap is the effective value of `max_chars_per_chunk` after the `MdqConfig` bounds.

### Details

- The consistency state is written before the display text is assembled, so the state does not depend on whether a warning string was appended.
- `outline()`'s `stale_warning` remains a display-only field on the returned text; the state that describes is carried by `refresh_in_progress`.

## Compatibility considerations

- Test files that treat the returned value as text must be updated: rows 08, 09, 16, 17. `tests/mcp_servers/mdq/test_mdq_service.py:796,863,872,880,941,1115,1145` are the lines in those rows where the returned value is read as text, and `test_mdq_get_chunk_behavior.py:72` asserts the truncation marker in that text. Verified at HEAD: the citations are line numbers for the assertions themselves, and `941` is drift for 952, `1145` for 1155-1158; the list is also incomplete — `test_mdq_service.py:913` (stats), `1055-1058` (chunk id passthrough), and `1126-1128` (outline truncation) read the returned value as text as well, and are the failures this row produced before those rows land.
- The service restart is required at deploy time (`skills/deploy/SKILL.md`), per the Plan's Affected areas row.

## Security considerations

- No new trust boundary: the metadata reports internal counters already visible through `/health`; path authorization in the read paths is unchanged.

## Rollback considerations

- N/A: revert the commit; no persisted state is written by this row.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_read_consistency_metadata.py tests/mcp_servers/mdq/test_mdq_index_serialization.py`
- `uv run pytest tests/mcp_servers/mdq/test_mdq_service.py tests/mcp_servers/mdq/test_mdq_stale_detection.py tests/mcp_servers/mdq/test_mdq_outline_stale_helper.py`
- `uv run ruff check scripts/mcp_servers/mdq/mdq_service.py && uv run mypy scripts/mcp_servers/mdq/mdq_service.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Every read result produced during a refresh carries `refresh_in_progress` and `index_generation` (`AC-4`).
- `get_chunk` reports its truncation state in metadata, and `stats`/`outline` do so without depending on formatter wording (`AC-4`, `AC-5`).

## Out of Scope

- The metadata shapes themselves (`scripts/mcp_servers/mdq/mdq_models.py`, row 01).
- The handler and audit-detail read path (`scripts/mcp_servers/mdq/mdq_server.py`, row 03).
- Generation persistence (Plan UNK-05) and atomic generation switching (mdqmcp005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-201320 | 20261129-201554 | Plan Phase 4 Consistency fields written through one service helper (_read_consistency/_with_consistency, cast documented); get_chunk/outline/stats return the text-plus-metadata pair; generation counter advanced at a completed run and null before the first. Shapes moved to a NotRequired ConsistencyMetadata base in mdq_models_audit.py per owner decision 2026-11-29, which resolves the 7 typeddict-item findings without editing the three non-target construction sites. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Assertions live in rows 08, 09, 13, 16, 17 Assertions belong to rows 08, 09, 13, 16, 17. Per-cycle Step 5 test gate is N/A in Batch mode (plan batch). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-201554 | 20261130-073844 | ruff format --check, ruff check, mypy, bandit, check_module_size, check_docstrings, run_validation_gates, lint-imports all pass for mdq_service.py and mdq_models_audit.py. mypy on search.py/db_grep.py/indexer.py/mdq_server.py: no issues (the 7 typeddict-item findings are resolved). Targeted run test_mdq_exception_handlers + test_mdq_error_taxonomy + test_mdq_path_jail + test_mdq_exception_audit: 50 passed (row 03's red case cleared). Targeted run test_mdq_service + test_mdq_get_chunk_behavior + test_mdq_stale_detection + test_mdq_outline_stale_helper + test_mdq_index_serialization + test_search: 107 passed, 16 failed — every failure reads the returned value as text or asserts with_neighbors, owned by rows 08, 09, 16, 17. End-of-batch run: full suite 16764 passed, 4 skipped, no failures (224s); diff-cover 94% against master, above the 90 gate. Uncovered diff lines: scripts/mcp_servers/mdq/mdq_server.py 231-232,236,266-267 (validation-error branch, outline handler body), recorded in the Final Report. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Row 14 states the read consistency state Docs edit is row 14's target; no docs/ or tools/ file changed by this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-003 (read consistency state in structured metadata), REQ-004 (`get_chunk` text plus metadata)
- **Source issue**: `issues/20261119-142130_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-184702_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-084218
- **Related target files**: `scripts/mcp_servers/mdq/mdq_service.py`
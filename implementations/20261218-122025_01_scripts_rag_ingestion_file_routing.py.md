## Goal

Make `scripts/rag/ingestion/file_routing.py` read the routing journal at most once per run: a per-run moved-set cache with `begin_run` (new), a boolean result from `append_journal_entry`, and one damage warning per journal load (REQ-001 to REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; anchors hold: `route()` at `:112` with `journal_path = self._journal_path()` at `:125` and `already_moved = self._journal_moved_sources(journal_path)` at `:126` (the set is consulted before each move); `_journal_moved_sources` at `:245-259` — whole-file `journal_path.read_bytes()` at `:248`, read `OSError` returns the empty set at `:249-250`, unparsable lines hit a silent `continue` at `:255-257`, the `moved` match is at `:258`; `append_journal_entry` at `:86-100` — the `journal_path.open("ab")` write at `:93-94`, the `except OSError` WARNING at `:95-100`, no return value today; `_record_attempt` at `:261-265` is its only call site (`append_journal_entry(journal_path, _journal_entry(result))` at `:265`); `FileRouter` has no per-run state today. File is 11584 B; `radon` confirms `route` C (14).
- Read cost today: `FileRouter` is built once per `RagIngester` (`scripts/rag/ingestion/ingester.py:185`) and `route()` is called from four sites (`:399`, `:447`, `:523`, `:531`), so a run with `G` groups reads the whole journal about `2G + 1` times (plan Background, re-confirmed).
- Landing order (plan Dependencies): after the ingestrev009 batch `20261218-121230` — its seq 01 rewrites the `route()` sidecar block and the builder name this file also carries — and after the ingestrev008 batch `20261218-120233` and ingestrev001 batch `20261218-101924` (builder statements this procedure does not touch). Re-anchor by statement text; the statements named above are the ones the 009 batch leaves in place.

## Design decisions
- `begin_run` (new) is a public `FileRouter` method that drops the cached moved set, so the next `route()` re-reads the file (REQ-001; plan UNK-04 taken: explicit per-run boundary; a direct `ingest_url_group` caller keeps one lazy load per router).
- The `route()` load statement at `:126` becomes cache-aware: load on first use in the run, reuse later (REQ-001). Routing decisions are unchanged — same already-moved skip, same conflict rule, one journal line per attempt including repeated conflicts (REQ-004).
- The cache is extended only after a successful append: `append_journal_entry` returns `True` after its write and `False` after its existing WARNING for an `OSError` (REQ-002; non-fatal behavior unchanged), and `_record_attempt` — the only call site, always reached after `route()` loaded the set — adds the source to the cached set only when the appended entry's status is `moved` and the append succeeded (REQ-001). A failed append adds nothing, matching today's re-read behavior (plan Background correction).
- `_journal_moved_sources` counts unparsable lines and logs exactly one `WARNING` for that load naming the journal path and the count, then proceeds with the parsed lines (REQ-003); a read `OSError` keeps returning the empty set with no new warning (REQ-003, plan Design error handling).
- The reader keeps reading only `status` and `source`, so the sidecar-error key the ingestrev009 Plan adds is tolerated (plan Assumptions).

## Alternatives considered
- Option A (prune entries whose source no longer exists) and Option C (filesystem check instead of the journal): rejected in the plan — both can change the outcome for a source path that reappears in `chunk/` (UNK-02 left open).
- Automated retention or a numeric cap: out of scope; SHARED-006 gates numeric defaults (plan governance reference row).

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- Plan Phase 2, after seq 03's tests are recorded failing against the current code: add the per-run moved-set state and `begin_run` (new) to `FileRouter`; make the `:126` load cache-aware; change `append_journal_entry` to return `bool` with the same WARNING on failure; extend the cache in `_record_attempt` on a successful `moved` append; add the once-per-load damage count and WARNING to `_journal_moved_sources`.
- Do not touch the sidecar write path, the `RoutingResult` shape or the builder (owned by the ingestrev009 batch); do not change the journal entry schema or `run_id` (Out-of-Scope).

### Method
- Plan Phase 2 together with seq 02 and seq 03: run `uv run pytest tests/rag/ingestion/test_file_routing.py -q` green, then `uv run pytest tests/rag/ingestion -q`, then the three mutation checks (REQ-006, recorded evidence): removing the `already_moved` skip must fail an existing `test_ingestion_summary.py` test; skipping the cache refresh after an append must fail seq 03's test (a); making `begin_run` (new) a no-op must fail seq 03's test (b). Revert each mutation after recording it.

### Details
- `_record_attempt` runs after the load in every path that reaches it (the `continue` at the already-moved skip bypasses it), so the cached set is never `None` there; the exact state layout is the implementer's choice as long as REQ-001's observable behavior holds (AC-1).

## Compatibility considerations
- `tests/rag/ingestion/test_ingestion_summary.py` and `tests/rag/ingestion/test_ingester.py` pass unmodified — decisions are unchanged (AC-4).
- The journal write failure still only warns (plan UNK-05 unchanged); `exit_code()` and the run summary are untouched (owned by no row of this batch).
- The new return type of `append_journal_entry` is consumed only by `_record_attempt` (plan Design consumer scan).

## Security considerations
N/A: in-memory cache of already-recorded paths; no new file surface.

## Rollback considerations
N/A: revert the commit (seq 02's call and seq 03's tests revert with it).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | unit with tmp_path and counting wrappers (seq 03) | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Green; one read per run, reset honored, one warning per load (AC-1 to AC-3) |
| Routing decisions | existing journal, conflict and retry tests | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py -q` | Green, unmodified (AC-4) |
| Mutation evidence | plan REQ-006 | apply each named mutation, run, revert | Each witnessed failing; recorded (AC-4) |
| Readback | single read site | `rg -n "read_bytes" scripts/rag/ingestion/file_routing.py` | One read site, inside the loader (plan Validation plan) |
| Complexity | radon | `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` | `route` not above C (14) (plan Predictable fallout) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py` | Green (AC-6) |

## Completion criteria
- One journal read per run with appended entries honored, `begin_run` (new) forcing a re-read, `append_journal_entry` reporting its outcome, exactly one damage WARNING per load, and every existing routing test green unmodified (REQ-001 to REQ-004, AC-1 to AC-4).

## Out of Scope
- `ingest_all`'s `begin_run` (new) call (seq 02); the new tests (seq 03); the docs (seq 04/05); retention automation, numeric defaults, journal schema, `run_id`, the sidecar write path and the `RoutingResult` shape (ingestrev009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | N/A: test owner is seq 03 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 04/05 |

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
- **Requirement ID**: `REQ-001` (once-per-run load, `begin_run` (new)); `REQ-002` (append result); `REQ-003` (one damage warning per load); `REQ-004` (decisions unchanged)
- **Source issue**: issues/20261214-215054_ingestrev010_moved-source-journal-growth.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181003_ingestrev010_moved-source-journal-growth.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122025
- **Related target files**: `scripts/rag/ingestion/file_routing.py`

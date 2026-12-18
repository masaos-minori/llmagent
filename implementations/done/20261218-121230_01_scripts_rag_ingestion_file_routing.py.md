## Goal

Make `scripts/rag/ingestion/file_routing.py` honest and observable: one module-level `import shutil`, the builder renamed to `build_error_metadata` (new), the sidecar write extracted into `_write_error_sidecar` (new), and a write failure carried in `RoutingResult.sidecar_error` (new) and the journal (REQ-001 to REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `0ae160159` plus the open 114349 changes: superseded — the file is no longer unchanged since the evidence revision `632771286`; the ingestrev001 batch `20261218-101924` (seq 03: the `read_chunk` constructor seam) and the ingestrev008 batch `2d6b55bc6` (builder guard removal) landed before this procedure, so every line cite is re-anchored. Current anchors: module docstring claims at `:8-9`; `RoutingStatus` (four values) at `:49-55`; frozen `RoutingResult` at `:58-65` with trailing default `failure_reason` at `:65`; `_journal_entry` at `:76-85` (run_id, timestamp, source, destination, status, failure_reason); class docstring "writes error metadata" at `:107`; `route()` docstring "a .error.json sidecar always written for each failed file" at `:127`; function-level `import shutil` at `:155` and `:227`; the sidecar block at `:200-211` — self.write_error_metadata(path, reason) at `:200`, dead guard `if error_metadata is not None:` at `:201`, `error_path.write_bytes(orjson.dumps(error_metadata))` at `:204`, the `except OSError` WARNING at `:205-211`; builder def write_error_metadata at `:280`; `_journal_moved_sources` at `:257-271` reads only `status` and `source`; file is 11802 B; radon at HEAD: `route` C (13), builder below the B band (generation-time values `route` C (14) and builder B (7) reflect the pre-008 shape).
- All 8 `RoutingResult` constructions (`:144`, `:150`, `:179`, `:190`, `:197`, `:220`, `:241`, `:247`) are positional and inside this file; a new last field with a default keeps every one valid (plan Risks, first bullet).
- `exit_code()` (`scripts/rag/ingestion/ingester.py:145-151`) and the `routing_failures` sum (`:574-578`, counting only `FAILED` and `DB_COMMITTED_ROUTING_PENDING`) stay untouched: the failure is reported, not escalated (plan UNK-01 recommendation taken: visible and non-fatal; a new status or exit-code change needs explicit owner approval).
- Landing order (plan Dependencies): satisfied at HEAD — the ingestrev001 batch `20261218-101924` (commit `c16f60dca`: the builder's read statement and the `FileRouter` constructor) and the ingestrev008 batch `20261218-120233` (commit `2d6b55bc6`: guard deletion inside the builder) already landed; this batch lands before the ingestrev010 batch `20261218-122025`, which edits the same `route()` loop for journal growth. The builder body is the trimmed shape 008 left.

## Design decisions
- Rename write_error_metadata to `build_error_metadata` (new) and fix its docstring: it returns the sidecar dictionary and performs no write; both dictionaries keep their keys, values and rules exactly (REQ-002; UNK-03 taken: the builder stays public — tests and the 001 wiring call it from outside the class; no compatibility alias).
- `_write_error_sidecar` (new), private: takes the path, the failed dir and the metadata dict; builds `failed/{stem}.error.json`, writes it with `write_bytes(orjson.dumps(...))`, logs the existing WARNING on `OSError` and returns `str(error)`; returns `None` on success (REQ-003). The `orjson.dumps` call stays inside the guarded write (a serialization `TypeError` is not an `OSError`; unchanged today, and the extraction keeps the same try body).
- `sidecar_error: str | None = None` as the last `RoutingResult` field (REQ-004); `route()` passes the value from `_write_error_sidecar` (new) into the failed-file attempt's result whatever its status is (`MOVED` at `:247`, `SKIPPED_CONFLICT` at `:220`, `FAILED` at `:241`) — the sidecar block runs before the conflict/status branches of the failed path, so one value feeds all three. The journal-dedup `MOVED` construction (re-verified at `:197`) is before the sidecar block, so it never carries a sidecar_error value beyond the default.
- `_journal_entry` adds `"sidecar_error": result.sidecar_error` only when the field is set (REQ-004); the existing six keys are unchanged, and the additive key is invisible to `_journal_moved_sources` (it reads `status`/`source`) and to `test_ingestion_summary.py` (plan Assumptions).
- Delete the `if error_metadata is not None:` guard at `:189` (the builder always returns a dict); delete both function-level `import shutil` statements and add one at module level (REQ-001; UNK-04 taken: nothing deliberate about the function-level imports; `route()` calls `shutil.move` through the module attribute, so the global `"shutil.move"` patches in `tests/rag/ingestion/test_ingestion_summary.py` keep working).
- Docstrings (REQ-005): module — the sidecar is written for failed chunks when the destination is writable and a write failure is reported through the routing result and the journal; class — routes chunk files (no "writes error metadata" claim); `route()` — a sidecar is attempted for each failed file, with the result field naming the outcome (no "always written").

## Alternatives considered
- A new `RoutingStatus` value or an `exit_code()` change for a missing sidecar: not taken (UNK-01) — both change published vocabulary and need explicit approval; the plan chose the observable-but-non-fatal channel.
- A summary counter for sidecar failures: not now (UNK-02 taken) — it would extend `IngestionRunSummary` and invite the exit-code decision.
- Keeping the name write_error_metadata and moving the whole write into the builder: rejected — the builder's purity is the seam the ingestrev001 Plan feeds, and a method that both parses and writes re-couples what this split separates (plan UNK-03, Design).

## Implementation
### Target file
`scripts/rag/ingestion/file_routing.py`

### Procedure
- Phase 1 (plan step 1, first commit-sized step): move `import shutil` to module level and delete `:155` and `:227`; run the ingestion suite.
- Phase 3 (after seq 02's failing-write tests exist): rename the builder and update the call at `:200`; extract `_write_error_sidecar` (new) and replace the `:200-211` block with a call that captures its return; add the `sidecar_error` (new) field to `RoutingResult` and thread it into the failed-path constructions; add the conditional key to `_journal_entry`; correct the three docstrings. Re-anchor all line cites.

### Method
- Plan Phases 1 and 3; run `uv run pytest tests/rag/ingestion -q` after each phase and `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` after Phase 3 (`route` must not rise above C (14); the extraction and the deleted guard lower it).

### Details
- `route()` must still never raise on these failures: `_write_error_sidecar` (new) swallows `OSError` into its return text and the move continues (REQ-004, plan Design error handling).
- The WARNING text and its `extra` payload stay byte-identical inside the new method.

## Compatibility considerations
- `ingester.py` (`_record_routing`, `_build_summary`, `exit_code()`) needs no change (plan Reference Files row): statuses and counters are untouched (AC-5).
- `RoutingResult` is frozen; the new field is additive with a default, so keyword consumers are unaffected.

## Security considerations
N/A: observability addition; no new surface writes files the router already writes.

## Rollback considerations
N/A: revert the commit (seq 02/03 test call-site updates revert with it — the rename has no alias).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | unit with patched write (seq 02) | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Green; failing-write test passes (AC-3) |
| Routing, journal, exit code | existing summary tests | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py -q` | Green, assertions unmodified (AC-5) |
| Readback | import and rename | `rg -n "import shutil" scripts/rag/ingestion/file_routing.py`; `rg -n "write_error_metadata" scripts tests docs/21_rag` | One module-level import; no old name (AC-1, AC-2) |
| Complexity | radon | `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` | `route` not above C (14) (AC-7) |
| Gates | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- One module-level `import shutil`; the builder is `build_error_metadata` (new) with a no-write docstring; the write lives in `_write_error_sidecar` (new) and its `OSError` text surfaces in `sidecar_error` (new) on the failed-file result and, when set, in the journal; the dead guard is gone; the three docstrings match the behavior (AC-1 to AC-5).

## Out of Scope
- Status vocabulary and `exit_code()` (owner decision, UNK-01); a summary counter (UNK-02); the builder's payload parse (ingestrev001) and its unreachable guards (ingestrev008 batch); journal retention and the per-`route()` journal read (ingestrev010); `test_ingester.py`'s rename (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Implemented 20261218: module-level import shutil, build_error_metadata rename, _write_error_sidecar extraction, sidecar_error on RoutingResult and journal, dead guard deleted, docstrings fixed; radon route C(11); gates green |
| 2 | N/A: test owners are seq 02/03 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Implemented 20261218: module-level import shutil, build_error_metadata rename, _write_error_sidecar extraction, sidecar_error on RoutingResult and journal, dead guard deleted, docstrings fixed; radon route C(11); gates green |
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
- **Requirement ID**: `REQ-001` (module-level import); `REQ-002` (honest builder name); `REQ-003` (private reported write); `REQ-004` (`sidecar_error` (new) on result and journal); `REQ-005` (docstrings)
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180831_ingestrev009_error-metadata-write-observability.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121230
- **Related target files**: `scripts/rag/ingestion/file_routing.py`

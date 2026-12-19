## Goal

Wire the ingester `main()` to build the capacity collector and tracker from the resolved config, sample once at startup, and pass the tracker to `ingest_all`, with the dormancy docstrings updated (`REQ-009`, the RAG entry point supplies a tracker).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `main()` and the dormancy docstrings (`_capacity_refuses_write` at 212-224, `ingest_all` at 253-259) in `scripts/rag/ingestion/ingester.py`.
- Out of scope: the gate logic in `ingest_all`/`ingest_url_group` (already written, unchanged); the config files (row 2); the inverted contract tests (companions).

## Assumptions

- Overlap with the embedw001 plan is a sequencing dependency, not a conflict: embedw001 changes `ChunkFactory.prepare` call sites (`embed_workers`), this row changes `main()` capacity construction; sequential implementation (this Plan's Phase 4) keeps the two edits disjoint.

## Design decisions

- Decision D1 for a one-shot CLI process: sample once at startup (measure `rag`, record the level), no freshness loop — the run ends before staleness matters.
- Decision D2 filter: measure only `rag`; build the `DbConfig` from the resolved config the module already uses so `rag_db_path` is the measured path.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
1. In `main()` (`scripts/rag/ingestion/ingester.py:640`), after config resolution: build `CapacityThresholds` from the resolved capacity mapping (`scripts/rag/config_resolution.py` `resolve_capacity_values`, line 155, via `db.config.build_capacity_thresholds`), construct `CapacityCollector` with the resolved `DbConfig` and thresholds, `measure_store("rag", ...)` once, and record `worst_level`/`integrity_ok` into the collector's tracker.
2. Pass the tracker as `capacity=` to `ingester.ingest_all(args.force, capacity=<tracker>)`.
3. Update the two dormancy docstring passages — `scripts/rag/ingestion/ingester.py:212-224` and `scripts/rag/ingestion/ingester.py:253-259` ("the deployed entry point supplies no tracker", "main() passes no capacity") — to state the wired behavior; keep the refusal semantics text intact.

### Method
The startup sample makes the batch-entry refusal in `ingest_all` reachable: a store already at critical is refused before any group opens (the docstring semantics), so a fresh ingest starts guarded. Construction failures (unreadable config path) must fail `main()` as config errors do today, not silently skip the guard.

### Details
- Import contract: `rag → db` is allowed (Plan Design); the capacity vocabulary comes from `db.maintenance` / `db.config`, not `shared` directly (shared-is-leaf).
- The `--force` re-ingest path is refused by the same batch guard before any delete (existing `ingest_all` contract).

### Companion test files
- `tests/rag/ingestion/test_ingester_entry_capacity.py`
  - Procedure: Invert both pinned cases (lines 30-46 and 49-80) to pin the activated shape: `main()` supplies a tracker to `ingest_all`, and `_process_url_groups` forwards it to `ingest_url_group`; keep the tests as contract pins, not deletions (`REQ-010`).
  - Validation: `uv run pytest tests/rag/ingestion/test_ingester_entry_capacity.py -q` passes against the wired `main()`.
- `tests/rag/ingestion/test_ingestion_summary.py`
  - Procedure: Update the `_main_exit_code` stand-in (docstring lines 8-11) so the `main()` stand-in accounts for the new collector construction (point the resolved config at the temp store, or isolate the construction the way the stand-in already isolates config and paths).
  - Validation: `uv run pytest tests/rag/ingestion/test_ingestion_summary.py -q` passes unchanged-semantics exit codes.

## Compatibility considerations

`tests/rag/ingestion/test_rag_ingester.py` (Plan Validation plan) re-runs unchanged: refusal semantics already existed for supplied trackers, so only entry-point supply changes. The store is currently 11 MB (Issue measurement), far below the warning pair, so no production run behavior changes at startup today.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Companion pytest set above, then `uv run pytest tests/rag/ingestion/test_rag_ingester.py -q` (Phase 4 gate).

## Completion criteria

- `main()` supplies a tracker whose level was recorded from the configured thresholds, the inverted pins pass (`AC-2` for `rag.sqlite`), and no docstring still states the entry point is unwired.

## Out of Scope

- `config/ingester.toml` values (row 2); `embed_workers` (embedw001 Plan); the integration entry-point case (row 26).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Wire `main()` per Procedure (`REQ-009`) | Completed | 2026-12-19 | 2026-12-19 | `_capacity_tracker` added: thresholds from `resolve_capacity_values` -> `build_capacity_thresholds`, one `measure_store("rag", ...)` sample, level recorded; `DbConfig` required fields carry the ingester's own store path (Decision D3 semantics: `measure_store` reads only its `db_path` argument, `collect()` never called). `main()` loads the config once and passes `capacity=` to `ingest_all`; `_process_url_groups` forwards it (REQ-009 wording) |
| 2 | Update the dormancy docstrings (`REQ-009`) | Completed | 2026-12-19 | 2026-12-19 | `_capacity_refuses_write` and `ingest_all` passages state the wired entry point; `ingest_url_group` and `_process_url_groups` passages updated for the forwarding |
| 3 | Update companion tests per Validation plan | Completed | 2026-12-19 | 2026-12-19 | `test_ingester_entry_capacity.py` inverted to pin supply + forwarding (real seeded store, tiny synthetic 0/0 pair forces `critical`); `_main_exit_code` stand-in patches `ConfigLoader` and `_capacity_tracker`; Compatibility claim adjusted: three pre-existing stub signatures gained a `capacity=None` parameter (`test_rag_ingester.py` x2, `test_ingester.py` x1) because `_process_url_groups` now forwards the kwarg |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/format/mypy clean on `ingester.py`; `tests/rag` 1216 passed; `tools/check_module_size.py --scripts-dir scripts` ALL OK (ingester.py under 32768 B) |
| 5 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | row 28 holds the docs text; `config/ingester.toml` dormancy comment block replaced with the activated wording (its capacity values are row 2's, already shipped) |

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
- **Requirement ID**: `REQ-009` (ingester entry point supplies the tracker)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester_entry_capacity.py`, `tests/rag/ingestion/test_ingestion_summary.py`

## Goal
- Close the only unbounded numeric RAG key: register `"sqlite_timeout": 1` in `RagConfigValidator._INT_MINIMUMS` in `scripts/shared/config_validator.py` and extend the comment above it so the documented rule names the newly bounded key while keeping `sqlite_busy_timeout_ms`'s documented `0` exception (REQ-003).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: the comment at `:30-32` reads "Minimum accepted value of each numeric RAG key (checked only when the key is present). Integers: retries, workers, top-k values and counts must be at least 1; the busy timeout may be 0. `rag_min_score` is a finite number that is not negative."; `_INT_MINIMUMS` spans `:33-42` with `"embed_retry": 1` and `"embed_workers": 1` at `:34-35`, `"mqe_n_queries": 1` at `:40`, and `"sqlite_busy_timeout_ms": 0` at `:41`; `_check_numeric_ranges` spans `:147-181` and its docstring states that integer keys "must be an ``int`` (a ``bool`` is rejected) at or above their minimum" and that "Absent keys are left alone because the defaults are in range". Matches the row's Repository Evidence.
- The map is consumed only by `_check_numeric_ranges` (`:151` docstring reference, `:156` iteration), so adding one entry needs no branch change: the message shape is `Configuration key 'sqlite_timeout' must be >= 1, got 0` (REQ-003).
- The typed path already enforces the same floor: `scripts/db/config.py:64-65` raises `sqlite_timeout must be >= 1, got {value}`; this row puts the same rule on the shared leaf so the dict shape, the object shape, and the MCP `load()` path are covered at once (Design decision 5).
- Baseline (REQ-001): `rg -n "_INT_MINIMUMS" scripts tests` returns 3 matches, all in `scripts/shared/config_validator.py` (`:33`, `:151`, `:156`) - the map is not mirrored by name in any test module; `tests/shared/test_config_validator.py:240` already passes `{"chunk_size": 100, "sqlite_timeout": 30}` and asserts zero errors, which stays green because 30 is above the new minimum.
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 2 - that Plan adds `"rrf_k": 1` to this same map in its phase 2 and adds its validator cases to `tests/shared/test_config_validator.py` in the same phase; it is Frozen and archived but its phases are unexecuted, so this entry is re-located by content and lands after that entry (Plan `Depends on` bullets, Step 8b).

## Design decisions
- One map entry, no new check: `resolve_rag_config` validates the raw layered dict before filtering (`scripts/rag/config_resolution.py:226`) and `RagPipelineConfig.load()` validates its TOML payload (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:120-127`), so the shared leaf is the single place that can cover all three config shapes (Design decision 5).
- `"sqlite_busy_timeout_ms": 0` stays unchanged: a zero busy timeout is a legitimate "do not wait" setting, while `sqlite_timeout = 0` reaches `sqlite3.connect(timeout=0)` (`scripts/db/helper.py:230` through the `db_path` branch at `:119-126`) (Design decision 5, Problem).
- `"embed_retry": 1` and `"embed_workers": 1` at `:34-35` stay even after seq 06-08 delete the DTO fields: the keys remain in `config/ingester.toml:53-54` and in any rag-section config this validator sees, and this is the only place that can reject a `0` or a string there; the Issue's "validates the keys for every process" wording is corrected by its verification finding 19 and that correction is recorded in documentation (seq 22), not in a code comment (Plan Assumptions).

## Alternatives considered
- Add a `sqlite_timeout` range check inside `scripts/rag/config_resolution.py`: rejected - a second implementation of one key's range is the pattern `issues/done/20260825_config_validators_duplicate_range_checks_issue.md` records against this repository (Plan Implementation Intent, Design decision 5).
- Delete the two embedding entries together with the DTO fields: rejected - they still guard ingestion-side and raw-config values (Plan Assumptions, verification finding 19).
- Put the floor in `SQLiteHelper.__init__`: rejected - it would run per connection rather than at startup, and it duplicates the typed-path rule (`scripts/db/config.py:64-65`).

## Implementation
### Target file
`scripts/shared/config_validator.py`

### Procedure
1. After the gated `piprev007` phase 2 lands, locate `_INT_MINIMUMS` by content (the map that ends with the busy-timeout entry) rather than by the recorded `:33-42` span, because that Plan's `"rrf_k": 1` entry shifts every following line (Plan Phase 3).
2. Add `"sqlite_timeout": 1` to the map in the numeric-connection position next to `"sqlite_busy_timeout_ms"`, keeping the existing entries and their order untouched (REQ-003).
3. Extend the comment above the map so it names `sqlite_timeout` among the keys that "must be at least 1" and keeps the `sqlite_busy_timeout_ms` "may be 0" exception and the `rag_min_score` sentence byte-identical (REQ-003).
4. Confirm `_check_numeric_ranges` (`:147-181` at HEAD) is byte-identical: no branch, message template, or docstring edit (REQ-003).
5. Run `uv run pytest tests/shared/test_config_validator.py -q` and `uv run pytest tests/rag -q`, then `uv run mypy scripts` (Plan Phase 3, Validation plan).

### Method
- One dictionary entry plus a comment clause; the behavior proof is the validator's existing branch producing one error naming the key for `0`, `-1`, `"30"`, and `True`, which seq 12 asserts case by case (AC-3).

### Details
- The entry is checked only when the key is present, so a config that never names `sqlite_timeout` is unaffected; the resolver's default constant (seq 04) satisfies the bound by construction (REQ-004).
- `bool` rejection needs no new code: `_check_numeric_ranges` already rejects `bool` for every `_INT_MINIMUMS` key, which is what AC-3's `{"sqlite_timeout": True}` case relies on (REQ-003).
- `docs/40_shared/shared_02_03_types_and_protocols-reference.md:21` names this validator as the rag-section rule owner without enumerating keys, so it does not become stale (Documentation Impact).

## Compatibility considerations
- The shared leaf is consumed by the agent process and by every MCP server that validates a rag section, so the new bound decides whether a shipped configuration file starts (Affected areas). All four shipped files state `30`, so no shipped configuration is rejected.
- `scripts/agent/production_config_validator.py:278-286` keeps its own process-specific checks and is not edited (Plan Scope Out-of-Scope).
- `tests/shared/test_config_validator.py:240` and `TestNumericRanges`' parametrized cases keep passing unedited; the mirror dict `TestNumericRanges.INT_MINIMUMS` at `:331-338` is a hand-maintained copy of this map whose completeness for `sqlite_timeout` is recorded as an open finding in seq 12 rather than widened into this row (Plan Scope Out-of-Scope, REQ-016 follow-ups).

## Security considerations
- Fail-fast input validation at startup rather than at query time: a hostile or mistyped `sqlite_timeout` of `0`, a negative value, a string, or a `bool` now aborts construction with the key named instead of producing a connection with `timeout=0` (AC-3, Reason for Change).
- No message leaks a value beyond the key name and the rejected value, matching the existing `_INT_MINIMUMS` message shape (REQ-003).

## Rollback considerations
- One entry and one comment clause revert independently of Commit 1 (`scripts/db/`), because the constants are not imported here; a revert leaves the rag-side constants working, but AC-3 and seq 12's six cases fail, so they revert in the same commit (Plan Implementation Intent, Commit 2).

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py -q` collects 81 to 87 and is green, with `0`, `-1`, `"30"`, and `True` each producing exactly one error naming `sqlite_timeout` and `1`, `30`, and `{}` producing none (REQ-011, AC-3, Validation plan).
- `RagConfigValidator().validate({"sqlite_timeout": 0})` reports exactly one error whose text contains `sqlite_timeout` and the shape `must be >= 1, got 0` (AC-3).
- `resolve_rag_config({..., "sqlite_timeout": 0})` raises `ValueError` naming the key through the resolver's raw-dict validation at `scripts/rag/config_resolution.py:221-229` (AC-3, seq 11).
- `uv run pytest tests/rag -q` and `uv run mypy scripts` stay green; `uv run python tools/check_module_size.py` reports this file under 32768 B (AC-8).

## Completion criteria
- `_INT_MINIMUMS` contains `"sqlite_timeout": 1`, the comment above it names the key and keeps the busy-timeout exception, `_check_numeric_ranges` is byte-identical, the six named validator cases pass, and no shipped configuration file is rejected (REQ-003; AC-3).

## Out of Scope
- The six validator cases themselves (seq 12) and the resolver-level cases (seq 11); the resolver default edits (seq 04); the two embedding entries at `:34-35`, which stay (Plan Assumptions); `scripts/db/config.py:64-65`'s typed floor (seq 01 boundary); the `TestNumericRanges.INT_MINIMUMS` mirror at `tests/shared/test_config_validator.py:331-338` (recorded as a follow-up); `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:51-53`'s "performs two checks" sentence (`piprev014`).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate `_INT_MINIMUMS` by content after the gated piprev007 entry lands, then add `"sqlite_timeout": 1` and extend the comment in the Commit 2 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-003, AC-3; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 2 - adds "rrf_k": 1 to this same map and shifts the recorded line spans ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |
| 2 | Confirm `_check_numeric_ranges` is byte-identical and no shipped `config/` file is rejected | Completed | 2026-12-16 | 2026-12-16 | REQ-003, AC-2, AC-3 ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |
| 3 | Run the validator suite plus the tests/rag regression set and mypy | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-8 ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/shared/config_validator.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 9bbbf3427: the gated piprev007 entry has landed - `_INT_MINIMUMS` now carries `"rrf_k": 1` and the comment already names "the RRF constant"; the map ends with `"sqlite_busy_timeout_ms": 0`. The recorded spans shifted exactly as the Procedure anticipated; edits are located by content. `_check_numeric_ranges` and its docstring are byte-identical to the record.
- No existing suite passes a `sqlite_timeout` below 1 through the real `RagConfigValidator`: the map is consumed only by `_check_numeric_ranges`, `RagConfigValidator` is used in production only by `rag.config_resolution` (MCP DTOs use `shared.config_utils.get_typed` in `rag_pipeline_models.py`, not this validator), and every shipped config and fixture value for the key is 30, 15, 9, or 5. Commit 2's entry therefore breaks nothing it does not intend to bound.

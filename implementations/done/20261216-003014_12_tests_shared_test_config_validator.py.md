## Goal
- Prove the new shared-leaf rule independently of the rag resolver: add six named flat-dict cases for the `sqlite_timeout` bound to `TestRagConfigValidator` in `tests/shared/test_config_validator.py`, matching the shape the existing numeric cases use (REQ-011).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: `class TestRagConfigValidator:` is at `:7` with `setup_method` creating `RagConfigValidator()` and cases calling `self.validator.validate({...})` directly on flat dicts (`:11-170`); `TestCapacityBlockRule.test_mapping_without_capacity_keys_reports_nothing` at `:239-241` passes `{"chunk_size": 100, "sqlite_timeout": 30}` and asserts `result.ok is True` and zero errors, which stays green because 30 is above the new minimum; `TestNumericRanges` spans `:320-371` with a hand-maintained mirror `INT_MINIMUMS` dict at `:323-332` that ends with `"sqlite_busy_timeout_ms": 0` at `:331` and no `sqlite_timeout` entry, driving three parametrized cases; the module collects 81 cases. Matches the row's Repository Evidence.
- The existing `sqlite_busy_timeout_ms` coverage is parametrized through that mirror rather than named in `TestRagConfigValidator`, so "the shape the existing `sqlite_busy_timeout_ms` cases use" means a flat dict plus `result.ok` and `result.errors` assertions, not a shared parametrization (REQ-011, row Repository Evidence).
- Baselines recorded before any edit (REQ-001): collected count 81; `rg -n "_INT_MINIMUMS" scripts tests` returns 3 matches, all in `scripts/shared/config_validator.py`, so the mirror at `:323-332` is a hand-written copy with no automated parity check - the open finding the Plan records for REQ-016 (Plan Assumptions).
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 2 - that Plan appends six named `rrf_k` cases to this same class, so the insertion point and the recorded collected count (81) shift after it lands (Plan `Depends on` bullets, Step 8b).

## Design decisions
- The six cases are named methods in `TestRagConfigValidator` rather than a new entry in the `TestNumericRanges.INT_MINIMUMS` mirror: REQ-011 names them, the Plan's collected-count arithmetic (81 to 87) counts exactly six cases, and widening the mirror would add a variable number of parametrized cases and silently couple this row to a dict the Plan does not edit (REQ-011).
- Each rejected case asserts exactly one error naming `sqlite_timeout` (`len(result.errors) == 1` plus the message substring), which is the shape the `_INT_MINIMUMS` branch produces and the shape AC-3 states (REQ-011, AC-3).
- `test_sqlite_timeout_absent_is_not_checked` (new) asserts a passing empty mapping, because `_check_numeric_ranges` documents that absent keys are left alone and the resolver's default satisfies the bound by construction (REQ-011, AC-3).

## Alternatives considered
- Add `"sqlite_timeout": 1` to the `TestNumericRanges.INT_MINIMUMS` mirror instead: rejected - it changes three parametrized cases' parametrization, breaks the Plan's frozen count arithmetic, and blurs the row's scope; the mirror's incompleteness is recorded as a REQ-016 follow-up instead (REQ-011, seq 03 Compatibility considerations).
- Parametrize the six cases into two: rejected - REQ-011 names six methods, and the `0`, `-1`, `"30"`, `True`, `1`, and absent cases each pin a distinct branch outcome (REQ-011).
- Assert only that validation fails: rejected - AC-3 requires the key to be named, which is the operator-facing part of the rule (AC-3).

## Implementation
### Target file
`tests/shared/test_config_validator.py`

### Procedure
1. After the gated piprev007 phase 2 cases land, locate the end of `TestRagConfigValidator`'s case block by content and append the six new methods there, in the class that already calls `validate()` on flat dicts (Plan Phase 3).
2. Add `test_sqlite_timeout_below_minimum_rejected` (new) for `{"sqlite_timeout": 0}` and `test_sqlite_timeout_negative_rejected` (new) for `{"sqlite_timeout": -1}`: each asserts `result.ok is False`, exactly one error, and that the error text contains `sqlite_timeout` (REQ-011, AC-3).
3. Add `test_sqlite_timeout_non_int_rejected` (new) for `{"sqlite_timeout": "30"}` and `test_sqlite_timeout_bool_rejected` (new) for `{"sqlite_timeout": True}`: same assertion shape, relying on the existing `bool` rejection in `_check_numeric_ranges` (REQ-011, AC-3).
4. Add `test_sqlite_timeout_boundary_accepted` (new) for `{"sqlite_timeout": 1}` asserting `result.ok is True`, and `test_sqlite_timeout_absent_is_not_checked` (new) for `{}` asserting `result.ok is True` and zero errors (REQ-011, AC-3).
5. Leave `TestNumericRanges` and its `INT_MINIMUMS` mirror (`:323-332`) byte-identical, and leave `TestCapacityBlockRule.test_mapping_without_capacity_keys_reports_nothing` (`:239-241`) byte-identical (REQ-011 boundary).
6. Run `uv run pytest tests/shared/test_config_validator.py -q` and confirm the collected count moves 81 to 87 with zero deletions (Plan Phase 3, Validation plan).

### Method
- Six flat-dict `validate()` calls with `result.ok`, `len(result.errors)`, and message-substring assertions, in the module's existing class shape.

### Details
- The cases call the real `RagConfigValidator`, so they pass only after seq 03 registers `"sqlite_timeout": 1`; the six cases and the map entry land in the same Commit 2 (REQ-003, REQ-011).
- The `bool` case needs no new source behavior: `_check_numeric_ranges` already rejects `bool` for every `_INT_MINIMUMS` key, so this case pins that rule for the newly registered key (REQ-003, REQ-011).
- Keep the message assertions substring-level (`"sqlite_timeout" in error`), not exact-text, so the gated piprev007 comment edits and any message-template wording stay decoupled (REQ-011, AC-3).

## Compatibility considerations
- The module is the validator's own proof surface: it is the only place that asserts the shared-leaf rule without the rag resolver in the path, so it stays meaningful for the agent process and every MCP server that validates a rag section (Affected areas).
- The new cases are coupled to seq 03: without the map entry, `0` and `-1` validate cleanly and four cases fail, which is the intended coupling within Commit 2 (Plan Implementation Intent).
- The mirror dict at `:323-332` keeps drifting from the source map by one key after this row; the Plan records that as a REQ-016 follow-up rather than silently widening it (Plan Scope Out-of-Scope, seq 03).

## Security considerations
- The cases make the fail-fast contract executable for the four hostile shapes AC-3 names (`0`, a negative, a string, a `bool`), which is what prevents a mistyped or hostile configuration from producing a connection with `timeout=0` (AC-3).

## Rollback considerations
- Six methods revert with Commit 2 alongside seq 03: a source-only revert makes the four rejection cases fail, and a test-only revert removes the proof while leaving the bound in place, so both halves revert together (Plan Implementation Intent).

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py -q` collects 81 to 87 (measured after the gated piprev007 additions land) and is green, with `0`, `-1`, `"30"`, and `True` each producing exactly one error naming `sqlite_timeout`, and `1` and `{}` producing none (REQ-011, AC-3, Validation plan).
- `TestCapacityBlockRule.test_mapping_without_capacity_keys_reports_nothing` (`:239-241`) and `TestNumericRanges`' parametrized cases keep passing unedited (AC-2).
- `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q` green, and `uv run python tools/check_module_size.py` reports this module under 32768 B (AC-8).

## Completion criteria
- The six named cases exist in `TestRagConfigValidator` and pass with the assertion shape REQ-011 states, `TestNumericRanges` and its mirror are untouched, and the module collects 87 green cases with no existing case edited or deleted (REQ-011; AC-3).

## Out of Scope
- The `"sqlite_timeout": 1` entry and its comment (seq 03); the resolver-level range cases (seq 11); the `TestNumericRanges.INT_MINIMUMS` mirror at `:323-332` (REQ-016 follow-up); `scripts/agent/production_config_validator.py`'s own process checks; the MCP-side `sqlite_timeout = 0` case (seq 08); `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:51-53` ("performs two checks"), which `piprev014` owns.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate `TestRagConfigValidator`'s case block by content after the gated piprev007 phase 2 cases land | Completed | 2026-12-16 | 2026-12-16 | REQ-011; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 2 - appends six named cases to this same class ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |
| 2 | Add the six named cases in the Commit 2 commit, together with seq 03's map entry | Completed | 2026-12-16 | 2026-12-16 | REQ-011, REQ-003, AC-3 ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |
| 3 | Run the validator suite (81 to 87 collected) plus the three-tree pytest set and the module-size gate | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-8 ; executed in Commit 2 1237e6660; gates green at Plan Phase 5 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | piprev007 phase 2 is unexecuted at HEAD, so this module's collected count shifts after that Plan lands and the 81 to 87 delta must be re-measured against its result | Yes | 2026-12-16 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-011
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/shared/test_config_validator.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 9bbbf3427: the gated piprev007 phase 2 cases have landed - the module collects 87 (not 81), the four `rrf_k` named cases sit in `TestRagConfigValidator` after `:33`, and the class's last case is `test_config_without_removed_keys_stays_valid` at `:270-273`, immediately before `class TestCapacityBlockRule` at `:275`; the six new methods append there. The delta becomes 87 to 93 with zero deletions. `TestNumericRanges`'s mirror `INT_MINIMUMS` is at `:365` and stays byte-identical per the Procedure (the recorded REQ-016 follow-up).

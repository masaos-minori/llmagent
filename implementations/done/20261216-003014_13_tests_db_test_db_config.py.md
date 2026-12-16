## Goal
- Pin the new single source of truth on the side that owns it: add one case to `tests/db/test_db_config.py` asserting `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` equal both the `DbConfig` field defaults and the `build_db_config` defaults (REQ-002).

## Scope
**Release unit**: db-layer connection constants

## Assumptions
- Verified at HEAD 146f02001: the module holds `TestSessionVectorEnabledConfig` at `:53`, `TestEmbeddingDimsConfig` at `:74`, `TestWorkflowDbPathConfig` at `:100`, and `TestCapacityThresholds` at `:142`; `:126-129` is `test_non_integer_sqlite_timeout_is_rejected`, which supplies `supplied["sqlite_timeout"] = "30"` and asserts `pytest.raises(ValueError, match="sqlite_timeout")` through `build_db_config(_mapping(tmp_path))` - the shape the new case copies; the module collects 25 cases. Matches the row's Repository Evidence.
- The module has no `sqlite_busy_timeout_ms` case today (`rg -n "sqlite_busy_timeout_ms" tests/db/test_db_config.py` returns no match), so the new case is the first pin of that knob in this layer.
- Baseline (REQ-001): collected count 25 before and 26 after (one new case, no deletion).
- Approval gate (UNK-02): the case is only meaningful after the `scripts/db/` constants land, so it ships in the same Commit 1 as seq 01 and seq 02.

## Design decisions
- One case, not two: it asserts both constants against both default paths (dataclass field default and `build_db_config` `get_typed(... default=...)`) in one body, which is what AC-2 lists as a single proof (REQ-002).
- The assertion compares against the imported constant names rather than the literals, so the test documents "the constants are the source" instead of restating `30` and `30000` (row Reason for Modification).
- The case goes in the module's existing `build_db_config` style, using the `_mapping(tmp_path)` helper and no monkeypatching, matching `:126-129` (Plan Tests).

## Alternatives considered
- Parametrize one case per knob: rejected as over-fragmentation for two names whose contract is a single equality chain (Plan Tests records one case).
- Assert the literals `30` and `30000` directly: rejected - it re-creates the restatement this Plan exists to remove and would not fail if the constants drifted from the field defaults.

## Implementation
### Target file
`tests/db/test_db_config.py`

### Procedure
1. In the Commit 1 commit, import `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` from `db.config` alongside the existing `db.config` imports (REQ-002).
2. Add `test_the_connection_defaults_come_from_the_module_constants` (new) in the class that already carries the `build_db_config` default cases, using `_mapping(tmp_path)` (REQ-002).
3. Assert `DbConfig` field equality for a minimal construction path: the supplied mapping omits both keys and the resolved `cfg.sqlite_timeout == DEFAULT_SQLITE_TIMEOUT` and `cfg.sqlite_busy_timeout_ms == DEFAULT_SQLITE_BUSY_TIMEOUT_MS`, which is the `build_db_config` default proof (REQ-002).
4. Add the direct dataclass proof in the same body: `DbConfig(...)` built with the required paths reports the same two values, pinning the field defaults at `scripts/db/config.py:46-47` rather than only the loader path (REQ-002, AC-2).
5. Run `uv run pytest tests/db -q` and confirm the collected count moves 25 to 26 with zero deletions (Plan Phase 2).

### Method
- Equality assertions against imported constant names, in the module's existing `_mapping(tmp_path)` plus `build_db_config` shape (`:126-129`).

### Details
- `conftest.py` redirects the default paths into the test isolation root, as `:118-124` documents; the new case asserts only the two knobs, so the path redirection does not affect it.
- `build_db_config` rejects an empty `sqlite_vec_so`, so the supplied mapping must keep a non-empty vec path, as `:131-134` already does for `test_empty_vec_so_is_rejected_naming_the_key`.

## Compatibility considerations
- Additive only: the existing 25 cases, including `test_non_integer_sqlite_timeout_is_rejected` (`:126-129`) and `test_empty_vec_so_is_rejected_naming_the_key`, keep their current assertions (AC-2).
- The case fails if `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` are renamed or redefined, which is the intended coupling: `tests/db/test_db_config.py`, `scripts/db/config.py`, and `scripts/db/helper.py` are one release unit (Plan Release units).

## Security considerations
- N/A: the case constructs configuration values in the existing test style and adds no runtime input handling.

## Rollback considerations
- One test method and one import revert with Commit 1; the case must be reverted together with the constants, because after a constants-only revert it would fail on the missing names.

## Validation plan
- `uv run pytest tests/db -q` green with the module collected count moving 25 to 26 and zero deletions (REQ-002, Validation plan).
- `uv run pytest tests/db tests/agent/test_startup.py tests/integration/test_standard_config_integration.py -q` green after Commit 1, proving the constants are value-preserving for the agent and integration config expectations (Validation plan, AC-2).
- The case fails when either constant is changed independently of the `DbConfig` field default or the `build_db_config` default, which is the mutation-detection expectation for AC-2.

## Completion criteria
- `test_the_connection_defaults_come_from_the_module_constants` (new) exists and passes, asserts both constants against both the field defaults and the `build_db_config` defaults, and the module collects 26 cases with no existing case edited or deleted (REQ-002; AC-2).

## Out of Scope
- The constant declarations and their uses (seq 01) and the `SQLiteHelper` default reuse (seq 02); the rag-side resolver cases (seq 11); the `RagConfigValidator` bound cases (seq 12); `tests/db/test_db_recovery.py:41-42` and `tests/db/test_db_maintenance.py:88-89`, which stay green unedited (row Related Tests).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two constant imports and the named case in the Commit 1 commit after seq 01 and seq 02 land | Completed | 2026-12-16 | 2026-12-16 | REQ-002, AC-2 ; executed in Commit 1 adc7ae23b; gates green at Plan Phase 5 |
| 2 | Run `uv run pytest tests/db tests/agent/test_startup.py tests/integration/test_standard_config_integration.py -q` and confirm 25 to 26 collected | Completed | 2026-12-16 | 2026-12-16 | REQ-002, AC-2, AC-8 ; executed in Commit 1 adc7ae23b; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tests/db/test_db_config.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD ebab84edb: the module collects 25; `test_non_integer_sqlite_timeout_is_rejected` at `:126-129` and `test_empty_vec_so_is_rejected_naming_the_key` at `:131-134` carry the `build_db_config` default cases the new case joins (class block opened at `:100`); `_mapping` is the module-level helper at `:43`; the `db.config` import block at `:25` already imports `build_db_config` and `DbConfig` names.
- The supplied `_mapping` carries both timeout keys today (the `_CONFIG_PY` literal-scan case at `:136` shows this module guards literals), so the new case must `del` both keys from the supplied mapping before calling `build_db_config` to exercise the `default=` path, then add the direct `DbConfig(...)` field-default proof in the same body.

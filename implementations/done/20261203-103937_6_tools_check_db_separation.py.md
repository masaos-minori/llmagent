## Goal
- Register the audit domain in the DB separation gate so the CI inventory, the DDL inventory, and the path registrations agree with the new store (REQ-011 inventory registration; AC-9).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `TABLE_OWNERSHIP` (line 64), `DB_PATH_REGISTRATIONS` (line 149), and `_schema_ddl()` (lines 166-181) currently have no `audit` entry; CI runs `uv run python tools/check_db_separation.py` on every change.
- ADR-018 INV-02 decides no client store path key, so no config file gains an audit key; the audit store path is passed as an argument. The gate therefore cannot discover the store through the config scan, and the path-registration entry records the store as a no-config-key domain.
- `tests/deploy/test_init_db_schema_gate.py` imports this module, so the entry names are part of that gate's contract.

## Design decisions
- Import `AUDIT_CANONICAL_DDL` from `scripts/audit_store/ddl.py` inside `_schema_ddl()`, following the existing `_CANONICAL_DDL` and `MDQ_CANONICAL_DDL` import style, rather than restating DDL text in the gate.

## Alternatives considered
- Naming the audit path through `DB_PATH_REGISTRATIONS` as a config key: rejected per ADR-018 INV-02; no config key exists to register.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
- Add `"audit"` to `TABLE_OWNERSHIP` with the five tables owned by the audit domain (`audit_events`, `audit_stream_heads`, `audit_retention_state`, `audit_legal_holds`, `store_meta`).
- Add an `"audit"` entry to `_schema_ddl()` reading `AUDIT_CANONICAL_DDL` (new) from `scripts/audit_store/ddl.py` (procedure 3).
- Record the audit domain in the path-registration inventory as a no-config-key store whose path is argument-passed, so the gate's "not configured" check does not treat the store as a missing registration.

### Method
- Keep the module under the tools module-size gate (`tools/check_module_size_tools_baseline.txt`); the entry additions are small.

### Details
- `TABLE_OWNERSHIP` is updated together with the ADR entry it cites (ADR-008 comment at the table); the audit ADR is ADR-018.

## Compatibility considerations
- `tests/tools/test_check_db_separation.py` and `tests/deploy/test_init_db_schema_gate.py` re-run unchanged (Plan Validation plan); no existing domain's entry changes.

## Security considerations
- The gate is the enforcement that no other domain owns the audit tables; the entry must name the audit domain exactly as `docs/41_db/db_10_audit_store.md` records it.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_db_separation.py` passes with the audit domain registered; `uv run pytest tests/tools/test_check_db_separation.py -q` reports no new finding (AC-9).

## Completion criteria
- The gate sees the audit domain in ownership, DDL inventory, and path registrations, and an unregistered audit store can no longer pass CI silently.

## Out of Scope
- The path-registration mechanism itself; no config file is modified.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the audit entries to `TABLE_OWNERSHIP`, `_schema_ddl()`, and the path registrations | Completed | 20261203-131714 | 20261203-131714 | Files: tools/check_db_separation.py. audit entry in TABLE_OWNERSHIP (five tables), store_meta added to SHARED_TABLE_NAMES for the mcp_dedup/audit pair (name sharing between two stores that each create their own copy), audit entry in _schema_ddl() reading AUDIT_CANONICAL_DDL, and audit recorded in check_db_paths() as a no-config-key domain whose empty value is the expected state rather than a 'not configured' finding. |
| 2 | No test change (existing gates re-run unchanged per Validation plan) | N/A | 20261203-131714 | — | N/A: no test change per Validation plan. The existing gate tests re-run unchanged (22 passed in tests/tools/test_check_db_separation.py, 10 in tests/deploy/test_init_db_schema_gate.py); test_live_repository_has_no_violations executes the new no-config-key branch, so the changed lines are covered. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: gate passes ('No violations found'), ruff/mypy clean, lint-imports 9 KEPT, module size gate Pass, tool-descriptions sync Pass. Note: the import block inside _schema_ddl() is alphabetically sorted (audit_store before db), which is the ruff isort order rather than the order the procedure text implied. | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |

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
- **Requirement ID**: REQ-011 (DB separation gate inventory registration)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `tools/check_db_separation.py`

## Goal
- Add `scripts/audit_store/ddl.py` as a `db_schema_versions` source so the generated manifest names the audit store's DDL authority (REQ-011 manifest source, REQ-012 documentation agreement; AC-9, AC-10).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `_MANIFEST_SOURCES["db_schema_versions"]` (line 517) names the sources and `_db_schema_version_entries()` builds one `kind: schema` entry per source; the committed manifest currently lists `eventbus` and `mcp_dedup` schema entries only.
- The module-size risk (UNK-04, 52945 B at the grandfathered baseline): measure with `uv run python tools/check_module_size.py` after the change; do not add a suppression, offset, or split without owner confirmation.
- `version` for the audit entry is the identity stamp constant `AUDIT_USER_VERSION` (new) from `scripts/audit_store/ddl.py` (procedure 3), which is 1; no live store exists, so the generator cannot read `PRAGMA user_version` as `_dedup_user_version()` does for `mcp_dedup`.

## Design decisions
- Entry name is `audit`, the domain name the ownership gate and the docs use, not `audit_store`, so the manifest, `TABLE_OWNERSHIP`, and `docs/41_db/db_10_audit_store.md` name one domain.

## Alternatives considered
- Recording the audit entry as `unversioned` like `eventbus`: rejected; the audit store is a stamped store (first version 1 per `rules/persisted-schema-change.md`), and the constant keeps the manifest honest without a live database.

## Implementation
### Target file
`tools/generate_reference_table.py`

### Procedure
- Add `scripts/audit_store/ddl.py` to `_MANIFEST_SOURCES["db_schema_versions"]`.
- Add one `_schema_version_row("audit", AUDIT_SCHEMA_SRC (new), AUDIT_USER_VERSION (new))` in `_db_schema_version_entries()`, following the `mcp_dedup` entry style.

### Method
- Read the constants through the same module-import pattern as `DEDUP_SCHEMA_SRC`; the sort key `(kind, name)` places the audit entry before `eventbus` in the output.

### Details
- The pinned test is updated by procedure 9; this document does not touch test files.

## Compatibility considerations
- The test fixture `_DEPLOYMENT_SOURCES` in `tests/tools/test_generate_reference_table.py` must gain a synthetic entry for the new source, which is procedure 9's change, not this document's.

## Security considerations
- N/A: generator source-list change only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_reference_table.py -q` shows the audit schema source in the generated manifest (AC-9); `uv run python tools/check_module_size.py` stays within the recorded tools gate.

## Completion criteria
- `build_manifest("db_schema_versions")` emits one `("schema", "audit")` entry sourced from `scripts/audit_store/ddl.py`, and the module-size gate still passes.

## Out of Scope
- The committed manifest content (procedure 8); the pinned test assertion (procedure 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the audit source and the schema entry builder per Procedure/Method | Completed | 20261203-132246 | 20261203-132246 | Files: tools/generate_reference_table.py. AUDIT_SCHEMA_SRC constant next to DEDUP_SCHEMA_SRC; audit source added to _MANIFEST_SOURCES['db_schema_versions']; _audit_user_version() reads AUDIT_USER_VERSION from the DDL module through the same AST-only pattern as _dedup_user_version() (the generator stays a text-level tool and there is no live store to read PRAGMA user_version from); one _schema_version_row('audit', ...) appended. The stamp comment was corrected: the dedup store is no longer 'the one stamped database'. |
| 2 | No test change (procedure 9 owns the pinned test) | N/A | 20261203-132246 | — | N/A: no test change; procedure 9 owns the pinned test and its fixture. |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the tools module-size gate | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass for ruff/mypy/tests (33 passed in tests/tools/test_generate_reference_table.py, tool-descriptions sync Pass). Blocked on the tools module-size gate: see Blocker Log. Blocker resolved with owner confirmation: tools/check_module_size_tools_baseline.txt entry for generate_reference_table.py raised from 52945 B to the measured 53657 B; the gate reports no new violations. Batch member row completed by the end-of-batch run.; End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master: 98% (263 lines, 4 missing) >= 90 gate. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | tools module-size gate fails: `generate_reference_table.py` grew from the recorded baseline 52945 B to 53657 B (+712 B). The baseline is a ceiling that only shrinks, so any net addition fails, and this document forbids a suppression, offset, or split without owner confirmation. The implementation itself is complete and passes ruff, mypy, and the tests. | Yes | 20261203-132435 (owner confirmed raising the recorded entry to 53657 B; the gate now reports no new violations) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-011, REQ-012 (manifest source for the audit DDL authority)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `tools/generate_reference_table.py`

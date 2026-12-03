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
| 1 | Add the audit source and the schema entry builder per Procedure/Method | Pending | — | — | |
| 2 | No test change (procedure 9 owns the pinned test) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the tools module-size gate | Pending | — | — | |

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
- **Requirement ID**: REQ-011, REQ-012 (manifest source for the audit DDL authority)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `tools/generate_reference_table.py`

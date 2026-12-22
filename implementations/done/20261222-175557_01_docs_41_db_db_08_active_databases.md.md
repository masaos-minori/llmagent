## Goal
- Add the `Connection owner` attribute to every store entry of `docs/41_db/db_08_active_databases.md`, define the rule once in a short section, and update the attribute count sentence from five to six (REQ-001, REQ-002; AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Documentation-only row (lightweight fill); no test file. The Plan's `Related Tests` is the docs consistency gate (`tools/check_docs_consistency.py --domain db`) plus the documentation gates.
- Work order: this document is executed first. The consistency test added by the checker's procedure (seq 03) reads the `Connection owner` lines written here, so the module paths below are the shared contract: owner modules appear in their own store's section; every exception module appears at least once in the file.
- Evidence revision `becd373bf579`: the call-site inventory in the Plan Background (with `scripts/shared/mcp_dedup.py:472` added during procedure writing) matches `rg "sqlite3.connect" scripts`. Re-run it at execution time; stop and report a call site that is not listed.
- The text states a documented convention enforced by `tools/check_db_separation.py`, not an ADR invariant (Design decision D5: ADR-008 and `adr_01_index.md` stay unchanged).

## Design decisions
- D2: the attribute is a boundary-authority statement (who may open a connection), like Schema authority, so it is allowed content under `skills/DESIGN.md` Docs content policy; the full per-module exception records stay in the checker.
- Keep one line per store plus one short rule section, so `db_08` stays the single statement of the rule and `rules/coding.md` only points to it.

## Alternatives considered
N/A: the alternative (keeping the module list only in the checker) is rejected in the Plan's D2.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. Re-run `rg -n "sqlite3\.connect" scripts` and compare with the module lists in Details; stop and report any difference.
2. Update the first paragraph attribute sentence.
3. Insert the `## Connection owner` section after `## Classification`.
4. Insert one `- **Connection owner**: ...` line in each of the seven store sections, directly after its `Schema authority` line.
5. Run the validation commands.

### Method
- Edit tool replacements only; no other line of `db_08` changes.

### Details
Attribute sentence (first paragraph): replace `its five per-store attributes: Owner, Config source, Schema authority, Lifecycle, and recovery classification` with `its six per-store attributes: Owner, Config source, Schema authority, Connection owner, Lifecycle, and recovery classification`.

New section `## Connection owner` (English, 5 to 8 lines), placed after `## Classification`, stating:
- The connection owner of a store is the set of modules allowed to open a connection to it with `sqlite3.connect` and to set its connection-policy PRAGMAs (journal mode, synchronous, busy timeout, foreign keys). Other modules reach the store only through an owner module; values differ by store on purpose.
- The rule is enforced for `sqlite3.connect` call sites in `scripts/` by `tools/check_db_separation.py`, which decides by module membership. Placement of PRAGMAs is a written rule only and is not checked statically.
- Exception categories, each recorded with a reason in the checker: in-memory (`:memory:`, no store file; `scripts/shared/schema_fingerprint.py`), backup-API copy, and read-only diagnostic (`mode=ro`).
- A new module that needs a connection is added to the store's owner set or recorded as an exception with a reason, in the checker and here, in the same change.

Per-store `Connection owner` lines (module paths exactly as written; the exception lists name modules and category only):
- rag: `scripts/db/helper.py` (`SQLiteHelper("rag")`); exceptions: `scripts/db/rotation.py` (backup-API copy), `scripts/db/recovery_drill.py` (read-only diagnostic), `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` (read-only probe that must not log the database or extension path).
- session: `scripts/db/helper.py` (`SQLiteHelper("session")`); exceptions: `scripts/db/rotation.py`, `scripts/db/recovery_drill.py` as above.
- workflow: `scripts/db/helper.py` (`SQLiteHelper("workflow")`); exceptions: `scripts/db/rotation.py`, `scripts/db/recovery_drill.py` as above.
- eventbus: `scripts/eventbus/db_conn.py` (`open_db()`; its PRAGMAs come from `scripts/eventbus/schema.py`); exception: `scripts/eventbus/db_tools.py` (read-only integrity check and backup-API copy).
- audit: `scripts/audit_store/store.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/maintenance_backup.py`.
- mdq: `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/health_check.py`.
- mcp_dedup: `scripts/shared/mcp_dedup.py` (every connection to the store, including its read-only inspection and operator resolution).

## Compatibility considerations
N/A: documentation-only; no document cites the attribute count sentence, and existing attribute lines are not reordered.

## Security considerations
N/A: documentation-only; the text states an access convention and adds no secret or path value.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` and `uv run python tools/run_validation_gates.py` (run `git add -N` for a new file first; none here).
- Manual check: seven store sections each carry exactly one `Connection owner` line; every module path in it exists (`ls`); the attribute count sentence says six and lists six names.

## Completion criteria
- Every store entry (rag, session, workflow, eventbus, audit, mdq, mcp_dedup) has a `Connection owner` line (AC-1).
- The attribute count sentence matches six attributes (AC-1).
- The `## Connection owner` section defines the rule, the exception categories, and the enforcement scope.
- The documentation gates pass (AC-7).

## Out of Scope
- Any change to ADR-008, `adr_01_index.md`, other `docs/` files, `rules/coding.md` (seq 02), the checker (seq 03), PRAGMA values, or runtime behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `Connection owner` attribute and rule section per Implementation > Details | Completed | 20261222-180448 | 20261222-180517 | Files: docs/41_db/db_08_active_databases.md |
| 2 | Run `tools/check_docs_consistency.py --domain db` and `tools/run_validation_gates.py` | Completed | 20261222-180517 | 20261222-180517 | check_docs_consistency --domain db and run_validation_gates pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261222-092952_dbaccess002_sqlite-connection-owner-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-170208_dbaccess002_sqlite-connection-owner-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-175557
- **Related target files**: `docs/41_db/db_08_active_databases.md`

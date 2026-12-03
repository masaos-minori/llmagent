## Goal
- Update the pinned `db_schema_versions` entry-list assertion and its fixture so the audit schema entry produced by procedure 7 is part of the pinned contract (REQ-011 pinned-test agreement; AC-9).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Step 3a verification (2026-12-03): the pinned assertion at `tests/tools/test_generate_reference_table.py` line 353 (`test_manifest_entries_match_synthetic_sources`) builds the manifest from the synthetic fixture `_FULL_SOURCES`, which includes `_DEPLOYMENT_SOURCES`; it pins the full ordered list including `db_path` entries, not only the two schema entries the Plan cites. The Plan's claim is correct for the schema entries but the fixture must gain a synthetic `scripts/audit_store/ddl.py` entry, otherwise the new source reads the real file and the test stops being self-contained.
- Entry order follows the sort key `(kind, name)`, so the new entry lands before `("schema", "eventbus")`.

## Design decisions
- Extend the existing assertion and fixture rather than adding a second test: the test already pins the exact entry list, and a second assertion would allow the two to disagree.

## Alternatives considered
- N/A: single pinned assertion change.

## Implementation
### Target file
`tests/tools/test_generate_reference_table.py`

### Procedure
- Add a synthetic `scripts/audit_store/ddl.py` entry to `_DEPLOYMENT_SOURCES` with a small fixed DDL string whose content hash is deterministic.
- Insert `("schema", "audit")` before `("schema", "eventbus")` in the pinned list in `test_manifest_entries_match_synthetic_sources`.

### Method
- Follow the fixture style of the existing schema sources; the assertion then verifies the generator path end to end without reading the real module.

### Details
- If the fixture pins per-entry fields (as the `mcp_dedup` entry does for `source` and `version`), add the analogous audit assertions: `source == "scripts/audit_store/ddl.py"` and `version == 1`.

## Compatibility considerations
- No other test asserts manifest entries (`rg -c` over `tests/` per the Plan's Affected areas); the committed manifest itself is checked by procedure 8's regeneration agreement.

## Security considerations
- N/A: test change only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_reference_table.py -q` passes with the audit entry in the pinned list (AC-9).

## Completion criteria
- The pinned list, the fixture, and the regenerated manifest (procedure 8) agree on the audit entry.

## Out of Scope
- The generator source list (procedure 7); the committed manifest (procedure 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the fixture and the pinned assertion per Procedure/Method | Completed | 20261203-132302 | 20261203-132302 | Files: tests/tools/test_generate_reference_table.py. _DEPLOYMENT_SOURCES gained a synthetic scripts/audit_store/ddl.py entry (fixed DDL string plus AUDIT_USER_VERSION = 1); ('schema', 'audit') inserted before ('schema', 'eventbus'); source/version/content_hash assertions added in the mcp_dedup style. Correction: _synthetic_repo must also repoint grt.AUDIT_SCHEMA_SRC, otherwise the new source reads the real module and the test is not self-contained (the Method requires self-containment, so the fixture change includes this repoint). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: ruff clean, 33 passed in tests/tools/test_generate_reference_table.py. | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |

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
- **Requirement ID**: REQ-011 (pinned manifest-entry test)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `tests/tools/test_generate_reference_table.py`

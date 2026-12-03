## Goal
- Regenerate the committed `db_schema_versions` manifest so it carries the audit schema entry produced by procedure 7's new source (REQ-011 reference-table output; AC-9).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The committed manifest currently lists three `db_path` entries and the `eventbus` and `mcp_dedup` schema entries; it is generated output, never hand-edited.
- The new entry appears as `kind: schema`, `name: audit`, `source: scripts/audit_store/ddl.py`, `version: 1`, sorted by `(kind, name)`, so it lands before `eventbus`.

## Design decisions
- Regenerate with the generator itself, so `content_hash` is the hash the tool computes for the DDL module; no manual entry is written.

## Alternatives considered
- N/A: generated output, no design choice.

## Implementation
### Target file
`registry/manifests/db_schema_versions.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py` after procedure 7 lands, and commit the regenerated file.

### Method
- Commit the whole regenerated file in the same commit as procedures 7 and 9, so the manifest, the generator, and the pinned test never disagree.

### Details
- `generated_by` and the entry format stay as the tool emits them; `content_hash` changes only if the DDL module content changes.

## Compatibility considerations
- The pinned test (procedure 9) is the only consumer of the manifest content; documentation cites it through `docs/41_db/db_10_audit_store.md` (procedure 12).

## Security considerations
- N/A: generated reference table.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py` reproduces the committed content; `uv run pytest tests/tools/test_generate_reference_table.py -q` agrees with the pinned list (AC-9).

## Completion criteria
- The committed manifest contains exactly the audit schema entry the generator produces, matching procedure 9's pinned list.

## Out of Scope
- The generator source list (procedure 7); the test assertion (procedure 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest with the generator | Completed | 20261203-132302 | 20261203-132302 | Regenerated with the generator itself (uv run python tools/generate_reference_table.py --manifests). New entry: kind schema, name audit, source scripts/audit_store/ddl.py, version 1, content_hash df49fff5..., placed before eventbus by the (kind, name) sort key; sources list gained scripts/audit_store/ddl.py. No guarded doc block changed. |
| 2 | No test change (procedure 9 owns the pinned test) | N/A | 20261203-132302 | — | N/A: procedure 9 owns the pinned test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: the generator reproduces the committed content (drift tests pass), pinned test agrees with the manifest, gates pass for this file. | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |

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
- **Requirement ID**: REQ-011 (generated reference table entry)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `registry/manifests/db_schema_versions.yaml`

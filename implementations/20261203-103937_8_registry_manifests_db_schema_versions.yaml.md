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
| 1 | Regenerate the manifest with the generator | Pending | — | — | |
| 2 | No test change (procedure 9 owns the pinned test) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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

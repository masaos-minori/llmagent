## Goal
- Bring the generated schema manifest back into agreement with the canonical audit DDL after the retention shape change (REQ-005, manifest agrees with the DDL).

## Scope
**Release unit**: N/A: not part of a release unit

- The `audit` entry of `registry/manifests/db_schema_versions.yaml`: its version and content hash.

## Assumptions
- The manifest is generated from `scripts/audit_store/ddl.py` (`tools/generate_reference_table.py --manifests`), so this row is a regeneration, not a hand edit.
- The DDL change is the row before this one; its shape must be in place before the manifest is regenerated.

## Design decisions
- No entry is added or removed: the audit store already has one entry, and the generator writes its version and hash from the live source.
- The file keeps its byte-stable form (no `generated_at`), so the diff is limited to the two changed values.

## Alternatives considered
- `N/A: no alternative — the file is generated output and is never edited by hand.`

## Implementation
### Target file
`registry/manifests/db_schema_versions.yaml`
### Procedure
- After the DDL row lands, run `uv run python tools/generate_reference_table.py --manifests` so the audit entry takes the new version and content hash.
- Confirm `uv run python tools/generate_reference_table.py --check` exits 0.
### Method
- `N/A: no code; the row is a regenerated artifact.`
### Details
- Only the audit entry changes; the other store entries stay as committed, so the diff stays reviewable.

## Compatibility considerations
- The CI runs `--check` on committed manifests, so a stale entry here fails the pipeline.

## Security considerations
- `N/A: a manifest is a record of the shape, not an access path.`

## Rollback considerations
- Revert the commit; the manifest and the DDL revert together.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` — no drift.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- The committed audit entry names version 2 with the hash of the new DDL, and `--check` passes.

## Out of Scope
- The DDL change itself, the tests that pin the version, and the documentation rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the audit entry from the changed DDL | Pending | — | — | |
| 2 | Run `tools/generate_reference_table.py --check` and the validation gates | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (the generated manifest must agree with the canonical shape)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `registry/manifests/db_schema_versions.yaml`

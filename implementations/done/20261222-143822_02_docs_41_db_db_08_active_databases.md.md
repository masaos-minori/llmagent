## Goal
- Reword the disposable-cache clause of the persistence-role axis sentence in `docs/41_db/db_08_active_databases.md` so it no longer implies automatic recreation (`REQ-004`: persistence-role sentence; `REQ-007`: gates).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence (the "Two axes classify every store section" paragraph).
- Out of scope: see the Out of Scope section.

## Assumptions
- Depends on the ADR-008 procedure of this Plan (seq 01): the new clause must match its wording (operator archives and recreates on a refused open).
- Overlap judgment (Step 2): the overview004 Plan also edits db_08; its edits concern memory and WAL wording, not this sentence. Re-read the file before editing; sequencing dependency, not a conflict (to be re-checked when that Plan is read).
- The sentence is at `:33` at generation time; the quoted text is authoritative.

## Design decisions
- Keep the axis definition short and state the cause, not the command: the operator-resolution runbook already lives in the "Operator resolution runbook (mcp_dedup)" section of the same file.

## Alternatives considered
- N/A: one clause of one sentence.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. Replace `disposable cache for a store recreated empty on loss` with `disposable cache for a store with no backup source, which the operator archives and recreates empty when its open is refused`.

### Method
- Use `Edit` with the exact old text; it occurs once.

### Details
- Do not edit the operator resolution runbook, the status axis sentence, or the `platform database` definition.

## Compatibility considerations
- N/A: no checker pins this phrase (confirm with the validation gates).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new finding.
- Sentence check against ADR-008 (after seq 01) and `db_09_mcp_dedup_and_execution_snapshot.md`.

## Completion criteria
- The axis sentence implies no automatic recreation and matches the ADR-008 wording (`REQ-004`).
- The gates report no new finding (`REQ-007`).

## Out of Scope
- ADR-008, the Overview file page, db_09, db_10, and the runbook section of db_08.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the disposable-cache clause | Completed | 20261222-145235 | 20261222-145244 | Files: docs/41_db/db_08_active_databases.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (`tools/run_validation_gates.py`) | Completed | 20261222-145244 | 20261222-145244 | gates pass; documentation-only |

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
- **Requirement ID**: `REQ-004` (persistence-role sentence), `REQ-007` (gates)
- **Source issue**: issues/20261222-113436_overview001_store-recovery-contract-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-124545_overview001_store-recovery-contract-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-143822
- **Related target files**: `docs/41_db/db_08_active_databases.md`

## Goal

Record the per-store capacity policy for the five non-EventBus stores: the owning configuration file, the warning and critical behavior, write admission, readiness, and operator recovery, and state that backup age is report-only because no backup producer exists (REQ-006, REQ-011, AC-1, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/41_db/db_08_active_databases.md`.

## Assumptions
- The DB Path Reference block in this file is generated; only the prose sections are edited.
- No numeric threshold is written in prose (AC-2): the document points to the configuration files as the canonical source.

## Design decisions
- Each store keeps one identified owner configuration file, which is what AC-1 records, and the copy files are described as copies validated against the owner rather than as independent settings.
- The existing statement that no backup schedule is defined by the code stays; the new text adds only that backup age is report-only, so the document does not claim a producer that does not exist.

## Alternatives considered
- N/A: this document already owns the per-store description; the monitoring vocabulary itself belongs to the monitoring specification (Plan row 49).

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`
### Procedure
- Add a capacity subsection per store: owner file, warning and critical behavior, write admission, readiness, and operator recovery.
- State that backup age is report-only and that no verified-backup producer exists in this repository.
### Method
- Keep each store's existing entry structure; add the capacity text inside the same entry rather than as a new section.
### Details
- Operator recovery names the existing paths: VACUUM, rotation, and archive purge are the actions an operator can take at critical; no new action is claimed.

## Compatibility considerations
- The generated DB Path Reference block and the SQLite database count claims are unchanged: no database and no `*_db_path` field is added.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_docs_consistency.py --domain db`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- Each store in scope names its owner configuration file and its warning, critical, admission, readiness, and recovery behavior, with backup age recorded as report-only (AC-1, AC-5).

## Out of Scope
- The monitoring vocabulary, the ADR index row, and the generated manifests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation only |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `run_validation_gates.py` |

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
- **Requirement ID**: `REQ-006`, `REQ-011`, `AC-1`, `AC-5`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/41_db/db_08_active_databases.md`

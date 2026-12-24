## Goal
- Audit store code uses pathlib and named constants, with smaller functions.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/identity.py` | Refactor identity.py | Name the constant. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/ipc_protocol.py` | Refactor ipc_protocol.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/maintenance_backup.py` | Refactor maintenance_backup.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/maintenance_export.py` | Refactor maintenance_export.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/maintenance_protocol.py` | Refactor maintenance_protocol.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/maintenance_restore.py` | Refactor maintenance_restore.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/socket_writer.py` | Refactor socket_writer.py | Apply the flatter idiom. Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/writer_config.py` | Refactor writer_config.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/writer_main.py` | Refactor writer_main.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |
| `scripts/audit_store/writer_server.py` | Refactor writer_server.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/identity.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: load_writer_config was not split; the Plan lists only annotations for that file.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/identity.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/ipc_protocol.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/maintenance_backup.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/maintenance_export.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/maintenance_protocol.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/maintenance_restore.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/socket_writer.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/writer_config.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/writer_main.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor identity.py (`scripts/audit_store/identity.py`; REQ-001)
   - [x] Refactor ipc_protocol.py (`scripts/audit_store/ipc_protocol.py`; REQ-001)
   - [x] Refactor maintenance_backup.py (`scripts/audit_store/maintenance_backup.py`; REQ-001)
   - [x] Refactor maintenance_export.py (`scripts/audit_store/maintenance_export.py`; REQ-001)
   - [x] Refactor maintenance_protocol.py (`scripts/audit_store/maintenance_protocol.py`; REQ-001)
   - [x] Refactor maintenance_restore.py (`scripts/audit_store/maintenance_restore.py`; REQ-001)
   - [x] Refactor socket_writer.py (`scripts/audit_store/socket_writer.py`; REQ-001)
   - [x] Refactor writer_config.py (`scripts/audit_store/writer_config.py`; REQ-001)
   - [x] Refactor writer_main.py (`scripts/audit_store/writer_main.py`; REQ-001)
   - [x] Refactor writer_server.py (`scripts/audit_store/writer_server.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212438_01_scripts_audit_store_identity.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_02_scripts_audit_store_ipc_protocol.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_03_scripts_audit_store_maintenance_backup.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_04_scripts_audit_store_maintenance_export.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_05_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_06_scripts_audit_store_maintenance_restore.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_07_scripts_audit_store_socket_writer.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_08_scripts_audit_store_writer_config.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_09_scripts_audit_store_writer_main.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212438_10_scripts_audit_store_writer_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205528_r2audit001_auditstore-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212437
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/audit_store/identity.py`, `scripts/audit_store/ipc_protocol.py`, `scripts/audit_store/maintenance_backup.py`, `scripts/audit_store/maintenance_export.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/maintenance_restore.py`, `scripts/audit_store/socket_writer.py`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/writer_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/identity.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/ipc_protocol.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_backup.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_export.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_restore.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/socket_writer.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_config.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_main.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212438 -->

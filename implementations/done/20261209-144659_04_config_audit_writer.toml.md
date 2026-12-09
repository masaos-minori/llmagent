## Goal
Replace the two free-disk percentage keys of the shipped Writer configuration with the megabyte keys and defaults so the file loads under the new key set (`REQ-002`; AC-2, AC-8).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `config/audit_writer.toml`.
- **Not in scope**: the deployed copy under `/opt/llm/config`, which `deploy/deploy.sh` replaces (the hand-off phase of the Plan).

## Assumptions
- `deploy/deploy.sh` copies this file to `/opt/llm/config` before any service starts, so no `deploy.sh` change is needed.
- The Writer has not been started in production, so replacing the keys needs no migration of a running configuration.

## Design decisions
- Keep the key order and the comment style of the surrounding keys; each megabyte key gets a one-line comment naming the unit, as the size keys have.

## Alternatives considered
N/A: a single configuration edit with no alternative worth recording.

## Implementation
### Target file
`config/audit_writer.toml`

### Procedure
1. Replace the comment and the key `free_disk_warning_percent = 20` with a comment `Free disk warning level, in MB.` and `free_disk_warning_mb = 4096`.
2. Replace the comment and the key `free_disk_critical_percent = 5` with a comment `Free disk critical level, in MB.` and `free_disk_critical_mb = 1024`.

### Method
Edit the two blocks in place, leaving the other keys untouched.

### Details
The shipped file is the one `tests/audit_store/test_writer_config.py` loads to pin the shipped values (row 5), so the two new keys and values must match the loader defaults.

## Compatibility considerations
Breaking for a configuration that still carries the percentage keys (the loader rejects them by name); the deployed file is replaced at deployment.

## Security considerations
N/A: no secret, path, or credential is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -v` (row 5; loads this file) after the unit's last row lands.
- `rg -n 'free_disk_(warning|critical)_percent' config/audit_writer.toml` finds nothing.

## Completion criteria
- The file carries `free_disk_warning_mb = 4096` and `free_disk_critical_mb = 1024` with MB comments and no percentage key.
- The loader accepts the file.

## Out of Scope
- The deployed configuration and the deployment itself (the user's decision).
- Any key other than the two free-disk keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-150251 | 20261209-153015 | Files: config/audit_writer.toml; loader reads it (4096, 1024) |
| 2 | Run the validation commands (the loader test of row 5) | Completed | 20261209-150251 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 loader test of row 5 passes (67 passed); stays In Progress until the end-of-unit run end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-002` (MB keys and defaults in the shipped configuration)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `config/audit_writer.toml`

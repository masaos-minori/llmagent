## Goal
Replace the Active Databases sentence that names the three states and the vocabulary divergence with a pointer to the aligned vocabulary (`REQ-007`; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- **In scope**: the audit store's `Capacity policy` bullet in `docs/41_db/db_08_active_databases.md`.

## Assumptions
- Write the text after row 17 so the two documents agree.

## Design decisions
- Keep the bullet's other statements (the Writer measures itself, the keys live in the Writer configuration) and change only the clause about states and divergence.

## Alternatives considered
N/A: a one-clause edit.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. In the audit store's `Capacity policy` bullet, replace the clause `the three states, and the vocabulary divergence are recorded in` with a clause saying the levels follow the shared capacity vocabulary and that the readings that decide the state and the levels are recorded in the audit store document.

### Method
Edit the single bullet; keep the link to the audit store document.

### Details
N/A: one clause.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The bullet no longer mentions three states or a divergence, still links the audit store document, and the checkers pass.

## Out of Scope
- Other inventory rows and any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document per Implementation > Procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Run the documentation checkers: `uv run python tools/check_docs_consistency.py --domain db` and `uv run python tools/run_validation_gates.py` | Completed | 20261209-153015 | 20261209-153015 | end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-007` (documents state the aligned vocabulary as current behavior)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `docs/41_db/db_08_active_databases.md`

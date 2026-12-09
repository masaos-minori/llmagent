## Goal
Update the `--status` probe test's fixture reply to the new level value and reading key, so the fixture mirrors what the Writer now sends (`REQ-006`; AC-6).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `tests/audit_store/test_writer_main.py`.
- **Not in scope**: `scripts/audit_store/writer_main.py`, which prints the reply unchanged.

## Assumptions
- The probe prints whatever reply a Writer returns, so the test passes with the old strings too; the change keeps the fixture truthful and is not a behavior change.

## Design decisions
- Edit the fixture reply and the one assertion that reads the state.

## Alternatives considered
N/A: a fixture edit.

## Implementation
### Target file
`tests/audit_store/test_writer_main.py`

### Procedure
1. In the status test, build the reply with `capacity_state="warning"` and `readings={"store_size_mb": 2000.0, "free_disk_mb": 20000.0}`.
2. Change the final assertion to expect `"warning"` as the printed `capacity_state`.

### Method
Edit the test in place.

### Details
N/A: two literal changes in one test.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_main.py -v`.
- `uv run ruff format tests/audit_store/test_writer_main.py && uv run ruff check tests/audit_store/test_writer_main.py`.

## Completion criteria
- The fixture uses `warning` and `free_disk_mb`, and the probe test passes.

## Out of Scope
- `scripts/audit_store/writer_main.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `tests/audit_store/test_writer_main.py` per Implementation > Procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Run the validation commands after the release unit has landed | Completed | 20261209-153015 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-006` (probe fixture mirrors the renamed fields)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `tests/audit_store/test_writer_main.py`

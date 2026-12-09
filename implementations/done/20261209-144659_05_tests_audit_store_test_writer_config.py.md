## Goal
Move the Writer configuration tests from the free-disk percentage keys to the megabyte keys and add the removed-key and equal-pair cases (`REQ-002`, `REQ-006`; AC-2, AC-6).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `tests/audit_store/test_writer_config.py`.
- **Not in scope**: the loader (row 3) and the shipped TOML (row 4).

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): the tests pass only after rows 3 and 4 land.
- The loader's refusal message keeps `{pair} pair` in it (the existing pair test pins that form), and the removed-key message names the old key, says it was removed, and names the replacement without echoing a value.

## Design decisions
- Replace the percentage-range invalid values with megabyte-type invalid values: a percentage range no longer exists, and a megabyte key is a positive integer like the other megabyte keys.
- Add one parametrized removed-key test and one parametrized equal-pair test instead of one test per key.

## Alternatives considered
N/A: an edit of existing parametrized tests plus two new parametrized cases.

## Implementation
### Target file
`tests/audit_store/test_writer_config.py`

### Procedure
1. In the shipped-values test, assert `config.free_disk_warning_mb == 4096` and `config.free_disk_critical_mb == 1024` in place of the two percentage assertions.
2. In the defaults test, compare the two fields with the new defaults `DEFAULT_FREE_DISK_WARNING_MB` and `DEFAULT_FREE_DISK_CRITICAL_MB`.
3. In the invalid-values list, remove the four percentage cases and the swapped percentage pair; add `free_disk_warning_mb = 0`, `free_disk_warning_mb = 1.5`, `free_disk_critical_mb = "1024"`, `free_disk_critical_mb = true`, and the swapped pair `free_disk_warning_mb = 1024` with `free_disk_critical_mb = 4096`.
4. In the swapped-pair test, replace the free-disk case with the megabyte keys so the message check still finds `free_disk pair`.
5. Add a parametrized equal-pair test: for each of the store-size, WAL, and free-disk pairs, a configuration with warning equal to critical raises `WriterConfigError` whose message contains `{pair} pair`.
6. Add a parametrized removed-key test: each of `free_disk_warning_percent` and `free_disk_critical_percent` (with a value such as 12345) raises `WriterConfigError` whose message contains the old key, the word `removed`, and the replacement key, does not contain `12345`, and does not contain `unknown`.

### Method
- Edit the existing parametrized lists in place; keep the unknown-key test (it still covers a name outside the declared set).
- Use the module's own `_write` helper and `pytest.raises(mod.WriterConfigError)` as the neighbors do.

### Details
The removed-key and equal-pair tests are new test functions in the existing validation class; no new fixture is needed.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change; the message check also pins that a configured value is never echoed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_config.py -v` after rows 3 and 4 land.
- `uv run ruff format tests/audit_store/test_writer_config.py && uv run ruff check tests/audit_store/test_writer_config.py`.

## Completion criteria
- No test names `free_disk_warning_percent` or `free_disk_critical_percent` except the removed-key test.
- The shipped values, the defaults, the invalid values, the swapped and equal pairs, and the two removed keys are each pinned.

## Out of Scope
- The loader and the TOML (rows 3 and 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `tests/audit_store/test_writer_config.py` per Implementation > Procedure | Completed | 20261209-150251 | 20261209-153015 | Files: tests/audit_store/test_writer_config.py |
| 2 | Run the validation commands after the release unit has landed | Completed | 20261209-150251 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 targeted run 67 passed; stays In Progress until the end-of-unit run end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-002` (keys, defaults, removed-key rejection, pair validation), `REQ-006` (tests)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `tests/audit_store/test_writer_config.py`

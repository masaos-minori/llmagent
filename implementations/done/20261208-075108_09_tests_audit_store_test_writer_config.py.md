## Goal
- Cover the six recovery and read limits as configuration: their defaults, the values in the shipped file, and the refusal of a key outside the closed set or of a non-positive value (REQ-009; AC-1, AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/audit_store/test_writer_config.py`: cases for the six keys. The existing cases and pins are not changed.
- This row is its own document rather than a companion because the same test file is named in the `Related Tests` cell of two Plan rows (row 7 `scripts/audit_store/writer_config.py` and row 8 `config/audit_writer.toml`), so it fails the companion condition that exactly one other row name it.

## Assumptions
- Confirmed this cycle: the key names are those recorded in row 7's Assumptions (`backup_dir`, `backup_generations`, `export_dir`, `query_row_cap`, `query_max_period_days`, `maintenance_frame_bytes`), confirmed by the owner on 2026-12-08, and they match `config/audit_writer.toml` (row 8). The cases name them through the constants the loader uses.
- Values asserted are the owner decisions of 2026-12-08: /opt/llm/backups/audit, 10, /opt/llm/run/audit_exports, 1000, 90, 1048576 (amended from 524288 on 2026-12-08 during procedure 3, see the plan Blocker Log).
- The existing shipped-file case reads `config/audit_writer.toml` at `tests/audit_store/test_writer_config.py:29`; the default case is the one that asserts the defaults without a file.

## Design decisions
- One case per new key for the refusal path rather than a loop over the keys, matching the style of the existing capacity-key cases, so a failure names the key.
- No cross-key rule is tested, because row 7 adds none.

## Alternatives considered
- Asserting the whole `WriterConfig` in one equality: rejected, the existing tests assert the fields individually and a single equality would hide which key failed.

## Implementation
### Target file
`tests/audit_store/test_writer_config.py`

### Procedure
- Add a case that asserts the six defaults, a case that asserts the six values read from the shipped file, and one refusal case per new key for a value outside the accepted shape (non-positive int, empty string path).
- Add one case that asserts the six names are inside `_KEYS`, the closed set the unknown-key refusal is computed from.

### Method
- Reuse the module's existing helpers for building a configuration from a dict; do not write a temporary TOML file.

### Details
- `maintenance_frame_bytes` is asserted as 1048576 (the amended value) while `max_frame_bytes` stays 16384, so the two limits are provably independent (AC-3).

## Compatibility considerations
- `tools/check_config_comment_length.py` and `tools/check_docs_consistency.py --domain db` read the shipped file and `docs/41_db/db_10_audit_store.md`, so the names asserted here must be the names both row 7 and row 8 write.

## Security considerations
- N/A: test file only; no production behavior changes.

## Rollback considerations
- N/A: revert the commit; row 7 and row 8 must be reverted with it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/audit_store/test_writer_config.py` | Unit | `uv run pytest tests/audit_store/test_writer_config.py -q` | The default, shipped-value and refusal cases pass |
| Conftest integrity | Static | `uv run python tools/check_conftest_integrity.py` | Pass |

## Completion criteria
- The six keys have defaults, accepted names, and a refusal case each; the shipped file's values are asserted; and `max_frame_bytes` remains 16384 while the maintenance limit is asserted separately.

## Out of Scope
- The loader implementation (row 7) and the shipped values (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-101507 | 20261208-101507 | Six new cases added (defaults, shipped values, key-set, one refusal case per key, the two frame limits independent). Values amended to 1048576 per procedure 3. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-101507 | 20261208-101507 | 62 tests pass, 16 new. Existing cases and pins unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-101507 | 20261208-101507 | check_conftest_integrity no findings; ruff and mypy clean; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-101507 | 20261208-101507 | N/A: the key list is documented by procedure 26 |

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
- **Requirement ID**: `REQ-009` (the recovery and read limits are configuration keys)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `tests/audit_store/test_writer_config.py`

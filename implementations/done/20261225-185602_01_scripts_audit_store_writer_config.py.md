## Goal
Split `load_writer_config` and derive the accepted keys from `WriterConfig`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: derive `_KEYS`, add grouped readers, shorten `load_writer_config`.

## Assumptions
N/A: none

## Design decisions
- `_KEYS` moves below the dataclass. A `_read(raw, key, check)` helper takes the default from the dataclass (tuple defaults become lists for `_uids`). Groups are read in the current order: store path, sampling interval, six thresholds, pair checks (`free_disk`, `store_size`, `wal_size`), two directories, then the remaining keys in the current keyword order.

## Alternatives considered
N/A: single function-level refactor without contract impact.

## Implementation
### Target file
`scripts/audit_store/writer_config.py`
### Procedure
Modify: derive `_KEYS`, add grouped readers, shorten `load_writer_config`.
### Method
Edit in place; no behavior change.
### Details
`_KEYS` moves below the dataclass. A `_read(raw, key, check)` helper takes the default from the dataclass (tuple defaults become lists for `_uids`). Groups are read in the current order: store path, sampling interval, six thresholds, pair checks (`free_disk`, `store_size`, `wal_size`), two directories, then the remaining keys in the current keyword order.

### Companion test files
- `tests/audit_store/test_writer_config.py`
  - Procedure: Modify: add key-set, every-field-is-loaded and first-error-order tests.
  - Validation: `uv run pytest tests/audit_store/test_writer_config.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Tests pin the order and every field; the order table is explicit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/audit_store/ -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
The accepted keys equal the field names and `load_writer_config` is under 50 lines. `tests/audit_store` passes with existing tests unmodified.

## Out of Scope
Value limits and defaults.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | — | — | |
| 2 | Add or update tests per Validation plan | Completed | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-165433_auditcfg001_split-load-writer-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-185444_auditcfg001_split-load-writer-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-185602
- **Related target files**: `scripts/audit_store/writer_config.py`, `tests/audit_store/test_writer_config.py`

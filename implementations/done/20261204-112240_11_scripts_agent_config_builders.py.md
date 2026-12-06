## Goal

Remove the builder entry that reads the retired config key.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 11): Modify: remove the `audit_log_file` builder entry.

## Assumptions

- The builder reads the key retired by Plan row 10; leaving it keeps a stale config surface.

## Design decisions

- The builder entry must go with the field it reads.

## Alternatives considered

N/A: keeping the entry keeps a key the dataclass no longer has.

## Implementation
### Target file
`scripts/agent/config_builders.py`

### Procedure
Remove the `audit_log_file` builder entry at lines 212-213 (re-measured 2026-12-04).

### Method
Delete the mapping entry; the loader gate reads the builder path, so no replacement key is introduced.

### Details
The dataclass field is Plan row 10; this row removes only the builder side.



## Compatibility considerations

The config builder path is read by the loader gate.

## Security considerations

N/A: configuration wiring.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_builders.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/test_config_builders.py` — Assert the builder no longer produces an audit file path. Run `uv run pytest tests/agent/test_config_builders.py -q`.

## Completion criteria

The builder output contains no audit file path and the loader gate passes.

## Out of Scope

The dataclass field itself (Plan row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/config_builders.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_config_builders.py: 113 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-013 (audit-log file paths and readers migrated or retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/config_builders.py`

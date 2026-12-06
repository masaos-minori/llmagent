## Goal

Retire the `audit_log_file` config field from the Agent config dataclass.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 10): Modify: retire the `audit_log_file` field, which named a file path the store does not use.

## Assumptions

- Step 8b overlap judgment (2026-12-04): compatible with Plan `amem007`, which adds the typed context-window, response-reserve, and safety-margin fields; this row retires `audit_log_file` only, no field, default, or semantic is shared.
- `UNK-06`: ADR-018 INV-02 forbids a client store path key, so removal is the only remaining option.

## Design decisions

- A persisted-store consumer must not carry a log-file path key.

## Alternatives considered

N/A: repurposing the key as the store path is closed by ADR-018 INV-02.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
Remove the `audit_log_file` field and its default.

### Method
Delete the field at `scripts/agent/config_dataclasses.py:364` (default `/opt/llm/logs/audit.log`, re-measured 2026-12-04) and the references that read it through the builder row.

### Details
The builder entry is Plan row 11; the loader gate reads the builder path.



## Compatibility considerations

The dataclass is read by every config consumer; the loader gate must not report a missing key.

## Security considerations

N/A: configuration field removal.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/test_config_dataclasses.py` — Assert the field is gone and the config surface no longer exposes an audit file path. Run `uv run pytest tests/agent/test_config_dataclasses.py -q`.

## Completion criteria

No config consumer can read an `audit_log_file` value.

## Out of Scope

The reading-documentation wording, which Phase 8 handles in `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (Plan row 58).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/config_dataclasses.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_config_dataclasses.py: 102 passed |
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
- **Related target files**: `scripts/agent/config_dataclasses.py`

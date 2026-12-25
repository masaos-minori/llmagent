# Remove the legacy write-audit field builder

## Priority
Medium

## Summary
Delete `build_write_audit_fields()` and `AUDIT_PHASES` from `scripts/shared/write_outcome.py`; the audit event contract in `scripts/audit_store/events.py` replaced them.

## Background
The audit store migration recorded this builder as a third, older record shape to remove (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md`). The `audit_store/events.py` docstring states that its keys were absorbed into the contract fields.

## Problem
Neither symbol has a production consumer: `rg -n 'build_write_audit_fields|AUDIT_PHASES' scripts tools` shows only the definitions, their internal use, and one docstring line in `audit_store/events.py`; the only document reference is one citation of `AUDIT_PHASES` (`rg -n 'AUDIT_PHASES' docs`). The `write_outcome.py` module docstring still claims that every server writes its audit record through this builder, which is false.

## Reason for Change
A false statement about the audit record shape in a shared module can make a change bypass the real contract.

## Implementation Intent
Delete the builder and its phase set, and restate the module docstring as the write-outcome vocabulary only.

## Target Files or Areas
- `scripts/shared/write_outcome.py`
- `scripts/audit_store/events.py` (normalization-map docstring line)
- `tests/shared/test_write_outcome.py`
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

## Required Changes
- Remove `build_write_audit_fields()` and `AUDIT_PHASES`.
- Rewrite the module docstring so it covers only the outcome vocabulary and the no-auto-retry set.
- Drop or reword the docstring line in `audit_store/events.py` that names the removed function.
- Delete the tests of the removed symbols.

## Constraints
- `WriteOutcome`, its constants, and `NO_AUTO_RETRY_OUTCOMES` are unchanged.
- The audit event contract, its closed vocabularies, and stored records are unchanged.

## Acceptance Criteria
- `rg -n 'build_write_audit_fields|AUDIT_PHASES' scripts tests docs` returns no hit.
- `uv run pytest tests/shared/test_write_outcome.py tests/audit_store`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run the focused tests above.

## Documentation Impact
Required: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` cites `AUDIT_PHASES` in `scripts/shared/write_outcome.py` as the source of the `intent` and `completion` phases. Remove that citation and keep the description of the two phases.

## Out of Scope
- Audit emission in `scripts/mcp_servers` and `scripts/agent`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Delete only the two symbols and the prose about them.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170228
- **Related target files**: `scripts/shared/write_outcome.py`, `scripts/audit_store/events.py` (normalization-map docstring line), `tests/shared/test_write_outcome.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

## Verification (adversarial, 2026-12-25)
- Confirmed: only `tests/shared/test_write_outcome.py`, one docstring line in `audit_store/events.py` and one citation in the audit document name them.
- The builder's payload exclusion is not the active control: `validate_event()` enforces `DETAILS_ALLOW_LIST` and the closed vocabularies in `scripts/audit_store/events.py`. Nothing enforced is removed.

# Use one rule for numeric configuration values

## Priority
Medium

## Summary
Configuration loaders disagree on whether an integer is a valid float.

## Background
- `shared/config_field_types.strict_float` widens an int.
- `scripts/audit_store/writer_config.py` accepts an int.
- `scripts/eventbus/config.py` and `shared/config_utils` reject an int for a float key.
- `scripts/db/config.py` reads its path keys with plain `cfg.get`, outside the shared field-type errors.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed for the EventBus loop and both `config_utils` accessors; `strict_float` and `writer_config` already accept an int.
- The db path part is a separate type-checking gap, not a float rule; it is kept as its own requirement.

## Problem
`sse_heartbeat_interval = 30` stops the EventBus, while the same form is valid elsewhere.

## Reason for Change
The operator cannot predict which form a file accepts.

## Implementation Intent
Move the loaders onto the shared strict field rules.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `scripts/shared/config_utils.py`
- `scripts/db/config.py`

## Required Changes
- Accept an int for float keys everywhere, keep rejecting bool.
- Report db path type errors with the shared taxonomy.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- An integer literal is accepted for every float key.
- A bool is still rejected.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the documents that state the changed behavior.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Widening (recommended) or rejecting everywhere.

Decision (2026-12-24): Widening adopted.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115029
- **Related target files**: `scripts/eventbus/config.py`, `scripts/shared/config_utils.py`, `scripts/db/config.py`

# Give each configuration default a single owner

## Priority
Low

## Summary
Several defaults are written in two or three places.

## Background
- `scripts/eventbus/config.py` states each default on the dataclass and again as a `data.get` fallback; `config/eventbus.toml` restates them.
- `pending_timeout_minutes = 10` is in `agent/config_dataclasses.py` and `shared/mcp_dedup_config.py`.
- The terminate timeout `5.0` is a constant in `agent/http_lifecycle.py` and a literal default in `agent/http_lifecycle_process_terminator.py`.
- `scripts/audit_store/writer_config.py` already takes its defaults from constants.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed; the EventBus fallbacks currently equal the dataclass defaults, so this is drift risk only, with no present defect.
- The `toml` restatement is operator configuration and is out of scope.

## Problem
Changing one copy silently leaves the others.

## Reason for Change
The copies can drift without any check.

## Implementation Intent
Keep one definition per default and refer to it.

## Target Files or Areas
- `scripts/eventbus/config.py`
- `scripts/agent/config_dataclasses.py`
- `scripts/shared/mcp_dedup_config.py`
- `scripts/agent/http_lifecycle_process_terminator.py`

## Required Changes
- Remove the duplicated literals.

## Constraints
- No default value changes.

## Acceptance Criteria
- Each listed default has one definition and unchanged values.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None unless a document names the defining module.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115030
- **Related target files**: `scripts/eventbus/config.py`, `scripts/agent/config_dataclasses.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/agent/http_lifecycle_process_terminator.py`

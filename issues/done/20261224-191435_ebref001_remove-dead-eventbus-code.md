# Event Bus keeps unused helpers, a write-only counter, and a compatibility parameter

## Priority
Low

## Summary
Remove dead Event Bus code and use the existing DLQ record builder.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`unauthorized_response`, `app_get_broker`, `_OPTIONAL_CONFIG_KEYS`, and `_build_dlq_record` are never referenced by production code, while `scripts/eventbus/dlq.py` builds `DlqEventRecord` inline twice with the same fields as the unused builder. `_active_db_users` with its bump and release functions is written and never read by production. `sweep_expired_authorizations()` keeps an unused `app` parameter for signature compatibility.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Delete the unused symbols, call the builder from both record sites, drop the parameter, and adjust tests to observe state directly.

## Target Files or Areas
- `scripts/eventbus/auth.py`
- `scripts/eventbus/route_helpers.py`
- `scripts/eventbus/config.py`
- `scripts/eventbus/dlq.py`
- `scripts/eventbus/db_conn.py`
- `scripts/eventbus/authz_ttl.py`
- `docs/24_eventbus/eventbus_08_reference_api.md`

## Required Changes
- Remove the unused symbols and the parameter.
- Use `_build_dlq_record()` in the reconcile and rebuild paths.
- Update tests and the reference document.

## Constraints
- DLQ file bytes, health and metrics output, and shutdown refusal must not change.

## Acceptance Criteria
- The removed names appear in no file under `scripts/eventbus/` or `docs/`.
- Event Bus tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/eventbus/` and `tests/deploy/test_setup_services_eventbus.py`.

## Documentation Impact
Remove the rows from `eventbus_08_reference_api.md`.

## Out of Scope
- `reset_window_state()`, which is the test reset seam.
- `get_consumer_offset`, `get_outbox_state`, and `EventBroker.slow_consumer_count`: only tests read them, but removing them would copy their SQL or logic into six test files (rejected on adversarial review).
- Delivery, retention, and authorization behavior.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191435
- **Related target files**: `scripts/eventbus/auth.py`, `scripts/eventbus/route_helpers.py`, `scripts/eventbus/config.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/db_conn.py`, `scripts/eventbus/authz_ttl.py`, `docs/24_eventbus/eventbus_08_reference_api.md`

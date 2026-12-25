# Make resolve_store create the new dedup store from the deployed config

## Priority
Medium

## Summary
`resolve_store` stamps the new store with the default config fingerprint, so a deployment with a non-default `[dedup]` value cannot open it.

## Background
The store records a fingerprint of `db_path`, retention, pending timeout, lease and attempts; servers refuse a different one (`identity_mismatch`).

## Problem
- `resolve_store(db_path)` builds `DedupStore(str(resolved))` without a config, so `_effective_config` uses default retention and pending timeout.
- Reproduced with `lease_seconds = 60`: after `resolve_store`, `open_dedup_store` raises `identity_mismatch`, and a second `resolve_store` refuses with `healthy`.
- The `identity_mismatch` message in `_classify_existing` tells the operator to use `resolve_store`, while `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` says to correct the config instead.

## Reason for Change
The recovery runbook leaves such a deployment unable to start side-effecting tools. The shipped config files use the defaults, so it is latent today.

## Implementation Intent
Let resolution take the validated `DedupStoreConfig` and use it for the new store; make the refusal message match db_09.

## Target Files or Areas
- `scripts/shared/mcp_dedup.py`
- `tests/shared/test_mcp_dedup_identity.py`
- `docs/41_db/db_08_active_databases.md`

## Required Changes
- Accept a `DedupStoreConfig` in `resolve_store` and create the store with it.
- Correct the `identity_mismatch` message.
- Update the operator runbook call.

## Constraints
A healthy store still refuses resolution. Fail-closed classification and the archive step are unchanged.

## Acceptance Criteria
- With non-default `[dedup]` values, resolve then open succeeds.
- The `identity_mismatch` message points to the config, not to `resolve_store`.

## Testing Expectations
`uv run pytest tests/shared tests/mcp_servers tests/integration/test_call_state_matrix_across_processes.py`, ruff, mypy, then `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Runbook in db_08: how to pass the config.

## Out of Scope
- Fingerprint fields.
- Schema.

## Dependencies
`plans/20261225-203132_testgap001_companion-tests-indirect-coverage.md` adds tests for `mcp_dedup_claim` only; no order needed.

## Unresolved Questions
Whether `resolve_store(db_path)` must keep working without a config. Recommended: make the config required (no production caller; `rg resolve_store scripts tools deploy`).
Decision: the config is required and replaces `db_path`. Verification: the probe must open with the config, or a first initialization is still stamped with defaults; it must re-raise `identity_mismatch` so that a drifted config is never resolvable. `tests/shared/test_execution_snapshot.py` also calls `resolve_store`.

## AI Implementation Instruction
Do not weaken any refusal.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `docs/41_db/db_08_active_databases.md`

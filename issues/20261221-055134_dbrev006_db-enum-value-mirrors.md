# Stop hand-mirroring canonical enum values inside scripts/db

## Priority
Low

## Summary

`scripts/db/session_consistency.py` and `scripts/db/episodic_retention.py` keep hand-written copies of the event-type, resolution-state, and relation-type value sets whose canonical definitions live in `scripts/agent/memory/enums.py` and `scripts/db/schema_sql.py`'s DDL CHECK constraints, with no test that detects drift.

## Background

`scripts/db/session_consistency.py` defines `_EVENT_TYPE_VALUES`, `_RESOLUTION_STATE_VALUES`, and `_RELATION_TYPE_VALUES` under the comment that the "enums themselves live in `agent/memory/enums.py`" and that the import-layer contract forbids `db` → `agent`, so the counters read the same literals from the db side. `scripts/agent/memory/enums.py` defines `ResolutionState`, `RelationType`, and the event-type enum as the canonical members; `scripts/db/schema_sql.py`'s DDL carries a third copy in the `CHECK (event_type IN (...))` and `CHECK (resolution_state IN (...))` constraints. `scripts/db/episodic_retention.py` carries a matching hand-written `_EXPIRING_STATES = ("resolved", "verified")` tuple feeding the protection SQL. The db layer cannot import the agent enums: `PYTHONPATH=scripts uv run lint-imports` reports `Contracts: 10 kept, 0 broken` including the contract that `db` must not import from `agent`, `mcp_servers`, or `rag`. The schema-fingerprint gate (`shared/schema_fingerprint`, used by `create_schema.py` and `rag_consistency_queries.py`) pins DDL text against the recorded manifest, so it detects a schema change, not a divergence between the DDL literals, the db tuples, and the agent enum members. No test under `tests/db` compares those tuples against `agent.memory.enums` members.

## Problem

Adding or renaming an event type or resolution state in the agent layer silently changes what the db layer classifies as valid, protected, or deletable: the consistency checks would reject a legitimate new value while the retention rule keeps using stale eligibility, with no failing test to surface it.

## Reason for Change

The duplication is a consequence of the import-layer contract, not a design choice with a recorded owner decision; the alternative the contract already supports — a shared leaf module — is exactly what `shared/vector_validation.py` demonstrates for the embedding contract.

## Implementation Intent

Move the canonical value sets into a `shared/` leaf module that both layers import (the db layer already imports `shared.config_utils`, `shared.schema_fingerprint`, and `shared.vector_validation`; the agent layer may import `shared`), and have `session_consistency.py`, `episodic_retention.py`, `schema_sql.py`'s DDL generation, and `agent/memory/enums.py` derive from it. If the value sets must stay in the agent layer, add a drift test in `tests/db` that asserts the db tuples equal the enum member values.

## Target Files or Areas

- `scripts/db/session_consistency.py` (`_EVENT_TYPE_VALUES`, `_RESOLUTION_STATE_VALUES`, `_RELATION_TYPE_VALUES`)
- `scripts/db/episodic_retention.py` (`_EXPIRING_STATES`)
- `scripts/db/schema_sql.py` (the `CHECK` constraint literals)
- `scripts/agent/memory/enums.py` (canonical members)
- `scripts/shared/` (leaf module under the shared-constants route)
- `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`

## Required Changes

- One of the three copies is derived from the other, or a test fails when the agent enum members and the db tuples diverge.
- The schema fingerprint manifest is regenerated if the DDL text is generated from the shared values (`registry/manifests/db_schema_versions.yaml`).

## Constraints

- The db → agent import prohibition must stay kept (`lint-imports`); a shared leaf import is the contract-legal route.
- DDL text changes re-enter the schema fingerprint gate and require the manifest update and the deployment schema gate to be considered.
- Current behavior is identical today — the three copies match — so the fix is drift protection, not a behavior change.

## Acceptance Criteria

- Either the db tuples are constructed from the shared constants, or a test comparing them to `agent.memory.enums` members exists and fails under a deliberate mismatch.
- `tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py` stay green; `PYTHONPATH=scripts uv run lint-imports` reports no broken contracts.

## Testing Expectations

Targeted pytest on `tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py`, plus `PYTHONPATH=scripts uv run lint-imports` once. No full-suite run.

## Documentation Impact

`docs/41_db/db_01`'s shared-leaf vocabulary note may need the new module named; `skills/DESIGN.md` Shared Vocabulary rows if the shared module becomes the contract home.

## Out of Scope

- Whether the consistency checks themselves are correct (covered by `issues/done/20261104-143443_sessmoke001_atomic-session-smoke-test.md` and the `20261214` session review batch).
- `scripts/db/rag_consistency_queries.py`'s probe typing, covered by the `memc`/`ragrem` embedding work.

## Dependencies

- `plans/done/20261207-065349_ragrem009_rag-embedding-validation.md` (landed) — the precedent for putting a cross-layer value contract in a `shared/` leaf module.
- `plans/done/20261110-095137_adrrev005_schema-fingerprint-unify.md` (landed) — the fingerprint gate any DDL-text change must pass.

## Unresolved Questions

- Shared-leaf module versus agent-layer ownership plus a drift test is a route choice (`Needs confirmation`, owner decision); the review prefers the shared leaf because all three copies already sit below or beside it.

## AI Implementation Instruction

Pick the route first; the shared-leaf route requires regenerating the schema manifest, so do not edit `schema_sql.py` text before the fingerprint step is planned.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055134
- **Related target files**: `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py`

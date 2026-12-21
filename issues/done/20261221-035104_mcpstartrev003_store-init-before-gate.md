# Decide whether the posture gate runs before dedup store side effects

## Priority
Medium

## Summary

`run_http` bootstraps the dedup store — which creates the shared store file, stamps the initialization marker, and persists WAL into the database header — before `_enforce_startup_posture_gate()` can refuse the startup. A server whose posture check fails has already mutated shared store state, and a later `resolve_store` then reads the surviving marker as an unexpected `lost` classification.

## Background

`run_http`'s order is: config isolation → `configure_dedup` → `configure_control` → reconciliation policies / audit reconcilers → audit client → retry and preview policy → `self._enforce_startup_posture_gate()` → uvicorn. `scripts/shared/mcp_dedup.py` `DedupStore.__init__` runs `Path(self._db_path).parent.mkdir(...)`, `sqlite3.connect(...)` (creates the file when absent), `self._classify_or_create()` (which can run first initialization and stamp the marker), then `self._conn.execute("PRAGMA journal_mode = WAL")`, documented as persisting into the database header. An instrumented launcher-equivalent run recorded the event order `store_open, store_open, gate:shell-mcp:validated=True`. The inline comment in `server.py` states the eager bootstrap "before the posture gate and before any socket exists" as intent, and mcpstartup002's fix required eager initialization; but no issue or doc records that a gate refusal can already have created/initialized the shared store. `/opt/llm/logs/cicd-mcp.log` shows a real `refusing to bind` gate refusal line.

## Problem

A refused startup mutates shared state that store-resolution semantics depend on (an absent file with a surviving marker classifies as `lost`), and startup diagnostics do not tell the operator the store was already touched.

## Reason for Change

Fail-fast startup should not leave side effects behind unless the ordering is a recorded decision; the eager-bootstrap decision (mcpstartup002) never weighed the store side effect against a later gate refusal.

## Implementation Intent

Decision first: either move `_enforce_startup_posture_gate()` ahead of the dedup and control bootstrap (keeping eager initialization itself, satisfying mcpstartup002, while a refused posture creates no store state), or record explicitly in `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` that a gate refusal can already have initialized the store, so the marker read is expected behavior.

## Target Files or Areas

- `scripts/mcp_servers/server.py` (`run_http` ordering)
- `scripts/shared/mcp_dedup.py` (`_classify_or_create` semantics, reference)
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

## Required Changes

- A recorded decision naming the chosen route.
- Route gate-first: the gate call precedes `configure_dedup`/`configure_control` and a test asserts no store file is created when the gate refuses. Route record: docs state the side effect and its marker consequence.

## Constraints

- Eager bootstrap stays (mcpstartup002's fix must not regress into lazy fail-open).
- Config isolation before the gate (`issues/done/20261219-215125_mcpstartrev001_config-error-semantics.md` landed semantics) unchanged if ordering shifts.
- Gate duplication handling belongs to issues/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md; sequence the two changes deliberately (gate count and gate position interact).

## Acceptance Criteria

- Either the gate refuses before any store side effect (test-proven), or docs state the accepted side effect.

## Testing Expectations

Targeted pytest: a gate-refusal scenario asserting (or documenting) store-file state. No full-suite run.

## Documentation Impact

`mcp_02_02_startup-modes-and-health.md` either states the ordering rule or the accepted side effect.

## Out of Scope

Store lease/classification logic changes; control token behavior; what uvicorn does after the gate.

## Dependencies

- `issues/done/20261107-132027_mcpstartup002_dedup-init-fail-open.md` (landed) — the eager-bootstrap constraint this must respect.
- `issues/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md` (gate count) and `issues/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md` (handle count) — all three issues touch the same `run_http` bootstrap block; sequence the changes deliberately.

## Unresolved Questions

- Whether the eager-before-gate ordering was ever reviewed for store side effects (`Needs confirmation`, owner decision this issue records).

## AI Implementation Instruction

Decision issue first (docs/decision entry), then the small ordering edit if gate-first is chosen. Keep the inline comments truthful to the final order.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-035104
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/shared/mcp_dedup.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

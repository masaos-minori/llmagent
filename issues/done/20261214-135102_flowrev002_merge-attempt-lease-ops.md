# Put the attempt and lease domain in one module

## Priority
Medium

## Summary
The `attempts` table is written by two modules that sit one import apart: `scripts/agent/workflow/attempt_ops.py` (2081 B: `get_owner_id()`, `lease_expires_from()`, `finish_attempt()`) and `scripts/agent/workflow/idempotency_ops.py` (3954 B: `_validate_lease_duration()`, `is_event_processed()`, `begin_stage_if_new()`), which imports the first two helpers from the second file's perspective (`from agent.workflow.attempt_ops import get_owner_id, lease_expires_from`). Consolidate the attempt-start, lease-stamp, and attempt-finish path into one module and update the three docs that name `idempotency_ops.py::begin_stage_if_new()`.

## Background
- `scripts/agent/workflow/idempotency_ops.py:9` imports `get_owner_id` and `lease_expires_from` from `agent.workflow.attempt_ops`. Those two functions have no other production user: `rg "attempt_ops" scripts` shows `idempotency_ops.py`, the `state_store.py` import block, and `state_store.py:111` (`attempt_ops.finish_attempt`) as the only production references.
- `begin_stage_if_new()` is the sole writer of `attempts` rows: `docs/41_db/db_02_architecture_and_schema-schema-reference.md` states "Both columns are written in the same transaction that inserts the attempt row by `agent/workflow/idempotency_ops.py::begin_stage_if_new()` — the sole writer of `attempts` rows", and `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` repeats it at line 170. `finish_attempt()` is the sole writer that closes those rows (`state_store.py:111`, called from `workflow_engine.py:412,424,432,443,452`).
- Lease semantics are split across three places: `_validate_lease_duration()` (idempotency_ops) rejects a non-positive or non-int duration, `lease_expires_from()` (attempt_ops) converts duration to a `lease_expires_at` string, and `workflow_engine.py:_LEASE_MARGIN_SEC = 30` supplies the margin. One row's lease contract is therefore read by jumping between two modules and the engine.
- Production entry is a single chain: `WorkflowEngine.run_stage` -> `StateStore.begin_stage_if_new()` (docstring: "Delegates to idempotency_ops.begin_stage_if_new") -> `idempotency_ops.begin_stage_if_new()`. The engine never imports `attempt_ops` or `idempotency_ops` directly.
- `is_event_processed()` is called internally by `begin_stage_if_new()` and by tests (`tests/agent/workflow/test_workflow_engine.py:16`, `tests/agent/workflow/test_workflow_state_store.py:22`).
- Size context (`wc -c`): the two modules total 6035 B, which is smaller than `tool_call_state_ops.py` (12540 B) alone, and far below the 32768 B ceiling enforced by `tools/check_module_size.py`.
(Explicit in code, Confidence: High.)

## Problem
The split does not separate responsibilities; it separates one table's lifecycle by accident of history. A reader tracing "how does an attempt start, get a lease, and end" must open two modules plus the engine, and a change to lease rules (for example a renewal, a different margin, or a new lease-validating check) must be applied in both modules in the correct order. `attempt_ops.py` is also misleadingly named as the attempt CRUD module while the actual attempt insert lives in the other file: `wfaudit009` recorded that coupling as a maintenance trap; its "change together" comment has since been removed (no such text remains in `scripts/agent/workflow/`, verified 2026-12-16), so the coupling is now undocumented rather than annotated.
The docs are pinned to the current split: three documents name `idempotency_ops.py::begin_stage_if_new()` as the sole `attempts` writer, so any future move of that function silently invalidates three normative statements unless they are updated in the same change.

## Reason for Change
`wftaskapi001` already consolidated the task-persistence side (`StateStore` task methods are thin delegates to `task_ops`). The attempt/lease side is the remaining half of the same consolidation, and it is the half that carries the lease invariant documented in ADR `adr_02_02_001`.

## Implementation Intent
Move `begin_stage_if_new()`, `_validate_lease_duration()`, and `is_event_processed()` from `idempotency_ops.py` into `attempt_ops.py`, delete `idempotency_ops.py`, and keep every function name, signature, return value, and transaction behavior unchanged. `StateStore.begin_stage_if_new()` keeps its name and keeps delegating, now to one module. Update the three docs that name the deleted path. The alternative the maintainer may prefer is the mirror move (lease helpers into `idempotency_ops.py`, delete `attempt_ops.py`); record the choice, do not leave both modules.

## Target Files or Areas
- `scripts/agent/workflow/attempt_ops.py`
- `scripts/agent/workflow/idempotency_ops.py` (delete)
- `scripts/agent/workflow/state_store.py` (import block, delegate targets, docstrings)
- `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` (importers of `idempotency_ops`, verified 2026-12-16: `test_workflow_state_store.py:22`, `test_workflow_engine.py:16`, `test_workflow_status_vocabulary.py:22`, `test_workflow_stage_persistence.py:12`, `test_state_store.py:416`; `test_stale_recovery_lease.py:292` imports only `attempt_ops`, which survives, so it needs no repoint), `registry/manifests/agent_api.yaml` (lines 2387, 2392, regenerated)
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

## Required Changes
- Relocate the attempt-start insert, its lease validation, and its event check into the module that also owns `finish_attempt()`.
- Delete the emptied module and drop it from the `state_store.py` import block; update the "Delegates to ..." docstrings.
- Repoint the five test files that import the deleted module path (list in Target Files), including the string patch target `patch("agent.workflow.idempotency_ops.get_owner_id", ...)` at `tests/agent/workflow/test_workflow_state_store.py:245`, which must become `agent.workflow.attempt_ops.get_owner_id` (the call then resolves inside the surviving module), and the stale `idempotency_ops INSERT` comment at `tests/agent/workflow/test_workflow_status_vocabulary.py:31`.
- Update the ADR Implementation References list and the two narrative docs so the named sole-writer path matches the new module.
- Regenerate the agent reference manifest.

## Constraints
- `begin_stage_if_new()` must keep its `begin_immediate` transaction shape and its "no explicit `commit()`" behavior; the lease stamp and the insert must stay in one transaction (ADR `adr_02_02_001` INV covering `owner_id`/`lease_expires_at`).
- `owner_id` and `lease_expires_at` must stay NOT NULL and `lease_expires_at` must keep the `Z` format that `state_store._classify_running_attempts()` parses.
- No schema change and no `db/schema_sql.py` change in this issue.
- Editing the ADR requires keeping `uv run python tools/check_adr_invariant_matrix.py` and `check_adr_reference.py` green: only the Implementation References path changes, no invariant text.
- Keep `finish_attempt()`'s status-vocabulary guard behavior; the guard's duplication is `issues/20261214-135103_flowrev003_single-status-write-guard.md`.

## Acceptance Criteria
- One module in `scripts/agent/workflow/` writes the `attempts` table start and finish paths, and `rg "idempotency_ops" scripts tests docs` returns no live reference.
- `StateStore.begin_stage_if_new()` and `StateStore.finish_attempt()` signatures and behavior are unchanged, and `WorkflowEngine` is untouched.
- All three docs name the surviving module as the sole `attempts` writer, and the ADR Implementation References block matches the source.
- `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/generate_reference_table.py --check` all pass.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_status_vocabulary.py` first (these are the lease and status assertions), then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: make `lease_expires_from()` return the legacy `datetime('now')` format and confirm `tests/agent/workflow/test_stale_recovery_lease.py` fails.
- `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, then the ADR and reference-table gates.

## Documentation Impact
Update required in three places: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` Implementation References entry, `docs/41_db/db_02_architecture_and_schema-schema-reference.md` sole-writer sentence, and `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` line 170 stamping sentence. Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` from `registry/manifests/agent_api.yaml`.

## Out of Scope
- Merging `artifact_ops.py` (`flowrev001`).
- Deduplicating the status-vocabulary guard (`flowrev003`) and the strict-int validators (`flowrev004`).
- Consolidating the ISO timestamp format (`flowrev005`).
- Any change to lease duration configuration or lease renewal.

## Dependencies
- Sequence with `issues/20261214-135101_flowrev001_merge-artifact-ops-module.md`: both edit the `state_store.py` import block and the same generated manifest; land one, then rebase the other.
- Builds on `issues/done/20261107-203222_wfaudit009_test-only-state-helpers.md` (resolved: the "change together" comment was removed on the idempotency insert; re-verify the current source before moving code).

## Unresolved Questions
- Needs confirmation: whether the `processed_events` / `attempts` pairing deserves its own module boundary for a stated reason (no doc or rule records one today). If the owner's reason is "the idempotency check is a separate concern from attempt CRUD", this issue should close as wontfix and instead record that boundary in `docs/23_agent/agent_03_03_...`.
- Needs confirmation: whether any operator runbook or `deploy/` script references `agent.workflow.idempotency_ops` by module path. `rg` over `scripts`, `tests`, and `docs` found none; `deploy/` and `registry/` were surveyed on 2026-12-16: `deploy/` has no reference; `registry/manifests/agent_api.yaml` does (regenerated by the reference-table tool). Resolved for `deploy/`.

## AI Implementation Instruction
Move code, do not redesign it: same names, same signatures, same transaction boundaries. Update the three docs that name the deleted module path in the same commit as the move, then run the ADR gates and the reference-table check before reporting.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135102
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/idempotency_ops.py`, `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

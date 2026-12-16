# Merge the one-function `artifact_ops` module into its only caller

## Priority
Low

## Summary
`scripts/agent/workflow/artifact_ops.py` (1016 B) holds exactly one function, `record_artifact()`, and its only production user is the `StateStore.record_artifact()` facade method in the same package. Fold that function into `state_store.py` (or `task_ops.py`, which already owns the artifact's parent table writes) and delete the module, keeping the public `StateStore` method and the `ArtifactRef` return contract unchanged.

## Background
- `scripts/agent/workflow/artifact_ops.py` contains one public function, `record_artifact(db, task_id, stage_id, uri, workflow_id=None, attempt_number=None) -> ArtifactRef`: it builds `artifact_id = str(uuid.uuid4())`, stamps `created_at` through `shared.json_utils.now_iso`, INSERTs one row into `artifacts`, commits, and returns `ArtifactRef`.
- Production call graph (one path only): `workflow_engine.py:454` calls `self._store.record_artifact(...)`; `state_store.py:19` imports `artifact_ops` and `StateStore.record_artifact()` (lines 193-205) delegates to it, with the docstring note "Delegates to artifact_ops.record_artifact; that function commits". `rg "artifact_ops|record_artifact" scripts` returns no production caller outside those three sites.
- Tests import the private module directly in two files (verified 2026-12-16; the first draft listed only the first): `tests/agent/workflow/test_workflow_stage_persistence.py:10` (`from agent.workflow.artifact_ops import record_artifact`; tests at lines 93 and 111) and `tests/agent/workflow/test_workflow_state_store.py:20` (tests at lines 307 and 315-316; `test_store_facade_record_artifact_delegates` compares the facade against the ops function, so its premise disappears when the function is absorbed and it must be rewritten, not just repointed).
- `registry/manifests/agent_api.yaml:2365-2368` registers `scripts/agent/workflow/artifact_ops.py` / `record_artifact`; it is regenerated, not hand-edited.
- Size census for `scripts/agent/workflow/`: `artifact_ops.py` 1016 B, `__init__.py` 1209 B, `validate.py` 1794 B, `attempt_ops.py` 2081 B, `models.py` 3527 B, `idempotency_ops.py` 3954 B, `task_ops.py` 6196 B, `workflow_loader.py` 7727 B, `tool_call_state_ops.py` 12540 B, `workflow_engine.py` 19079 B, `state_store.py` 19095 B. `artifact_ops.py` is the only sub-2KB single-function ops module in the package (`validate.py`, 1794 B, is also under 2 KB but is a deploy-gate CLI, not an ops module, and is not a merge candidate).
- `tools/check_module_size.py` reports "ALL OK - every scripts/ module is at most 32768 B", so absorbing 1016 B into `state_store.py` (19095 B) stays far inside the ceiling.
- `agent.workflow.__init__` does not re-export `record_artifact`, so the module path is not part of the package's documented public API; `docs/23_agent/agent_14_reference-api-subpackages-generated.md` renders it from `registry/manifests/agent_api.yaml`.
(Explicit in code, Confidence: High.)

## Problem
A whole module exists to serve one method of one class. The call chain is `WorkflowEngine` -> `StateStore.record_artifact()` -> `artifact_ops.record_artifact()`, so the module adds an import, a file, and a second docstring to maintain without adding a boundary: `artifact_ops.py` knows the `artifacts` table and `StateStore` also knows it. The tests importing the private function rather than the facade also make the private module look like a public seam.

## Reason for Change
The task's size rule (consider consolidating files at or under 2 KB) points at exactly one candidate in this package, and it is this one. Consolidating while `StateStore.record_artifact()` is the single production entry point is the cheapest moment to do it.

## Implementation Intent
Move the body of `record_artifact()` into `StateStore.record_artifact()` as the facade's own implementation (or, if the maintainer prefers keeping ops-style module functions, into `task_ops.py`, which already owns `tasks`/`attempts`-adjacent writes and `_scalar_count`), delete `artifact_ops.py`, and repoint `tests/agent/workflow/test_workflow_stage_persistence.py` to the facade method. Keep the insert columns, the commit behavior, and the returned `ArtifactRef` fields identical.

## Target Files or Areas
- `scripts/agent/workflow/artifact_ops.py` (delete)
- `scripts/agent/workflow/state_store.py` (absorb, or `scripts/agent/workflow/task_ops.py`)
- `tests/agent/workflow/test_workflow_stage_persistence.py`, `tests/agent/workflow/test_workflow_state_store.py`
- `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

## Required Changes
- Relocate the `record_artifact` insert and return construction into the facade method that already delegates to it.
- Delete `artifact_ops.py` and remove `artifact_ops` from the `state_store.py` import block.
- Repoint the test imports in both test files to the facade and keep the artifact tests (`with workflow_id and attempt_number`, `null fields by default`, `test_record_artifact`) asserting the same rows; fold `test_store_facade_record_artifact_delegates` into them, since no separate ops function remains to compare against.
- Re-render the generated agent reference block from the manifests.

## Constraints
- `StateStore.record_artifact()` signature and return type stay unchanged; `WorkflowEngine`'s call site must not change.
- The insert must keep committing on its own, as today.
- `ArtifactRef` stays in `agent.workflow.models`; do not move DTOs in this change.
- `tools/check_module_size.py` must stay green, and `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept.
- Do not fold `attempt_ops.py` or `idempotency_ops.py` here; that is `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md`.

## Acceptance Criteria
- `scripts/agent/workflow/` contains no `artifact_ops.py`, and `rg "artifact_ops" scripts tests docs` returns no live reference.
- `StateStore.record_artifact()` is the only `artifacts` insert writer, and its behavior is byte-identical (same columns, same `created_at` source, same commit).
- `tests/agent/workflow/test_workflow_stage_persistence.py` and `tests/agent/workflow/test_workflow_state_store.py` pass against the facade method, and `rg "artifact_ops" registry` returns no match after regeneration.
- `uv run python tools/generate_reference_table.py --check` reports no manifest or doc-block drift.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py tests/agent/workflow/test_workflow_state_store.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: break the relocated insert (drop `attempt_number`) and confirm the artifact tests fail.
- `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, and `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Update required: regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` through `uv run python tools/generate_reference_table.py --manifests --type agent` so the `artifact_ops.py` row disappears. No narrative doc describes `artifact_ops.py` today, so no prose change is expected beyond that regeneration.

## Out of Scope
- Changing which stage writes artifacts or adding artifact reads.
- Consolidating `attempt_ops.py` with `idempotency_ops.py` (separate issue).
- Splitting `state_store.py` or `workflow_engine.py`, which are the large modules in this package.

## Dependencies
- `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md` edits the same `state_store.py` import block; land either one first and rebase the other's import edit onto it.

## Unresolved Questions
- Needs confirmation: whether the one-module-per-workflow-table layout in `scripts/agent/workflow/` is a deliberate convention the owner wants kept even for a single-function module. No doc or rule states it; if the owner confirms the layout is intentional, this issue closes as wontfix and the module stays.

## AI Implementation Instruction
Absorb the function into the facade method that already delegates to it, delete the module, and repoint the two artifact tests to `StateStore.record_artifact()`. Do not touch the `WorkflowEngine` call site. Regenerate the reference manifest and run `--check` before reporting completion.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135101
- **Related target files**: `scripts/agent/workflow/artifact_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/task_ops.py`, `tests/agent/workflow/test_workflow_stage_persistence.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

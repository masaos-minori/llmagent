## Goal
- Modify: define `check_routing_safety_tiers` here and drop its import.

## Scope
**Release unit**: routing-drift-merge
- One file: `scripts/agent/startup_validation.py`.

## Assumptions
- Dated inventory records keep the old path as history.
- Shared manifest, table and baseline edits with other Plans are compatible.

## Design decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the module under `services/`.
- Choice: A, approve.
- Reason: the function is one startup check used only by the pipeline, which already keeps its sibling check helper for component mandatoriness in the same file. It reads the live registry and returns messages; the severity decision is already in the pipeline, so the split separates nothing. The merged module is about 16 KB of 32768 B.
- Rejected option B: it would be preferable if another caller, such as a reload path, used the check; none does.
- Import graph (checked in Step 3): fan-in 1, no cycle; the moved function's imports (`agent.context`, a lazy `shared` import) are already allowed in the target. Consumer scan (`rg`, checked in Step 3): one production importer, two test importers (target rows), patch targets that name the function in the pipeline module (reference row), manifest, generated tables, docstring, baseline and one document (target rows). The logger of the removed module has no use and no patch: not moved. Fallout check: no inventory or pinned count changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/startup_validation.py`
### Procedure
- Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-004; `scripts/agent/startup_validation.py`).
- Move the function into `scripts/agent/startup_validation.py` (REQ-001).
- Run the Validation plan for `scripts/agent/startup_validation.py` (REQ-004).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/startup_validation.py` after commit and push; deploying is the user's decision.
### Method
- It is the only production importer.
### Details
- It is the only production importer.
- `REQ-001`: `check_routing_safety_tiers` is defined in `startup_validation.py` with unchanged behavior, and `routing_drift.py` no longer exists.
- `REQ-004`: Import layer contracts and the module size limit still pass.

### Companion test files
- `tests/agent/shared/test_startup_validation_pipeline.py`
  - Procedure: Modify: retarget the function-level import section to `agent.startup_validation`.
  - Validation: `uv run pytest tests/agent/shared/test_startup_validation_pipeline.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/services/test_routing_drift.py tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py tests/shared/test_tool_safety_tiers.py`
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/check_module_size.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `routing_drift.py` is gone and `rg -n "services\.routing_drift|services/routing_drift" scripts tests tools registry` prints nothing.
- `AC-4` (REQ-004): `lint-imports` reports 10 kept and `tools/check_module_size.py` passes.

## Out of Scope
- Any change to the check's findings or severity, the stage extraction of the startref014 Issue, other ADR-019 candidates, the dated logging inventory in the shared runtime document, and the dated ADR-019 inventory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261223-002433_startref013_routing-drift-module-merge.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-025605_startref013_routing-drift-module-merge.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124440
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`

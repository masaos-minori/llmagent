## Goal
- Move `check_routing_safety_tiers` into its only production importer and delete `scripts/agent/services/routing_drift.py`.

## Priority
Low

## Scope
- **In-Scope**: Moving the function, deleting the module and its unused logger, retargeting two test files, correcting the two places that cite the path, removing one docstring baseline row and regenerating the manifest and reference tables.
- **Out-of-Scope**: Any change to the check's findings or severity, the stage extraction of the startref014 Issue, other ADR-019 candidates, the dated logging inventory in the shared runtime document, and the dated ADR-019 inventory.
- **Dependencies**: The startref014 Issue edits the same module and is planned after this one. Other Plans regenerate the same manifest and tables; regenerate again in whichever lands later.

## Background
ADR-019 lists `scripts/agent/services/routing_drift.py` as a candidate with `agent/startup_validation.py` as the target and requires an owner decision for each candidate. An earlier Issue about removing the check itself was closed without removing it.

## Problem
The module holds one function, and `startup_validation.py` is its only production importer. The module also declares a logger that nothing uses.

## Reason for Change
The merge removes an indirection for a one-function module under the accepted small-file policy.

## Implementation Intent
Move the function next to the other check helpers and retarget imports.

## Requirements
- `REQ-001`: `check_routing_safety_tiers` is defined in `startup_validation.py` with unchanged behavior, and `routing_drift.py` no longer exists.
- `REQ-002`: Tests import the function from `agent.startup_validation`, and existing patch targets still resolve.
- `REQ-003`: The documents, docstrings, baseline row, manifest and generated tables no longer cite the removed path, except dated records.
- `REQ-004`: Import layer contracts and the module size limit still pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/services/test_routing_drift.py` | Modify: import `check_routing_safety_tiers` from `agent.startup_validation`. | It imports the removed module. | REQ-002 / AC-2 | `from agent.services.routing_drift import check_routing_safety_tiers` (checked in Step 2) | itself | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify: retarget the function-level import section to `agent.startup_validation`. | It imports the removed module. | REQ-002 / AC-2 | `from agent.services.routing_drift import (` below the `check_routing_safety_tiers` section comment (checked in Step 2) | itself | Verified |
| `scripts/agent/startup_validation.py` | Modify: define `check_routing_safety_tiers` here and drop its import. | It is the only production importer. | REQ-001, REQ-004 / AC-1, AC-4 | `from agent.services.routing_drift import check_routing_safety_tiers` and `for msg in check_routing_safety_tiers(ctx):` (checked in Step 2) | `tests/agent/services/test_routing_drift.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |
| `scripts/agent/services/routing_drift.py` | Delete the module. | Its only content moves. | REQ-001 / AC-1 | Defines `check_routing_safety_tiers` and an unused `logger`; import graph fan-in 1 (checked in Step 3) | `tests/agent/services/test_routing_drift.py` | Verified |
| `scripts/shared/tool_registry.py` | Modify: correct the module docstring that names the removed path. | It cites the removed module. | REQ-003 / AC-3 | Docstring text `agent/startup_validation.py (via agent/services/routing_drift.py)` (checked in Step 2) | N/A: docstring only | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the row of the deleted module. | A row for a missing file is stale. | REQ-003 / AC-3 | Row `agent/services/routing_drift.py` with `missing separator` (checked in Step 2) | N/A: the checker is the test | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | The function moves to another file. | REQ-003 / AC-3 | Entry `name: check_routing_safety_tiers` under `scripts/agent/services/routing_drift.py` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify the generated block by regenerating it. | The function becomes a symbol of a top-level module. | REQ-003 / AC-3 | The generated table of top-level `scripts/agent/` symbols (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify the generated block by regenerating it. | The services row for the function disappears. | REQ-003 / AC-3 | Row for `check_routing_safety_tiers` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: remove `services/routing_drift.py` from the list of modules that log to the agent log. | It names the removed module. | REQ-003 / AC-3 | The logging-port sentence lists `services/routing_drift.py` (checked in Step 2) | N/A: the documentation gates are the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The candidate rule and the approval gate. | REQ-001 |
| `scripts/shared/tool_routing_validation.py` | Provides the comparison that the moved function calls. | REQ-001 |
| `tests/agent/test_startup_validation.py` | Patches the function by its name in the pipeline module and uses the real one in two cases. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `routing_drift.py` is gone and `rg -n "services\.routing_drift|services/routing_drift" scripts tests tools registry` prints nothing.
- `AC-2` (REQ-002): The five startup and routing test files pass.
- `AC-3` (REQ-003): `tools/generate_reference_table.py --check` reports no drift and `tools/run_validation_gates.py` passes.
- `AC-4` (REQ-004): `lint-imports` reports 10 kept and `tools/check_module_size.py` passes.

## Tests
- Existing tests cover the function and the stage that calls it; two import statements change (REQ-002).

## Documentation Impact
The logging list in the startup document and the two generated reference tables change (REQ-003).

## Assumptions
- Dated inventory records keep the old path as history.
- Shared manifest, table and baseline edits with other Plans are compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/services/test_routing_drift.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_validation.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/routing_drift.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/tool_registry.py` | Modify | Low | 3 | High (98% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision: merge approval for this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the module under `services/`.
- Choice: A, approve.
- Reason: the function is one startup check used only by the pipeline, which already keeps its sibling check helper for component mandatoriness in the same file. It reads the live registry and returns messages; the severity decision is already in the pipeline, so the split separates nothing. The merged module is about 16 KB of 32768 B.
- Rejected option B: it would be preferable if another caller, such as a reload path, used the check; none does.

### Analysis
Import graph (checked in Step 3): fan-in 1, no cycle; the moved function's imports (`agent.context`, a lazy `shared` import) are already allowed in the target. Consumer scan (`rg`, checked in Step 3): one production importer, two test importers (target rows), patch targets that name the function in the pipeline module (reference row), manifest, generated tables, docstring, baseline and one document (target rows). The logger of the removed module has no use and no patch: not moved. Fallout check: no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Move the function and delete the module**
   - [ ] Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-004; `scripts/agent/startup_validation.py`).
   - [ ] Change the imports in `tests/agent/services/test_routing_drift.py` and `tests/agent/shared/test_startup_validation_pipeline.py` (REQ-002).
   - [ ] Move the function into `scripts/agent/startup_validation.py` (REQ-001).
   - [ ] Delete `scripts/agent/services/routing_drift.py` (REQ-001).
   - [ ] Correct the docstring in `scripts/shared/tool_registry.py` and remove the row from `tools/check_docstrings_baseline.txt` (REQ-003).
2. **Phase 2: Regenerate, document and verify**
   - [ ] Run `tools/generate_reference_table.py --manifests` for `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-003).
   - [ ] Remove the path from the list in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (REQ-003).
   - [ ] Run the Validation plan for `scripts/agent/startup_validation.py` (REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/startup_validation.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: routing-drift-merge | **Phases**: 1, 2 | **Reason**: test imports, the drift check and the baseline checker fail until both land

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Startup and routing tests | Unit | `uv run pytest tests/agent/services/test_routing_drift.py tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py tests/shared/test_tool_safety_tiers.py` | All pass | 85 passed |
| `registry/`, `docs/` | Drift | `uv run python tools/generate_reference_table.py --check` | No drift | No drift found |
| `scripts/` | Size | `uv run python tools/check_module_size.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Regeneration pulls unrelated symbol changes. → **Mitigation**: Regenerate on a tree that holds only this change and review the diff.
- **Risk**: A patch target on the removed module path is missed. → **Mitigation**: The `rg` acceptance criterion and the mock patch target gate cover it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the check | Completed | — | 20261223-131454 |  |
| 2 | Regenerate and verify | Completed | — | 20261223-131454 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124440_01_tests_agent_services_test_routing_drift.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124440_03_scripts_agent_startup_validation.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-124440_04_scripts_agent_services_routing_drift.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124440_05_scripts_shared_tool_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124440_06_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124440_07_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124440_08_docs_23_agent_agent_13_reference-api-generated.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124440_09_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124440_10_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002433_startref013_routing-drift-module-merge.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025605
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/agent/services/test_routing_drift.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `scripts/agent/startup_validation.py`, `scripts/agent/services/routing_drift.py`, `scripts/shared/tool_registry.py`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes | `tests/agent/services/test_routing_drift.py` | 1 | AC-2 | `tests/agent/services/test_routing_drift.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `tests/agent/shared/test_startup_validation_pipeline.py` | 1 | AC-2 | `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-4 | `tests/agent/services/test_routing_drift.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-004 | Issue Constraints | `scripts/agent/startup_validation.py` | 1, 2 | AC-1, AC-4 | `tests/agent/services/test_routing_drift.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/services/routing_drift.py` | 1 | AC-1 | `tests/agent/services/test_routing_drift.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `scripts/shared/tool_registry.py` | 1 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/23_agent/agent_13_reference-api-generated.md` | 2 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 2 | AC-3 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124440 -->

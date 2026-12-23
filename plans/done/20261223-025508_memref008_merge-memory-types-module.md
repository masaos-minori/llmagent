## Goal
- Move the embedding outcome types into the embedding client that produces them and delete `scripts/agent/memory/types.py`.

## Priority
Low

## Scope
- **In-Scope**: Moving `EmbeddingErrorKind` and `EmbeddingResult`, deleting the module, repointing nine test files, updating the package module list, regenerating the manifest and reference table, and recording the decision in ADR-019.
- **Out-of-Scope**: `enums.py` and `exceptions.py` (several importers), any change to the types' members, and other ADR-019 candidates.
- **Dependencies**: The replref003 Plan and the memref009 Issue edit other parts of the ADR-019 record; the other memory Plans edit some of the same tests and regenerate the same manifest. All are compatible in either order.

## Background
ADR-019 makes a leaf module of 2 KB or less a merge candidate when it has exactly one production importer, subject to an owner decision for each candidate. An earlier memory merge deferred folding `types.py`, `enums.py` and `exceptions.py` into one vocabulary module because of the blast radius. `types.py` has had one production importer since the package re-exports were removed, and ADR-019 has no inventory row for it.

## Problem
Only `embedding_client.py` imports `types.py` in production, and `ingestion.py` already takes the same names through the client.

## Reason for Change
The embedding outcome types belong to the client that produces them.

## Implementation Intent
Move the two types above the client configuration class and delete the module.

## Requirements
- `REQ-001`: `EmbeddingErrorKind` and `EmbeddingResult` are defined in `embedding_client.py` with unchanged members and fields, and `types.py` no longer exists.
- `REQ-002`: No import refers to `agent.memory.types`, and the package docstring no longer lists the module.
- `REQ-003`: The manifest and generated reference table are regenerated, and ADR-019 records the approval and the merge of this candidate.
- `REQ-004`: Behavior is unchanged: memory and integration tests, import layer contracts and the module size limit pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_types.py` | Modify: import the embedding outcome types from `embedding_client` and correct the module docstring path. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_embedding_client.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module (added after this Plan was frozen). | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/agent/test_capacity_monitor.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `tests/integration/test_rag_llm_integration.py` | Modify: import the embedding outcome types from `embedding_client`. | It imports the removed module. | REQ-002 / AC-1 | `from agent.memory.types import` (checked in Step 2) | itself | Verified |
| `scripts/agent/memory/embedding_client.py` | Modify: define the two types here and drop their import. | It is the only production importer. | REQ-001, REQ-004 / AC-1, AC-3 | `from agent.memory.types import EmbeddingErrorKind, EmbeddingResult` (checked in Step 2) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `scripts/agent/memory/types.py` | Delete the module. | Its only content moves. | REQ-001 / AC-1 | Defines `EmbeddingErrorKind` and `EmbeddingResult` only; import graph fan-in 1 (checked in Step 3) | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/__init__.py` | Modify: remove the `types` entry from the module list in the docstring. | It names the removed module. | REQ-002 / AC-1 | Line `types             : Runtime types (EmbeddingResult, EmbeddingErrorKind)` (checked in Step 2) | N/A: docstring only | Verified |
| `registry/manifests/memory_api.yaml` | Modify the manifest by regenerating it. | It lists symbols under the removed path. | REQ-003 / AC-2 | Entries with `file: scripts/agent/memory/types.py` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify the generated block by regenerating it. | It lists symbols under the removed path. | REQ-003 / AC-2 | Rows for `scripts/agent/memory/types.py` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add a per-candidate decision entry for this module under Implementation References. | The Issue requires an inventory record, and the module has none. | REQ-003 / AC-2 | The approved candidate table has no row for `agent/memory/types.py` (checked in Step 2) | N/A: the ADR checkers are the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Takes both names through the client module and needs no change. | REQ-001 |
| `plans/done/20261215-105604_memrev009_merge-small-memory-modules.md` | Records why a vocabulary merge of three modules was deferred. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `types.py` is gone and `rg -n "memory\.types|memory/types\.py" scripts tests tools registry` prints nothing.
- `AC-2` (REQ-003): `tools/generate_reference_table.py --check` reports no drift and `tools/run_validation_gates.py` passes on the edited ADR.
- `AC-3` (REQ-004): The memory, capacity monitor and integration tests pass, `lint-imports` reports 10 kept, and `tools/check_module_size.py` passes.

## Tests
- Existing tests cover both types; only their import lines change (REQ-002, REQ-004).

## Documentation Impact
ADR-019 gets the decision entry, and the generated memory reference table is regenerated (REQ-003).

## Assumptions
- `ingestion.py` keeps working unchanged because it imports both names from `embedding_client`.
- Overlapping edits with other Plans are compatible: they touch other lines, and regeneration is repeated.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_types.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_capacity_monitor.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_llm_integration.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/embedding_client.py` | Modify | Low | 3 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/types.py` | Delete | Low | 3 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Low | 6 | High (91% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision: merge approval for this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge into `embedding_client.py`; (B) reject it and keep `types.py`.
- Choice: A, approve.
- Reason: the two types are the return vocabulary of one component. The client is their only producer and the only production importer of the module, and `ingestion.py` already reads them through the client, so the merge makes the existing access path the only one. The client stays near 9.5 KB, far below the 32768 B gate. The earlier deferral concerned one shared vocabulary module for three files; this merge creates no such module and leaves `enums.py` and `exceptions.py` alone.
- Cost accepted: nine test files change one import each.
- Rejected option B: it would be preferable if a second producer of embedding results existed; none does.

### Analysis
Import graph (checked in Step 3): fan-in 1, fan-out 0, no cycle, and the client imports nothing from the types' former consumers, so no cycle can form. Consumer scan (`rg`, checked in Step 3): one production importer, nine test importers (target rows), manifest and generated rows (target rows), package docstring (target row). No patch target string names the module. Fallout check: no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Move the types, repoint tests and delete the module**
   - [ ] Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-004; `scripts/agent/memory/embedding_client.py`).
   - [ ] Change the imports in `tests/agent/memory/test_memory_types.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/test_capacity_monitor.py`, `tests/integration/test_rag_llm_integration.py` (REQ-002).
   - [ ] Move the types into `scripts/agent/memory/embedding_client.py` (REQ-001).
   - [ ] Delete `scripts/agent/memory/types.py` (REQ-001).
   - [ ] Remove the entry from `scripts/agent/memory/__init__.py` (REQ-002).
2. **Phase 2: Regenerate and record**
   - [ ] Update `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` with `tools/generate_reference_table.py --manifests` (REQ-003).
   - [ ] Add the decision entry to `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (REQ-003).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan for `scripts/agent/memory/embedding_client.py` (REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/memory/embedding_client.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: types-merge | **Phases**: 1, 2 | **Reason**: test imports and the drift check fail until both land

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory`, `tests/agent/test_capacity_monitor.py`, `tests/integration/test_rag_llm_integration.py` | Unit / Integration | `uv run pytest tests/agent/memory tests/agent/test_capacity_monitor.py tests/integration/test_rag_llm_integration.py` | All pass | 388 passed |
| `registry/`, `docs/` | Drift | `uv run python tools/generate_reference_table.py --check` | No drift | No drift found |
| `scripts/` | Size | `uv run python tools/check_module_size.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A test imports the old path and is missed. → **Mitigation**: The `rg` acceptance criterion covers `scripts/` and `tests/`.
- **Risk**: Another memory Plan adds a new import of the old module before this one lands. → **Mitigation**: Re-run the `rg` search at implementation time.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the types | Completed | — | 20261223-130049 |  |
| 2 | Regenerate and record | Completed | — | 20261223-130049 |  |
| 3 | Run validation and deployment check | Completed | — | 20261223-130049 | Validation run; deploy left to the user |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-125530_2_tests_agent_memory_test_memory_layer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_3_tests_agent_memory_test_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_4_tests_agent_memory_test_memory_docs_examples.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_6_tests_agent_memory_test_memory_injection_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_7_tests_agent_memory_test_memory_vec_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_8_tests_agent_test_capacity_monitor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_9_tests_integration_test_rag_llm_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_10_scripts_agent_memory_embedding_client.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-125530_11_scripts_agent_memory_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_12_scripts_agent_memory___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-125530_13_registry_manifests_memory_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-125530_14_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-125530_15_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003122_memref008_merge-memory-types-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025508
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/agent/memory/test_memory_types.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_embedding_client.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/test_capacity_monitor.py`, `tests/integration/test_rag_llm_integration.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/types.py`, `scripts/agent/memory/__init__.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_memory_types.py` | 1 | AC-1 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_injection.py` | 1 | AC-1 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_memory_docs_examples.py` | 1 | AC-1 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_embedding_client.py` | 1 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-1 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/agent/test_capacity_monitor.py` | 1 | AC-1 | `tests/agent/test_capacity_monitor.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/integration/test_rag_llm_integration.py` | 1 | AC-1 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/memory/embedding_client.py` | 1, 2 | AC-1, AC-3 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-004 | Issue Constraints | `scripts/agent/memory/embedding_client.py` | 1, 2 | AC-1, AC-3 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/memory/types.py` | 1 | AC-1 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `scripts/agent/memory/__init__.py` | 1 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `registry/manifests/memory_api.yaml` | 2 | AC-2 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 2 | AC-2 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-2 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-125530 -->

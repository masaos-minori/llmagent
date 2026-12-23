## Goal
- Delete the three memory exception classes that nothing raises or catches.

## Priority
Low

## Scope
- **In-Scope**: Delete `EmbeddingTransportError`, `EmbeddingProtocolError`, `ExtractionError`, and regenerate the manifest and reference.
- **Out-of-Scope**: `MemorySchemaError`, `MemoryStorageError`, `InjectionValidationError`.
- **Dependencies**: N/A: none

## Background
The classes come from an early plan; the embedding client later adopted `EmbeddingResult`.

## Problem
The three classes appear only in their definition, the API manifest, and the generated reference.

## Reason for Change
The published API suggests failure modes a caller could catch.

## Implementation Intent
Delete the classes and regenerate the derived files.

## Requirements
- `REQ-001`: The three classes no longer exist.
- `REQ-002`: The memory API manifest and generated reference list none of them.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/exceptions.py` | Modify: delete the three classes. | Nothing raises or catches them. | `REQ-001` / `AC-1` | `scripts/agent/memory/exceptions.py` `class EmbeddingTransportError`, `class EmbeddingProtocolError`, `class ExtractionError`; `rg` outside work items finds no other user (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `registry/manifests/memory_api.yaml` | Modify the manifest by regenerating it. | Three symbols are removed. | `REQ-002` / `AC-2` | `registry/manifests/memory_api.yaml` `name: EmbeddingTransportError` (checked in Step 2) | N/A: generated | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify the generated block by regenerating it. | Three symbols are removed. | `REQ-002` / `AC-2` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` `ExtractionError` row (checked in Step 2) | N/A: generated | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Reports failures through `EmbeddingResult`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "EmbeddingTransportError|EmbeddingProtocolError|ExtractionError\b" scripts tests docs registry tools` prints nothing.
- `AC-2` (`REQ-002`): `tools/generate_reference_table.py --manifests --check` passes.

## Tests
- `REQ-001`: Existing memory tests pass.
- `REQ-002`: Reference and doc gates.

## Documentation Impact
Required: the generated memory reference is regenerated (`REQ-002`).

## Assumptions
- The manifest and reference are shared with the trimming-stage (memref002) Plan; the generator rebuilds them, so the order does not matter.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/exceptions.py` | Modify | Low | 1 | High (80% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: public names are removed.
- Consumer scan by `rg` over the whole tree outside work items: only the three target rows name the classes.

## Implementation steps
1. **Phase 1: Deletion**
   - [ ] Delete the classes (`REQ-001`; `scripts/agent/memory/exceptions.py`)
2. **Phase 2: Derived files**
   - [ ] Update `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` with `python tools/generate_reference_table.py --manifests` (`REQ-002`)
3. **Phase 3: Verification**
   - [ ] Run the validation plan; `deploy.sh` rsyncs the file, and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/memory/exceptions.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit | `uv run pytest tests/agent/memory` | All pass | 370 passed |
| Reference | Checker | `uv run python tools/generate_reference_table.py --manifests --check` | No drift | No drift found |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: An untracked consumer catches one of the classes. → **Mitigation**: `rg` over the tree and `mypy` show any remaining reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the classes | Completed | — | 20261223-153758 |  |
| 2 | Regenerate the manifest and reference | Completed | — | 20261223-153758 |  |
| 3 | Run validation and deployment check | Completed | — | 20261223-153758 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151900_1_scripts_agent_memory_exceptions.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-151900_2_registry_manifests_memory_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151900_3_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003117_memref003_unused-memory-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015221
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/exceptions.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/memory/exceptions.py` | 1, 3 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `registry/manifests/memory_api.yaml` | 2 | AC-2 | reference check | Explicit in issue |
| REQ-002 | Issue Required Changes | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 2 | AC-2 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151900 -->

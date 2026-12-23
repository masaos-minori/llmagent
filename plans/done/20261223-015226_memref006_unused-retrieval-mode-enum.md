## Goal
- Delete the unused `RetrievalMode` enum, whose values do not match the mode strings the code records.

## Priority
Low

## Scope
- **In-Scope**: Delete the enum, its docstring pointer, and its manifest and reference entries.
- **Out-of-Scope**: `/stats` label wording and the mode strings in `HybridRetriever` and `MemoryServices`.
- **Dependencies**: N/A: none

## Background
`memrev010` deferred this deletion to the `/stats` work, which kept bare strings and added no typed mode.

## Problem
`enums.RetrievalMode` is listed in the manifest and a package docstring, while `last_retrieval_mode` and `get_activation_mode` use other bare strings.

## Reason for Change
A published vocabulary that is wrong invites incorrect use.

## Implementation Intent
Delete the enum (owner decision, see Design).

## Requirements
- `REQ-001`: `RetrievalMode` no longer exists and no docstring points to it.
- `REQ-002`: The memory API manifest and generated reference do not list it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/enums.py` | Modify: delete the `RetrievalMode` class. | It has no consumer. | `REQ-001` / `AC-1` | `scripts/agent/memory/enums.py` `class RetrievalMode(StrEnum)`; `rg` outside work items finds no import (checked in Step 2) | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/shared/__init__.py` | Modify: delete the `RetrievalMode` line of the canonical-sources docstring. | It points to the deleted enum. | `REQ-001` / `AC-1` | `scripts/agent/shared/__init__.py` `- RetrievalMode                     -> agent.memory.enums` (checked in Step 2) | N/A: docstring | Verified |
| `registry/manifests/memory_api.yaml` | Modify the manifest by regenerating it. | A symbol is removed. | `REQ-002` / `AC-2` | `registry/manifests/memory_api.yaml` `name: RetrievalMode` (checked in Step 2) | N/A: generated | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify the generated block by regenerating it. | A symbol is removed. | `REQ-002` / `AC-2` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` `RetrievalMode` row (checked in Step 2) | N/A: generated | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/retriever.py` | Records bare mode strings that stay unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "RetrievalMode" scripts tests docs registry tools` prints nothing.
- `AC-2` (`REQ-002`): `tools/generate_reference_table.py --manifests --check` passes.

## Tests
- `REQ-001`: Existing memory tests and `mypy`.
- `REQ-002`: Reference and doc gates.

## Documentation Impact
Required: the generated memory reference is regenerated (`REQ-002`).

## Assumptions
- The owner decision was adopted under the standing instruction quoted in Design; it is not an individually given approval.
- The manifest and reference are shared with the trimming-stage (memref002) and unused-exception (memref003) Plans; the generator rebuilds them, so the order does not matter.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/enums.py` | Modify | Low | 5 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/shared/__init__.py` | Modify | Low | 1 | High (75% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: a public name is removed.
- **Owner decision** (Issue Unresolved Question: delete, or type the mode strings). Adopted under the owner's written instruction: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" This is not an individually given approval.
  - Delete: **chosen**. No runtime change, no consumer to migrate, and the Issue recommends it as the smaller change.
  - Typed mode: rejected. The two producers use different vocabularies (`fts_only` in the retriever, `fts-only` / `degraded` / `hybrid` in the facade), so one enum would require changing recorded strings or `/stats` labels, which is out of scope.
- Consumer scan by `rg` over the whole tree outside work items: only the target rows.

## Implementation steps
1. **Phase 1: Deletion**
   - [ ] Delete the class and the docstring line (`REQ-001`; `scripts/agent/memory/enums.py`, `scripts/agent/shared/__init__.py`)
2. **Phase 2: Derived files**
   - [ ] Update `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md` with `python tools/generate_reference_table.py --manifests` (`REQ-002`)
3. **Phase 3: Verification**
   - [ ] Run the validation plan; `deploy.sh` rsyncs the file, and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/memory/enums.py`)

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
- **Risk**: A later typed mode needs the name. → **Mitigation**: It can be added with values that match the recorded strings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the enum and its pointer | Completed | — | 20261223-153802 |  |
| 2 | Regenerate the manifest and reference | Completed | — | 20261223-153802 |  |
| 3 | Run validation and deployment check | Completed | — | 20261223-153802 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-152141_1_scripts_agent_memory_enums.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-152141_2_scripts_agent_shared___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-152141_3_registry_manifests_memory_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-152141_4_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003120_memref006_unused-retrieval-mode-enum.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015226
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/enums.py`, `scripts/agent/shared/__init__.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/memory/enums.py` | 1, 3 | AC-1 | `tests/agent/memory/test_memory_types.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes | `scripts/agent/shared/__init__.py` | 1 | AC-1 | memory tests | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes | `registry/manifests/memory_api.yaml` | 2 | AC-2 | reference check | Explicit in issue |
| REQ-002 | Issue Required Changes | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 2 | AC-2 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-152141 -->

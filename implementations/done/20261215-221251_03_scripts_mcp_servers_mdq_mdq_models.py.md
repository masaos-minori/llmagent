## Goal
- Delete the consumer-less `ChunkRecord` TypedDict from `scripts/mcp_servers/mdq/mdq_models.py` in the same commit as the rag `ChunkRecord` deletion (REQ-004).

## Scope
**Release unit**: dead data-DTO removal with the mdq homonym

## Assumptions
- Verified at HEAD 146f02001: `:60` is `class ChunkRecord(TypedDict):` spanning `:60-78` (last field `indexed_at: float | None` at `:78`), and the `TypedDict` import at `:18` (`from typing import ClassVar, Literal, TypedDict`) stays used by `ParsedSection` (`:47`) and the other models. Matches the Plan's recorded evidence exactly.
- Re-verified dead at HEAD 146f02001: the only `scripts/` references to this name are its own declaration and the rag DTO declaration in `scripts/rag/models_data.py:60` (homonym, not an import - `.importlinter:94-116` forbids `mcp_servers.mdq` importing from `rag`), and the TypedDict has no `__all__` entry, test, config, registry, or docs reference naming it.
- The mdq guard `tests/mcp_servers/mdq/test_mdq_model_usage.py:41-56` (`test_every_defined_model_has_a_consumer_in_scripts`, `repo_scan` marker) requires every class defined in this module to have a textual consumer in `scripts/`; the rag homonym is its consumer today, so the rag deletion alone turns it red - the reason this deletion is mandatory here (Plan Problem bullet).
- Owner decision (Plan UNK-01): a rag review unit deleting a declaration in the mdq-owned module is adopted, because the alternative fails a `contract` test in another domain and the deletion is provably dead by the mdq domain's own recorded criterion (`plans/done/20261127-203046_mdqmcp010_mdq-release-readiness.md:96,285`); the guard's masking weakness is recorded as a separate mdq-domain finding.

## Design decisions
- Co-delete with the rag DTO in one commit (Plan Design decision 2): neither deletion alone leaves a consistent state, and reverting the single commit restores both (Plan Reversibility).
- Rename instead of delete - forbidden by the Issue's Constraint (Plan Out-of-Scope): a deletion of this one consumer-less TypedDict is in scope, a rename is not.

## Alternatives considered
- Excluding `scripts/rag/` from the mdq guard's scan - rejected by the Plan (Design decision 2): weakening a `contract` test the mdq domain owns hides the real problem.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`

### Procedure
1. Delete the `ChunkRecord` TypedDict (`:60-78`) in the same commit as seq 02's rag deletions and the `test_dead_data_dtos_not_reintroduced` guard addition (REQ-003, REQ-004, REQ-008).
2. Keep the `TypedDict` import (`:18`) and every other mdq model unchanged (REQ-004); this document edits nothing else in the module.

### Method
- Straight deletion; `uv run pytest tests/mcp_servers/mdq -q` in the same commit confirms the guard green on the reduced model set (Plan Phase 3).

### Details
- The name does not appear in `scripts/mcp_servers/mdq/__init__.py` (`:8` lists submodules only), so no export edit is needed (Plan target-files row evidence).
- `docs/` does not name the mdq `ChunkRecord`; seq 08 deletes only the rag page sections, so no docs follow-up arises from this file.

## Compatibility considerations
- `tests/mcp_servers/mdq/test_mdq_model_usage.py` keeps its assertion unchanged and passes on the reduced set; 731 mdq tests stay green (AC-3).
- No `.importlinter` contract changes: the deletion removes a model, not an import (Plan Design decision 2 compatibility impact).

## Security considerations
- N/A: unconsumed TypedDict only; no mdq behavior changes (REQ-004).

## Rollback considerations
- Reverting the single Plan Phase 3 commit restores this TypedDict and the rag DTOs together with the guard function (Plan Design decision 2 reversibility).

## Validation plan
- `uv run pytest tests/mcp_servers/mdq -q`: green including `test_every_defined_model_has_a_consumer_in_scripts` (Plan Validation plan; AC-3).
- `rg -n "class ChunkRecord" scripts`: no match across both layers (AC-1, AC-3).
- Executed 2026-12-16 (commit a5f303ad5): landed in the same commit as the rag deletions; the mdq guard `test_every_defined_model_has_a_consumer_in_scripts` passed on the reduced model set (731 mdq tests green).

## Completion criteria
- The module no longer defines `ChunkRecord`, every surviving mdq model still has a textual consumer, and the rag deletion landed in the same commit (REQ-004; AC-1, AC-3).

## Out of Scope
- The rag `ChunkRecord` dataclass deletion (seq 02), renaming any mdq model, rewriting the mdq guard's consumer scan (separate finding), and all docs edits (seq 08-09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the consumer-less `ChunkRecord` TypedDict with the rag co-deletion (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004; one commit with seq 02/07 |
| 2 | Run the mdq suite and the class scan (Plan Phase 3, 9) | Completed | 2026-12-16 | 2026-12-16 | AC-1, AC-3 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-082930_piprev004_drop-unused-rag-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-221251
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`

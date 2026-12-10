## Goal

Delete `ConsistencyReport` and `MemoryMaintenanceResult`, and state the `EpisodicHit.score` semantics explicitly, so the memory model exposes only live contracts (`REQ-001` remove confirmed-unused interfaces; `REQ-006` state the score semantics).

## Scope
**Release unit**: api-surface

Two dataclass deletions and one docstring/comment edit on `EpisodicHit`.

## Assumptions

- `rg -w ConsistencyReport` and `rg -w MemoryMaintenanceResult` (20261210) match only `scripts/agent/memory/models.py`, the package re-export (`scripts/agent/memory/__init__.py`), `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md`: no production or test caller exists.
- `tests/agent/memory/test_memory_types.py` and `tests/agent/memory/test_memory_docs_examples.py` reference neither name and assert no package `__all__` content, so no test edit is required for the deletion.
- The score semantics are the existing behavior: `scripts/agent/memory/scoring.py` produces the FTS-only score, `scripts/agent/memory/rrf.py` the merged score, and `scripts/agent/memory/retriever.py:219-221` negates L2 distance for KNN hits.

## Design decisions

- Document the semantics on the DTO rather than add a mode field or a score class: `REQ-006` is a documentation requirement, and `EpisodicHit` is frozen data shared by retrieval and injection, so a new field would widen the contract.
- The two docstrings name retired tables (`memories`, `memories_fts`, `memories_vec`) that ADR-008 retired; deleting the classes removes the stale names instead of correcting them for a class nobody calls.

## Alternatives considered

- Keep `ConsistencyReport` as the shape of a future consistency tool: rejected, `scripts/db/session_consistency.py` already returns its own report type and the memory package has no maintenance entry point.

## Implementation
### Target file
`scripts/agent/memory/models.py`

### Procedure
- Delete the `@dataclass(frozen=True)` decorator and `class ConsistencyReport` block, lines 100-106.
- Delete the `@dataclass(frozen=True)` decorator and `class MemoryMaintenanceResult` block, the block that followed the `ConsistencyReport` class (3b correction: both cited ranges belong to the pre-edit file, which no longer exists after the deletion; the post-edit file is 112 lines).
- Expand the `EpisodicHit` docstring (class at line 85, `score` field comment at line 89) into an explicit statement of `REQ-006`: the score is comparable only within one retrieval mode; an FTS-only score from the scoring row and an RRF score from the merged mode are not comparable to each other or to a KNN distance-derived score, and ordering is meaningful only when `HybridRetriever.last_retrieval_mode` is the same.

### Method
- Keep the field order, the `# higher is better` convention and the frozen dataclass decorators of the retained classes unchanged.

### Details
- `MemorySnippet.score` (line 112 after the deletions; 3b correction) is a different DTO and is not part of this edit; its comparability wording belongs to the design-reconcile Plan (memc005).

## Compatibility considerations

- The package re-export and the generated API surface change: Plan rows 7, 23 and 24 remove the import and regenerate `registry/manifests/memory_api.yaml` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, and `tools/generate_reference_table.py --check` fails between this deletion and that regeneration; the `api-surface` release unit exists to land them together.
- The new semantics statement is documentation only; no behavior, field or exception changes.

## Security considerations

N/A: two frozen DTOs with no I/O.

## Rollback considerations

- N/A: revert the commit together with the `api-surface` rows (Plan rows 7, 23, 24, 25, 26, 27); a partial revert leaves the generated reference in drift.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_types.py tests/agent/memory/test_memory_docs_examples.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `rg -w 'ConsistencyReport|MemoryMaintenanceResult' scripts/` returns nothing.

## Completion criteria

- Neither class exists in the module, `EpisodicHit` states that scores are comparable only within one retrieval mode, and `tests/agent/memory` passes.

## Out of Scope

- The package `__all__` edit (Plan row 7), manifest and generated-reference regeneration (Plan rows 23-25, 27), and the curated Memory design pages (memc005 Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-095316 | 20261210-095358 | Files: scripts/agent/memory/models.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-095358 | 20261210-095358 | N/A: no test change in this row; mode-comparability pin is Plan row 20 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-095358 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-095358 | 20261210-095358 | N/A: agent_11_04 and manifest regeneration owned by Plan rows 23-25,27 in the same batch |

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
- **Requirement ID**: `REQ-001` (remove confirmed-unused interfaces), `REQ-006` (state the score semantics)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/models.py`

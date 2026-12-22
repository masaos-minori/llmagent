## Goal
- Correct three shipped statements about the memory store and its wiring so that each describes current behavior: the live role of `embed_dim`, the read-only role of `store`, and the existing production construction site.

## Priority
Medium

## Scope
- **In-Scope**: The `MemoryStore.__init__` docstring and the inline comment above `self._embed_dim` in `scripts/agent/memory/store.py`; the `store` line of the module list in `scripts/agent/memory/__init__.py`; the `embed_dim` bullet of the module reference doc.
- **Out-of-Scope**: Whether `embed_dim` should move out of `MemoryStore` (a design question); any behavior change; the generated reference page (its `MemoryStore` row uses the class docstring, which is unchanged); other docs.
- **Dependencies**: The wiring that falsified the "no construction site" claim landed earlier (the closed memrev001 wiring issue of the earlier review pass); nothing open blocks this Plan.

## Background
- `scripts/agent/memory/store.py` `MemoryStore.__init__` says "no retained consumer reads it" and the comment at line 41 says "no retained write reads it". `MemoryIngestionService._persist_event_with_embedding` passes `embed_dim=self._store.embed_dim` to `write_ops.save_event`, which passes it to `_floats_to_blob(embedding, embed_dim)` in `scripts/agent/memory/mapper.py`; there it is the expected vector length that the shared vector contract validates.
- `scripts/agent/memory/__init__.py` line 17 lists `store` as a "CRUD layer"; `MemoryStore` exposes only the read accessors `get_event`, `search_events`, and `iter_events`, and writes live in `write_ops.py`.
- `docs/23_agent/agent_11_03_memory-module-reference.md` line 51 says no production construction site exists; `scripts/agent/factory.py` `_build_memory_services` builds `MemoryStore(embed_dim=get_embedding_dims(), db_config=ctx.cfg.db)` at line 271.
- The Issue describes the live role of `embed_dim` as "provenance recorded per row"; the code shows it is not written to any row but validates the embedding vector length, and this Plan states the verified role.

## Problem
Future changes are decided on these statements: an implementer who trusts "no consumer reads `embed_dim`" could remove the accessor and break the write path's embedding validation; a reader of the module list misassigns write ownership; a reader of the reference believes the memory layer is unwired.

## Reason for Change
Stale claims are the repository's named invisible-failure mode (`rules/tool-gates.md`), and `check_docs_consistency.py` does not detect these three.

## Implementation Intent
Rewrite the three statements to current behavior, by inspection, with no code behavior change.

## Requirements
- `REQ-001`: The `MemoryStore.__init__` docstring and the inline comment state that `embed_dim` is the expected embedding length that ingestion passes to `save_event`, which validates the vector against it; neither says that no consumer reads it.
- `REQ-002`: The `store` line of the module list in `scripts/agent/memory/__init__.py` states that the module holds the read accessors of the canonical episodic tables.
- `REQ-003`: The `embed_dim` bullet of the module reference names `_build_memory_services` in `scripts/agent/factory.py` as the production construction site and drops the "no production construction site" sentence.
- `REQ-004`: `uv run python tools/check_docs_consistency.py --domain agent` reports no findings, and the three stale sentences no longer exist under `scripts/` and `docs/`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/store.py` | Modify the `MemoryStore.__init__` docstring and the comment above `self._embed_dim` to state the live role of `embed_dim`. | Both say that no consumer or write reads `embed_dim`. | REQ-001; AC-1 | `scripts/agent/memory/store.py` lines 36-41; `scripts/agent/memory/ingestion.py` line 149 `embed_dim=self._store.embed_dim`; `scripts/agent/memory/write_ops.py` line 167 `_floats_to_blob(embedding, embed_dim)`; `scripts/agent/memory/mapper.py` `_floats_to_blob` line 23 `expected_dim` (checked in Step 3) | `tests/agent/memory/test_memory_store.py` | Verified |
| `scripts/agent/memory/__init__.py` | Modify the `store` line of the module list. | It says "CRUD layer" for a read-only module. | REQ-002; AC-2 | `scripts/agent/memory/__init__.py` line 17; `scripts/agent/memory/store.py` `MemoryStore` read accessors; `scripts/agent/memory/write_ops.py` holds the writes (checked in Step 3) | N/A: docstring-only row | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the `embed_dim` bullet (line 51) to name the factory construction site. | It says no production construction site exists. | REQ-003; AC-3 | `docs/23_agent/agent_11_03_memory-module-reference.md` line 51; `scripts/agent/factory.py` `_build_memory_services` line 229 and `MemoryStore(embed_dim=get_embedding_dims(), ...)` line 271 (checked in Step 3) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/factory.py` | The construction site the doc must name. | REQ-003 |
| `scripts/agent/memory/ingestion.py` | The caller that passes `embed_dim` to `save_event`. | REQ-001 |
| `scripts/agent/memory/mapper.py` | `_floats_to_blob` shows what `embed_dim` is used for. | REQ-001 |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Its `MemoryStore` row derives from the class docstring, which this Plan leaves unchanged. | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "no retained" scripts/agent/memory/store.py` finds nothing and the docstring names the validation role.
- AC-2 (REQ-002): The module list does not contain "CRUD layer".
- AC-3 (REQ-003): The bullet names `_build_memory_services` and does not contain "No production construction site".
- AC-4 (REQ-004): `check_docs_consistency.py --domain agent` reports no findings; the repository-wide search for the three stale phrases is empty.

## Tests
- `REQ-001`: the existing `test_embed_dim_accessor_mirrors_constructor` in `tests/agent/memory/test_memory_store.py` stays green (the accessor stays unchanged).
- `REQ-002`, `REQ-003`, `REQ-004`: inspection plus `rg` for the three phrases and the docs checkers; no new test (docstring and documentation change only, matching the Issue's Testing Expectations).

## Documentation Impact
`docs/23_agent/agent_11_03_memory-module-reference.md` (reached through the memory layer row of `docs/00_index.md`) is the documentation change for REQ-003; the two docstrings are code comments.

## Assumptions
- A docstring-only change to `store.py` and `__init__.py` leaves the generated reference unchanged: its `MemoryStore` row at line 83 of the generated page is the class docstring's first line, which is not edited.
- Compatible overlap (Step 8b): the memrev002 and memrev003 Plans also edit the module reference, at the dedup bullet (line 62) and the retrieval-exclusion bullet (line 73); this Plan edits the `embed_dim` bullet (line 51), so the edits touch different bullets and do not contradict each other.
- The statement of `embed_dim`'s role follows the code (vector-length validation), not the Issue's "per-row provenance" wording.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `generate_reference_table.py --check` reports drift after the docstring edits. | The generated page was not regenerated in this phase. | Run the docs gates at implementation; regenerate only if the check reports drift. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/store.py` | Modify | Low: comments and docstring | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Low: module docstring | 5 | High (90% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (3 rows, no interface or schema change). Direct verification: `store.py` and `__init__.py` change only comments and docstrings, so no import or call site is affected; `rg` for the three stale phrases found exactly one occurrence each in the three target files.
- Fallout check: no code is added, so the module size gate, pinned counts, and tool inventory are not affected; no covered instruction file changes; the generated reference derives from the class docstring and is not affected (verify with the docs gates).
- diff-cover baseline: not run; the two `scripts/` rows change comments and docstrings only and the tree is clean against `master`, so there are no changed executable lines.

## Implementation steps
1. **Phase 1: Corrections**
   - [ ] Rewrite the `__init__` docstring and the inline comment (`REQ-001`; `scripts/agent/memory/store.py`).
   - [ ] Relabel the `store` line in the module list (`REQ-002`; `scripts/agent/memory/__init__.py`).
   - [ ] Rewrite the `embed_dim` bullet (`REQ-003`; `docs/23_agent/agent_11_03_memory-module-reference.md`).
2. **Phase 2: Deployment & Verification**
   - [ ] Run `uv run python tools/check_docs_consistency.py --domain agent`, the three-phrase search, and `uv run python tools/run_validation_gates.py` (`REQ-004`; `docs/23_agent/agent_11_03_memory-module-reference.md`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/memory/store.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/store.py` | Unit (unchanged accessor) | `uv run pytest tests/agent/memory/test_memory_store.py` | The accessor test stays green. |
| The three target files | Inspection and search | `rg -n "no retained\|CRUD layer\|No production construction site" scripts docs` | No match. |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Documentation gates | `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py` | No findings. |

## Risks
- **Risk**: The corrected role statement is itself wrong. → **Mitigation**: It cites the code path `ingestion.py` to `write_ops.py` to `mapper._floats_to_blob`, read in Step 3, and the Plan records that the Issue's wording was corrected.
- **Risk**: A docstring edit drifts the generated reference. → **Mitigation**: The docs gates run `generate_reference_table.py --check`; regenerate rather than hand-edit if it reports drift (UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Corrections: the two docstrings and the reference bullet | Completed | — | 20261222-071218 |  |
| 2 | Deployment and verification | Completed | 20261222-071600 | 20261222-072200 | verification run inside the batch: check_docs_consistency Pass, three-phrase rg rc=1, run_validation_gates Pass, filtered full suite with --cov Pass, diff-cover Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-102538_01_scripts_agent_memory_store.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261221-102538_02_scripts_agent_memory___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-102538_03_docs_23_agent_agent_11_03_memory-module-reference.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022836_memrev005_memory-stale-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-094622
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/store.py`, `scripts/agent/memory/__init__.py`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet 1; Required Changes 1 (role corrected against code) | `scripts/agent/memory/store.py` | 1, 2 | AC-1 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-002 | Background bullet 2 | `scripts/agent/memory/__init__.py` | 1 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-003 | Background bullet 3 | `docs/23_agent/agent_11_03_memory-module-reference.md` | 1, 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes 2; Acceptance Criteria | N/A: verification only, no file row | 2 | AC-4 |  | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-102538 -->

## Goal
- Remove the two `MemoryStore` read accessors that have no production caller (`get_event`, `search_events`), the dangling section header in `ingestion.py`, and the `nosec B608` waiver that bandit does not need, and align the docs with the narrowed surface.

## Priority
Low

## Scope
- **In-Scope**: Delete `MemoryStore.get_event` and `MemoryStore.search_events` and their module-docstring lines; keep `iter_events` unchanged; delete the trailing `# ── Manual write ──` header in `scripts/agent/memory/ingestion.py`; remove the remaining `nosec B608` waivers in `store.py` after bandit is confirmed clean without them; move the hard-filter assertions of the deleted accessors to `iter_events` tests; align three docs.
- **Out-of-Scope**: The memory API review beyond these two members; manifest schema changes; moving `embed_dim` (sibling issue memrev005 only corrects its description); the `iter_events` behavior.
- **Dependencies**: Owner decision for this Plan: delete the two accessors, following the earlier deletion of a test-only helper. The open issue replrev007 holds the same delete-or-record pattern for other modules and is not a prerequisite. The memrev005 Plan edits the `MemoryStore.__init__` docstring and the memrev004 and memrev002 Plans edit methods of `ingestion.py`; those regions differ from the ones here.

## Background
- `rg` over `scripts/`, `tests/`, `tools/`, and `deploy/` finds callers of `get_event` and `search_events` only in `tests/agent/memory/test_memory_store.py`; `iter_events` is consumed by ingestion dedup (`scripts/agent/memory/ingestion.py`).
- `registry/manifests/memory_api.yaml` publishes the class `MemoryStore` only (line 216-219, summary "Canonical event read accessors on the store's connection."); it has no row for either method, so narrowing the class needs no manifest or generated-reference change (the Issue assumed method rows exist).
- `scripts/agent/memory/ingestion.py` ends at line 256 with `# ── Manual write ──` and nothing after it.
- `uv run bandit -q -r scripts/agent/memory -c pyproject.toml` reports five "nosec encountered (B608), but no failed test" warnings at `store.py` lines 57, 96, 98, 139, and 141; they come from three physical `# nosec` comments (lines 58, 100, 143) that each cover a multi-line statement. After the two deletions one comment remains (line 143).

## Problem
A published class whose only live consumers are tests invites maintenance against an unused surface; the dangling header and the unneeded waiver add noise that later sweeps re-flag.

## Reason for Change
The repository already removes this class of surface (the earlier deletion of a test-only helper); the memory store is the next instance.

## Implementation Intent
Delete the two unused accessors and their tests, keep `iter_events` and its coverage (moving the repository and branch hard-filter assertions to it), delete the header, drop the waiver after a bandit run without it, and make three docs describe the single remaining accessor.

## Requirements
- `REQ-001`: `get_event` and `search_events` no longer exist in `scripts/agent/memory/store.py`, and its module docstring lists only `iter_events`; `iter_events` is unchanged in behavior, and its docstring no longer names the deleted `search_events` (wording only).
- `REQ-002`: The `# ── Manual write ──` header no longer exists in `scripts/agent/memory/ingestion.py`.
- `REQ-003`: No `nosec B608` waiver remains in `store.py` unless bandit reports a finding without it; `uv run bandit -q -r scripts/agent/memory -c pyproject.toml` reports no finding and no "nosec encountered" warning for `store.py`.
- `REQ-004`: `tests/agent/memory/test_memory_store.py` no longer calls the deleted methods; the repository and branch hard-filter behavior stays asserted through `iter_events`, and the 25-row batch test no longer relies on `search_events` for its "not bounded" assertion.
- `REQ-005`: The three docs that name `get_event` and `search_events` describe `iter_events` as the only `MemoryStore` read accessor.
- `REQ-006`: The registry manifest and the generated reference stay unchanged and consistent (`MemoryStore` keeps its class row and summary).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/store.py` | Delete `get_event` and `search_events`, trim the module docstring list, reword the `iter_events` docstring that cites `search_events`, and remove the remaining `nosec B608` waivers. | The two methods have no production caller and the waivers are unneeded. | REQ-001, REQ-003; AC-1, AC-3 | `scripts/agent/memory/store.py` `get_event` line 51, `search_events` line 63, docstring lines 9-10, `# nosec B608` lines 58, 100, 143; callers only in `tests/agent/memory/test_memory_store.py` (checked in Step 3) | `tests/agent/memory/test_memory_store.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Delete the trailing `# ── Manual write ──` header. | The header has no content under it. | REQ-002; AC-2 | `scripts/agent/memory/ingestion.py` line 256 is the last line of the file (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_store.py` | Delete the `get_event` and `search_events` tests and move the repository and branch hard-filter assertions to `iter_events`; replace the `search_events` length assertion in `test_batch_boundary_covers_every_row`. | The module tests the deleted methods and one `iter_events` test calls `search_events`. | REQ-004; AC-4 | `tests/agent/memory/test_memory_store.py` `TestCanonicalRead` line 143, `search_events` calls at lines 164, 177, 185, 226 (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify the sentence that names `get_event()` and `search_events()` as the store contract. | Line 64 describes the deleted methods as the contract. | REQ-005; AC-5 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 64 (checked in Step 3) | N/A: documentation row | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the `MemoryStore` read-accessor bullet (line 50) to describe `iter_events` only. | The bullet lists the deleted accessors and their `exclude_session_id` and ordering behavior. | REQ-005; AC-5 | `docs/23_agent/agent_11_03_memory-module-reference.md` line 50 (checked in Step 3) | N/A: documentation row | Verified |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify the `MemoryStore` contract sentence (line 34). | It says `get_event()` and `search_events()` are the contract. | REQ-005; AC-5 | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` line 34 (checked in Step 3) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `registry/manifests/memory_api.yaml` | It publishes `MemoryStore` as a class row only; no method row to narrow. | REQ-006 |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Its `MemoryStore` row (line 83) derives from the class docstring, which stays. | REQ-006 |
| `scripts/agent/memory/mapper.py` | `row_to_event` stays used by `iter_events`. | REQ-001 |
| `pyproject.toml` | The bandit configuration used by the waiver check. | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "def get_event|def search_events" scripts/agent/memory/store.py` finds nothing and `iter_events` is byte-identical.
- AC-2 (REQ-002): `rg "Manual write" scripts/agent/memory/ingestion.py` finds nothing.
- AC-3 (REQ-003): Bandit on `scripts/agent/memory` reports no finding and no "nosec encountered" warning for `store.py`, with `rg nosec scripts/agent/memory/store.py` returning nothing (or only a waiver that bandit still requires).
- AC-4 (REQ-004): `test_memory_store.py` passes, contains no `get_event` or `search_events` call, and still asserts the repository and branch filters on `iter_events`.
- AC-5 (REQ-005): `rg "get_event\(\)|search_events" docs` finds no statement of the deleted accessors in the three docs.
- AC-6 (REQ-006): `registry/manifests/memory_api.yaml` and the generated reference are unchanged and the reference check reports no drift.

## Tests
- `REQ-001`, `REQ-004`: `uv run pytest tests/agent/memory/test_memory_store.py` after the test edit; keep `test_embed_dim_accessor_mirrors_constructor`.
- `REQ-003`: `uv run bandit -q -r scripts/agent/memory -c pyproject.toml`.
- `REQ-002`, `REQ-005`, `REQ-006`: `rg` checks and `uv run python tools/run_validation_gates.py` (docs checkers and the generated-reference check).
- No full-suite run (the issue's Testing Expectations).

## Documentation Impact
Three docs name the deleted accessors and are updated for REQ-005: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` (line 64), `docs/23_agent/agent_11_03_memory-module-reference.md` (line 50), and `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` (line 34); found by `rg "get_event|search_events" docs`. The manifest and the generated reference need no change (REQ-006).

## Assumptions
- Owner decision for this Plan: delete rather than keep as an intended read API; a future operator tool would add its own accessor.
- Compatible overlaps (Step 8b): the memrev005 Plan edits the `MemoryStore.__init__` docstring and an inline comment of `store.py` and the `embed_dim` bullet of the module reference, while this Plan edits the methods, the module docstring, and the accessor bullet; the memrev002 and memrev004 Plans edit methods of `ingestion.py` while this Plan edits only its last line; the edits touch different regions and do not contradict each other.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether bandit stays clean with every `nosec B608` waiver removed. | The check needs the edited file. | Run the bandit command at implementation; restore only a waiver bandit then reports as required. Resolved at implementation (20261222): bandit reports B608 (Medium/Low) on the `iter_events` f-string SQL without the waiver, so the waiver is restored; the residual "nosec encountered" warning for a multi-line statement is a bandit artifact (same pattern as `retriever.py`), not proof of an unneeded waiver. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/store.py` | Delete | Low: no production caller | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Low: trailing comment line | 8 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_store.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Low: documentation | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Low: documentation | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (6 rows). `lint-imports` shows 10 contracts kept; the change only removes code, so no import is added; `row_to_event` and the `SQLiteHelper` import stay used by `iter_events`.
- Consumer scan (`tools/scan_change_consumers.py --seed get_event` and `--seed search_events`): the only direct callers are in `tests/agent/memory/test_memory_store.py`; `tests/agent/memory/test_memory_layer.py` only imports `MemoryStore`, `tests/integration/test_rag_llm_integration.py` builds `MagicMock(spec=MemoryStore)` (line 81) without a call to either method, and `tests/agent/test_agent_factory.py` reaches `store.py` only through the factory (testmon), so they are not affected; an archived implementation procedure mentions the file and is not a consumer. The scan lists candidates only, and an empty result for indirect users is not proof of absence (the scan's own limit); the `rg` over `scripts`, `tools`, `deploy`, and `docs` found nothing else.
- Predictable fallout: the change shrinks `store.py`, and no size baseline lists it; no covered instruction file, pinned count, tool inventory, or generated block changes (manifest and generated reference stay, see REQ-006).
- Alternative rejected: keep both accessors with a "deferred production use" comment; the owner chose deletion.
- Historical churn (30 days): `test_memory_store.py` 6, `store.py` 5, `ingestion.py` 8.
- diff-cover baseline: not run; the tree is clean against `master`; the change deletes lines and adds none to `scripts/`, so the 90% threshold of `rules/toolchain.md` section 7 has no new line to cover.

## Implementation steps
1. **Phase 1: Source cleanup**
   - [ ] Delete the two methods, trim the module docstring, and remove the waiver after the bandit check (`REQ-001`, `REQ-003`; `scripts/agent/memory/store.py`).
   - [ ] Delete the dangling header (`REQ-002`; `scripts/agent/memory/ingestion.py`).
2. **Phase 2: Tests**
   - [ ] Remove the deleted-method tests and move the filter assertions to `iter_events` (`REQ-004`; `tests/agent/memory/test_memory_store.py`).
3. **Phase 3: Documentation, deployment, and verification**
   - [ ] Update the three docs (`REQ-005`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`).
   - [ ] Run the store test module, the bandit command, and `uv run python tools/run_validation_gates.py` (`REQ-003`, `REQ-006`; `scripts/agent/memory/store.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/memory/store.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/store.py` | Unit | `uv run pytest tests/agent/memory/test_memory_store.py` | The remaining store tests pass. |
| `scripts/agent/memory/` | Static security | `uv run bandit -q -r scripts/agent/memory -c pyproject.toml` | No finding and no unneeded-waiver warning for `store.py`. |
| The three docs and the generated reference | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs and reference checkers pass. |

## Risks
- **Risk**: A removed waiver makes bandit or another scanner flag the f-string SQL in `iter_events`. → **Mitigation**: Run bandit before removing (REQ-003, UNK-01) and restore only a waiver the run shows is required.
- **Risk**: Dropping `search_events` loses the only test of the session-exclusion filter. → **Mitigation**: The live exclusion is in the retriever and covered there (`TestCurrentSessionExclusion` in `tests/agent/memory/test_memory_retriever.py`); `iter_events` carries no session filter.
- **Risk**: An undetected indirect user calls the deleted methods. → **Mitigation**: `rg` over `scripts`, `tools`, `deploy`, `docs` and the consumer scan found none; the targeted pytest run and import checks at implementation would surface one.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Source cleanup: delete the accessors, header, and waiver | Completed | — | 20261222-073931 |  |
| 2 | Tests: remove and move assertions | Completed | — | 20261222-073931 |  |
| 3 | Documentation, deployment, and verification | Completed | — | 20261222-073931 | verification run inside the batch: targeted pytest 61 passed; bandit rc=0 with waiver retained per UNK-01; run_validation_gates Pass; end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master) 20261222; hand-off note: deploy after commit and push is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-102825_01_scripts_agent_memory_store.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-102825_02_scripts_agent_memory_ingestion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-102825_04_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-102825_05_docs_23_agent_agent_11_03_memory-module-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-102825_06_docs_41_db_db_05_api_and_operations-protocol-and-backend.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022837_memrev006_memory-dead-read-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095008
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/store.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_store.py`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (delete decision recorded); Required Changes 1 | `scripts/agent/memory/store.py` | 1, 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 2 (waivers re-validated); Acceptance Criteria 1 | `scripts/agent/memory/store.py` | 1, 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 2 (dangling header) | `scripts/agent/memory/ingestion.py` | 1 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-004 | Testing Expectations | `tests/agent/memory/test_memory_store.py` | 2 | AC-4 | `tests/agent/memory/test_memory_store.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact (docs follow the decision) | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 3 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Documentation Impact (docs follow the decision) | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Documentation Impact (docs follow the decision) | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 3 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-006 | Constraints (manifest and reference consistency); verified: class row only | N/A: verification only, no file row | 3 | AC-6 |  | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-102825 -->

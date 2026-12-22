## Goal
- Remove the stale directive in `scripts/db/store_protocols.py`'s module docstring that tells developers to import from the deleted `db/store.py` facade, so the file states an import surface the repository actually allows.

## Priority
Low

## Scope
- **In-Scope**: one module-docstring line in `scripts/db/store_protocols.py` (`:15`), replaced with wording that matches the state left by the sibling Plan's keep-or-remove decision.
- **Out-of-Scope**: the keep-or-remove decision itself and every file of that sibling Plan; `tests/tools/test_check_compat_shims.py` (its `db.store` prohibition stays as-is); the `db/store_protocols.py` line of `tools/check_docstrings_baseline.txt` (the "empty description" violation state is unchanged by this edit — verified in Step 2; re-confirmed by running `tools/check_docstrings.py` at implementation).
- **Dependencies**: the sibling Plan of this batch that decides the fate of `db.store_impl` determines this Plan's replacement wording.
  - **Depends on**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md` | phase 1 | the replacement text must not reference the `store_impl` implementations if Phase 1 deleted them; this Plan runs after that Plan's Phase 1 (or its keep outcome is recorded) — the fix itself happens either way.

## Background
`scripts/db/store_protocols.py:15` states "Stable import surface: use db/store.py for all imports." `scripts/db/store.py` does not exist (`ls` verified 2026-12-21); the facade was deleted 2026-11-07 (`implementations/done/20261107-091221_01_scripts_db_store.py.md`), `docs/41_db/db_01` `:38` says "there is no `db.store` re-export module; do not add one", `docs/41_db/db_04` `:25` records the deletion, and `tests/tools/test_check_compat_shims.py:1334-1337` pins the `from db.store import` prohibition. The deletion procedure itself recorded that the `store_protocols.py` docstring mandated importing from `db.store` — that line is still in HEAD. `tools/check_docs_consistency.py --domain db` reports `No issues found` because it validates doc symbol references, not source docstrings.

## Problem
A developer following the module's own guidance writes an import the repository forbids and the compat test rejects. The guard catches the mistake, but the misinformation sits in the file whose purpose is to state the import surface.

## Reason for Change
The 2026-11-07 facade deletion landed everywhere except this one docstring line; removing it closes the residue without adding new design.

## Implementation Intent
Replace line 15 after the dependency resolves. Under the recommended delete outcome of the dependency Plan (its UNK-01 recommendation), the line becomes: "Import surface: contracts and helpers are imported directly from `db/store_protocols.py`; there is no `db/store.py` facade — do not add one." Under a keep outcome, the line instead restates `db_04` section 1a's rule (contracts and helpers from `db.store_protocols`, SQLite implementations from `db.store_impl`). The dependency Plan's frozen table (delete route) is the current state, so the delete-route wording is this Plan's default; the implementation procedure selects the alternative only if the owner amends the dependency Plan before its Phase 1.

## Requirements
- `REQ-001`: No surviving text in `scripts/db` directs imports to `db.store`: the docstring line at `scripts/db/store_protocols.py:15` is replaced with the dependency-consistent wording described in Implementation Intent, and no other `scripts/db` file introduces such a directive.
- `REQ-002`: The compat-shim prohibition (`tests/tools/test_check_compat_shims.py` `TestRemovedStoreImportsStillFlagged::test_db_store_import_still_flagged` at `:1333-1336`, class at `:1330`; corrected at verification 2026-12-21 — the Issue's "TestDbStoreCompat" section name does not exist at HEAD) and the `db` helper import consumers (`scripts/db/config.py`, `create_schema.py`, `rag_consistency.py`, `rag_consistency_queries.py`, `agent/factory.py`, `agent/memory/mapper.py`, `agent/memory/embedding_client.py`, `rag/llm_client.py`, `rag/ingestion/embedding.py`) stay unchanged and green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/store_protocols.py` | Modify: replace the module-docstring line directing imports to `db/store.py` (docstring-only change) | The directive names a deleted, compat-forbidden module | REQ-001, REQ-002 | `scripts/db/store_protocols.py:15` ("Stable import surface: use db/store.py for all imports."); `scripts/db/store.py` does not exist (checked in Step 2) | `tests/tools/test_check_compat_shims.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/20261221-135740_dbrev004_store-impl-unused-surface.md` | Its frozen decision and Phase 1 outcome select the replacement wording | REQ-001 |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | section 1a rule text; under the keep route it is the source of the replacement wording | REQ-001 |
| `tests/tools/test_check_compat_shims.py` | Pins the `from db.store import` prohibition; must stay green and unchanged | REQ-002 |
| `tools/check_docstrings_baseline.txt` | `:101` records `db/store_protocols.py` as an "empty description" violation; this edit must not silently flip that state — re-check after implementation | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): `rg "db/store.py" scripts/db` returns no hits.
- `AC-002` (REQ-002): `uv run pytest tests/tools/test_check_compat_shims.py tests/db -q` is green and the docstring-violation baseline state of `db/store_protocols.py` is unchanged (still recorded at `tools/check_docstrings_baseline.txt:101`, or tightened in the same commit if `tools/check_docstrings.py` reports it stale).

## Tests
- `T-001` (REQ-001, REQ-002): `uv run pytest tests/tools/test_check_compat_shims.py tests/db -q` and `uv run python tools/check_docstrings.py`.

## Documentation Impact
N/A: no docs page changes; the module docstring is the document being fixed (per the Issue's Documentation Impact line).

## Assumptions
- The dependency Plan keeps its recommended delete route; if the owner amends it to keep `store_impl`, the keep-route wording is used instead (Implementation Intent records both texts) and this Plan needs no re-freeze.
- The docstring edit does not change `check_docstrings`' "empty description" state because it replaces one sentence inside the same paragraph structure (verified reasoning in Step 2); AC-002 confirms it empirically.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: the Issue records no unresolved questions; the wording dependency is resolved by the `Depends on` bullet above | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/store_protocols.py` | Modify | Low: docstring text only; helper import consumers unaffected | 2 | High (88% single author) | not applicable (rsynced) |

## Design
- Path A classification: 1 target file, docstring-only change, no behavior change. Recorded in Step 3.
- Validation quality baseline (Step 5): suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation; this Plan's own diff is a docstring-only change with no executable changed lines, so the coverage run reports nothing to measure for it (`rules/toolchain.md` section 7).
- Consumer scan: N/A by judgment — a docstring has no runtime consumers; the helper import consumers listed in REQ-002 were enumerated by `rg` (Step 2) and are unchanged.
- Predictable fallout check: module size — `scripts/db/store_protocols.py` is 4746 B, far under the 32768 B gate. Skill size — N/A. Pinned counts — N/A. Tool inventory — N/A. Generated blocks — N/A (source docstring). Docstring baseline — `tools/check_docstrings_baseline.txt:101` stays valid (AC-002).
- Sequencing: runs strictly after the dependency Plan's Phase 1 because the replacement text depends on its outcome; the overlap of the shared `store_protocols.py` row is recorded at freeze (`tools/check_plan_target_overlaps.py`) — this Plan's row edits only the docstring paragraph the dependency Plan's row does not itself rewrite under the delete route (its row targets the mapping block `:6-8` and the protocol section `:60-145`); if the dependency Plan's Phase 1 already rewrites line 15, this Plan's single step becomes "verify line 15 states the allowed surface" and is closed as N/A-with-evidence rather than re-editing.

## Implementation steps
1. **Phase 1: Docstring fix (after the dependency Plan's Phase 1)**
   - [ ] Replace `scripts/db/store_protocols.py:15` with the dependency-consistent wording from Implementation Intent (REQ-001; `scripts/db/store_protocols.py`)
2. **Phase 2: Verification, deploy hand-off**
   - [ ] Run `rg "db/store.py" scripts/db`, `uv run pytest tests/tools/test_check_compat_shims.py tests/db -q`, and `uv run python tools/check_docstrings.py` (REQ-001, REQ-002; `tests/tools/test_check_compat_shims.py`)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/db/store_protocols.py` is touched by Phase 1, so deploy after the commit is pushed; deploying is the user's decision (approval gate) (REQ-001; `scripts/db/store_protocols.py`; Step 4 mapping decision 2026-12-21: check-only, left unmapped)

### Release units
N/A: no release unit — one phase plus verification passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/store_protocols.py` | Residue check | `rg "db/store.py" scripts/db` | No hits |
| `tests/tools/test_check_compat_shims.py` | Unit | `uv run pytest tests/tools/test_check_compat_shims.py tests/db -q` | Green, unchanged |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: implementing before the dependency Plan selects the wrong wording and re-opens a deleted-module reference → **Mitigation**: `Depends on` bullet pins phase 1; the delete-route default text names no implementations.
- **Risk**: the dependency Plan's Phase 1 already rewrites the same docstring, making this Plan's edit redundant → **Mitigation**: Design sequencing states the verify-and-close outcome instead of a double edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: docstring replacement | Completed | — | 20261222-074956 |  |
| 2 | Phase 2: verification, deploy hand-off | Completed | — | 20261222-101603 | Verification covered by the end-of-batch full suite at batch close (commit 5c579618b). Deploy hand-off closed as an owner-executed procedure per owner decision on 20261222; the agent does not execute the deploy |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-205813_01_scripts_db_store_protocols.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-055133_dbrev005_store-protocols-stale-docstring.md` (archived at verification 2026-12-21; the Plan cited `issues/`, which is empty for this issue at HEAD)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-140211
- **Evidence revision**: 97ec78edd198aca769e3c54f5cb17f95859cc2ff
- **Related target files**: `scripts/db/store_protocols.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary / Required Changes; `scripts/db/store_protocols.py:15` | `scripts/db/store_protocols.py` | 1, 2 | AC-001 | `tests/tools/test_check_compat_shims.py` | Explicit in issue |
| REQ-002 | Constraints; `tests/tools/test_check_compat_shims.py:1333-1336` (`TestRemovedStoreImportsStillFlagged`, class at `:1330`; corrected at verification 2026-12-21) | `scripts/db/store_protocols.py` | 1, 2 | AC-002 | `tests/tools/test_check_compat_shims.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-205813 -->

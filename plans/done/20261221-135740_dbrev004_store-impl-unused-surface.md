## Goal
- Decide the fate of the unused `db.store_impl` surface, record the decision, and execute the recommended route: delete `scripts/db/store_impl.py`, its two protocol bodies, its tests, its re-exports, and every document or inventory entry that still directs callers to it, ending the parallel storage surface for documents/chunks.

## Priority
Medium

## Scope
- **In-Scope**: the deletion route decided by this Plan (see Design and UNK-01): remove `scripts/db/store_impl.py` and `tests/db/test_db_store_impl.py`; remove the `VectorStore`/`DocumentStore` protocol bodies and the implementation-mapping docstring from `scripts/db/store_protocols.py` while keeping the three embedding helpers; remove the re-exports and `__all__` entries from `scripts/db/__init__.py`; align `docs/41_db/db_01` section 3, `docs/41_db/db_04` section 1a, and `docs/41_db/db_05` with the remaining surface; remove the `db/store_impl.py` line from `tools/check_docstrings_baseline.txt` and the deleted test file from the `tools/check_suppression_justification.py` allowlist; record the maintainer decision in the ADR-009 INV-06/INV-11 entries of `registry/manifests/invariant_coverage.yaml` and `docs/10_adr/adr_01_index.md`; drop the stale precedent citation in `scripts/agent/session_store_repo.py`.
- **Out-of-Scope**: the keep route (rejected — no planned consumer is recorded anywhere; see Design); `scripts/rag/ingestion/document_manager.py`'s live `DocumentStore` (unchanged); the `documents`/`chunks` DDL in `scripts/db/schema_sql.py`/`create_schema.py` (unchanged, used by the live RAG path); the embedding helpers and the `shared/vector_validation` contract (unchanged either way); the stale `store_protocols.py` "use db/store.py" docstring line tracked by `issues/done/20261221-055133_dbrev005_store-protocols-stale-docstring.md` (its Plan records the dependency on this decision); the adjacent stale `SQLiteMemoryDeleteStore` claims found in `db_05` section 28 (UNK-02); `DocumentRow` in `scripts/db/models.py` (stays exported; see Risks).
- **Dependencies**: N/A: none (the landed 2026-11-07 facade deletion and the landed ragrem009 embedding move are the policy background, not ordering blocks; the sibling Plan of the same batch that depends on this Plan's decision is handled by that Plan's `Depends on` bullet).

## Background
`scripts/db/store_impl.py` (166 lines) defines `SQLiteVectorStore` and `SQLiteDocumentStore`; `scripts/db/store_protocols.py` (145 lines) defines the two `Protocol` bodies plus the widely used embedding helpers. A `rg` inventory (re-run 2026-12-21): `db.store_impl` is imported only by `scripts/db/__init__.py` (re-export, `__all__` at `:88`/`:90`); `SQLiteVectorStore`/`SQLiteDocumentStore` appear only in those files and `tests/db/test_db_store_impl.py` (817 lines); production imports of `db.store_protocols` are limited to `get_embedding_dims`/`validate_embedding_blob` in five files (`agent/memory/mapper.py`, `agent/memory/embedding_client.py`, `agent/factory.py`, `rag/llm_client.py`, `rag/ingestion/embedding.py`); no production or test site imports the two protocols as contracts. The live documents/chunks writer is `scripts/rag/ingestion/document_manager.py::DocumentStore` (class at `:171`), constructed per-ingest in `ingester.py` and used by `transaction_commit.py`. `store_protocols.chunk_insert` carries the manual-sync note (`:138-139`). History: the `db/store.py` facade was deleted 2026-11-07 and must not be reintroduced (`db_04` section 1a); `store_impl.py`'s last touch was 2026-12-10 in the ragrem010 count-parameter work — the unused surface already incurs real maintenance cost. `registry/manifests/invariant_coverage.yaml` (ADR-009 INV-11, `:476`) and `docs/10_adr/adr_01_index.md` (`:238`, `:240`) mark "the scripts/db/store_impl.py insert path" as an unverified scope; the "expected evidence: a maintainer decision on scripts/db/store_impl.py" wording is the manifest's INV-11 entry (`:476`) and the index's INV-11 row (`:240`), while the index's INV-06 row (`:238`) carries the store_impl scope with a rebuild-comparison expected evidence and the manifest's INV-06 entry names no store_impl scope at all (corrected at verification 2026-12-21) — this Issue is that decision.

## Problem
Two parallel storage surfaces for one responsibility: 166 implementation lines plus an 817-line test file guard classes nothing in production constructs, and the `chunk_insert` note asks humans to police drift against the live RAG write path with no automated check. `db_04` section 1a and `db_01` section 3 still direct callers to import implementations from a module with no consumers.

## Reason for Change
The facade split of 2026-11-07 left `store_impl.py` in place, and the subsequent RAG ingestion work built its own live store instead of consuming it. The package now carries a contract surface with no recorded consumer, and the invariant registry is explicitly waiting for a maintainer decision on it.

## Implementation Intent
Delete the surface (recommended route, UNK-01). No consumer exists or is recorded, and the keep route's precondition — "a reserved surface for a planned consumer" — fails because no plan, requirement, or doc names a future consumer. Execute exactly the deletion list: implementation module, protocol bodies (helpers stay), tests, re-exports, doc import-rule rows, baseline/inventory entries, precedent citation, and the ADR-009 decision record. The `db`-must-not-import-`rag` contract makes a field-set drift test pointless here: after deletion there is exactly one chunk-INSERT field set (the live one in `transaction_commit.py`), so there is nothing to keep in sync.

## Requirements
- `REQ-001`: `scripts/db/store_impl.py` and `tests/db/test_db_store_impl.py` are deleted; `scripts/db/__init__.py` no longer imports, re-exports, or lists `SQLiteDocumentStore`/`SQLiteVectorStore` or the `DocumentStore`/`VectorStore` protocol entries (import block `:65-66`, `__all__` `:79`/`:91`; corrected at verification 2026-12-21); `rg "SQLiteDocumentStore|SQLiteVectorStore|db\.store_impl"` yields nothing outside archived records.
- `REQ-002`: `scripts/db/store_protocols.py` keeps `get_embedding_dims`, `get_embedding_bytes`, `validate_embedding_blob` and its `shared/vector_validation` delegation unchanged, and no longer defines `VectorStore`/`DocumentStore` or claims an implementation mapping.
- `REQ-003`: No live import-rule or protocol text directs callers to `db.store_impl`: `db_01` section 3, `db_04` section 1a (including its "how to add a store" guidance), `db_05`'s protocol/backend sections, and the `scripts/agent/session_store_repo.py` docstring precedent citation reflect the remaining surface (contracts and helpers from `db.store_protocols`).
- `REQ-004`: Repository inventories stop referencing the deleted files: the `db/store_impl.py` line is removed from `tools/check_docstrings_baseline.txt` (stale baseline entries fail) and the `tests/db/test_db_store_impl.py` entry from the `tools/check_suppression_justification.py` allowlist.
- `REQ-005`: The maintainer decision the invariant registry expects is recorded: the ADR-009 INV-06 and INV-11 entries in `registry/manifests/invariant_coverage.yaml` and `docs/10_adr/adr_01_index.md` no longer list an unverified `store_impl.py` insert scope; `tools/check_adr_invariant_matrix.py` stays green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/store_impl.py` | Delete | Contract surface with no consumer outside its own package and tests | REQ-001 | `rg` inventory: only `scripts/db/__init__.py:60-62` imports it (checked in Step 2) | `tests/db/test_db_store_impl.py` | Verified |
| `tests/db/test_db_store_impl.py` | Delete | Tests guard only the deleted classes | REQ-001 | 817 lines targeting `SQLiteVectorStore`/`SQLiteDocumentStore` only (checked in Step 2) | itself | Verified |
| `scripts/db/store_protocols.py` | Modify: remove the `VectorStore`/`DocumentStore` protocol bodies (`:60-145`) and the mapping block of the module docstring (`:6-8`), and the imports that become unused once the protocol bodies are gone (`typing.Protocol`/`runtime_checkable` at `:18` and `db.models.DocumentRow` at `:22`, both used only by the protocol bodies; corrected at verification 2026-12-21); embedding helpers unchanged | The protocol bodies exist only for the deleted implementations | REQ-002 | `scripts/db/store_protocols.py` protocol section and `:6-8` mapping; production imports of it are helpers only (checked in Step 2) | `tests/db/test_embedding_dimension.py` (helper coverage stays green) | Verified |
| `scripts/db/__init__.py` | Modify: remove the `db.store_impl` import block (`:60-63`), its `__all__` entries (`:88`, `:90`), and the `db.store_impl` package-layout docstring line (`:9`); also remove the two protocol names from the `db.store_protocols` import block (`:65-66`) and their `__all__` entries (`:79`, `:91`) — `import db` breaks on names no longer defined after row 3 (corrected at verification 2026-12-21) — and reword the `db.store_protocols` package-layout docstring line (`:8`), which claims "Protocol definitions + embedding helpers" and no longer holds once the protocol bodies are gone | Re-exports of deleted symbols would break `import db` | REQ-001 | `scripts/db/__init__.py` `:8`, `:9`, `:60-63`, `:65-66`, `:79`, `:88`, `:90`, `:91` (checked in Step 2; protocol entries added at verification 2026-12-21) | `tests/db/test_db_public_api.py` (dynamic `__all__` check, no name pinning) | Verified |
| `scripts/agent/session_store_repo.py` | Modify: drop the stale `store_impl.py` precedent citation from the docstring | A docstring citing a deleted file is a dangling reference | REQ-003 | `scripts/agent/session_store_repo.py:62` (checked in Step 2) | N/A: docstring text | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the `db/store_impl.py` baseline line | A baseline entry whose file is gone is stale and fails its checker | REQ-004 | `tools/check_docstrings_baseline.txt:100` (checked in Step 2) | N/A: validated by `tools/check_docstrings.py` in the gates | Verified |
| `tools/check_suppression_justification.py` | Modify: remove the `tests/db/test_db_store_impl.py` allowlist entry | The allowlist names a deleted file | REQ-004 | `tools/check_suppression_justification.py:80` (checked in Step 2) | `tests/tools/` suppression-tool tests | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: section 3 module list and the Import Boundaries sentence drop `store_impl` | Import-rule text must not direct callers to a deleted module | REQ-003 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:30`, `:38` (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify: section 1a rule and the add-a-store guidance drop `db.store_impl` | The rule survives only for the remaining helpers/contracts | REQ-003 | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md:25`, `:29` (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify: the protocol/backend sections drop the deleted classes and the manual-sync sentence | These sections document the removed surface | REQ-003 | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md:22`, `:28` (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify: ADR-009 INV-06/INV-11 entries record the deletion decision instead of the unverified `store_impl.py` scope | The manifest expects exactly this maintainer decision | REQ-005 | `registry/manifests/invariant_coverage.yaml:476` ("expected_evidence: a maintainer decision on scripts/db/store_impl.py") (checked in Step 2) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: ADR-009 INV-06/INV-11 status rows record the decision (scope removed by deletion) | The live status table must match the manifest | REQ-005 | `docs/10_adr/adr_01_index.md:238`, `:240` (checked in Step 2) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | The live chunk-INSERT field set; confirms nothing in the RAG path consumes the deleted surface | REQ-001 |
| `scripts/rag/ingestion/document_manager.py` | The live `DocumentStore` (class `:171`) that remains the single documents/chunks writer | REQ-001 |
| `scripts/db/models.py` | `DocumentRow` stays exported; confirms no model deletion is required | REQ-002 |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Historical ADR body citing the `store_impl.py` insert path (`:262`); body text is not edited — only the index/manifest statuses change | REQ-005 |
| `.importlinter` | `db must not import from agent, mcp_servers, or rag` contract; deletion shrinks the surface and keeps all 10 contracts kept (verified 2026-12-21) | REQ-002 |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Confirms this is a deletion decision, not an ADR-019 merge: smallest `scripts/db` file is 3009 B (measured 2026-12-21), no sub-2 KB candidate | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): `rg "SQLiteDocumentStore|SQLiteVectorStore|db\.store_impl"` over `scripts/ tests/ tools/ registry/ docs/` yields nothing outside archived records (`issues/done/`, `plans/done/`, `implementations/done/`, archived ADR bodies).
- `AC-002` (REQ-002): the five production helper imports still resolve; `uv run pytest tests/db -q` and `PYTHONPATH=scripts uv run lint-imports` are green (contracts 10 kept, 0 broken).
- `AC-003` (REQ-003): `tools/check_docs_consistency.py --domain db`, `tools/check_docs_structure.py`, and the citation drift check report no issue for the changed pages.
- `AC-004` (REQ-004): `tools/check_docstrings.py` and `tools/check_suppression_justification.py` pass with the entries removed.
- `AC-005` (REQ-005): `tools/check_adr_invariant_matrix.py` passes with the updated INV-06/INV-11 rows.

## Tests
- `T-001` (REQ-001, REQ-002): targeted pytest on `tests/db/` (whole directory, no exclusions) plus `PYTHONPATH=scripts uv run lint-imports`.
- `T-002` (REQ-003, REQ-004, REQ-005): `tools/check_docs_consistency.py --domain db`, `tools/check_docs_structure.py`, `tools/check_docstrings.py`, `tools/check_suppression_justification.py`, `tools/check_adr_invariant_matrix.py`.
- `T-003` (all REQs): the release gates of `rules/toolchain.md` at the implementation gate (full suite).

## Documentation Impact
`docs/41_db/db_01`, `docs/41_db/db_04`, `docs/41_db/db_05` (corrected at verification 2026-12-21: `docs/00_index.md` maps task rows for `db_01` and `db_04` only, none for `db_05`, so the `db_05` change is on this Plan's own task scope and no index row is touched): import-boundary and protocol text aligns with the remaining surface. `docs/10_adr/adr_01_index.md`: ADR-009 status rows record the decision. Driven by REQ-003 and REQ-005.

## Assumptions
- Plan approval is the maintainer decision the invariant registry expects: the Issue's instruction "do not start with deletion: obtain the keep-or-remove decision first" is satisfied by this Plan recording the reasoned recommendation and the owner approving (or amending) it before any implementation procedure runs; no code is deleted by planning.
- No external consumer imports `db.store_impl` outside this repository; the repository's public surface is the `db` package re-exports and no deployed script uses the deleted names (`rg` evidence above).
- `DocumentRow` (`scripts/db/models.py`) stays exported: it is a data model in `__all__`, and shrinking `__all__` beyond the deleted store names is out of this Issue's scope.
- Archived records (`plans/done/`, `implementations/done/`, ADR bodies, `tools/check_archived_status_baseline.txt`) are historical and stay untouched.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Keep-or-remove is the Issue's Needs-confirmation owner decision. Recommended proposal: delete — no consumer exists or is recorded in `plans/`, `requires/`, `docs/`, or the invariant registry; the keep route's precondition (a named planned consumer) fails; the unused surface already costs maintenance (ragrem010 touched it 2026-12-10); the registry explicitly waits for this decision | An owner statement recorded before Issue-filing time | Resolved this cycle with the recommended proposal per the owner's live instruction in the 2026-12-21 memo1 batch; implementation begins only after plan approval, which is the decision record | False |
| UNK-02 | Step 2 verification found adjacent docs drift inside a target line's paragraph: `db_05` `:28` claims `SQLiteMemoryDeleteStore` implements `MemoryDeleteStore` and `maintenance.py::prune_old_memories()` delegates to it — none of these symbols exists in `scripts/` (repo-wide `rg`, 2026-12-21). Fixing it is outside this Issue's stated scope | Whether the claim is residue of an earlier memory-store refactor | Out of this Plan's scope per `AGENTS.md` rule 5; recommend filing a separate docs-drift issue in the Step 9 report | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/store_impl.py` | Delete | Medium: public re-export names vanish; no in-repo consumer | 2 | High (92% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Delete | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/store_protocols.py` | Modify | Medium: import surface used by production and db-internal helper imports (`agent/factory.py`, `agent/memory/mapper.py`, `agent/memory/embedding_client.py`, `rag/llm_client.py`, `rag/ingestion/embedding.py`, `scripts/db/config.py` and other `scripts/db` modules); only its protocol section is removed | 2 | High (88% single author) | not applicable (rsynced) |
| `scripts/db/__init__.py` | Modify | Medium: public package surface | 3 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/session_store_repo.py` | Modify | Low: docstring only | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 21 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_suppression_justification.py` | Modify | Low | 0 | High (100% single author) | not applicable (not rsynced) |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Medium: invariant-matrix gate input | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Medium: live ADR status table | 29 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: owner decision (keep-or-remove), 12 target files, cross-cutting code/docs/tooling/inventory. Recorded in Step 3.
- Decision analysis (python-design, applied narrowly to the ownership question): responsibility boundary — the documents/chunks storage contract has exactly one live owner, `scripts/rag/ingestion/` (`document_manager.DocumentStore` + `transaction_commit`); `db` owns connection lifecycle, DDL, maintenance, and the embedding helpers. A contract surface with no consumer duplicates the boundary and creates a manual sync obligation (`chunk_insert` note) with no drift test. The keep route would additionally require a new cross-tree drift test (`tests/` comparing db and rag field sets) to police a surface nothing consumes — cost without benefit. The delete route is the only one the repository evidence supports.
- Architecture analysis: `lint-imports` green today (10 contracts kept); deletion only shrinks `db`'s import graph; `db`→`rag` contract stays intact. `store_protocols` production consumers (`mapper.py`, `embedding_client.py`, `factory.py`, `llm_client.py`, `rag/ingestion/embedding.py`) import helpers only.
- Dependency graph: the 12 target rows above are the complete change list; `rg` confirms no other reference exists in `scripts/`, `tests/`, `tools/` (except the two baseline/allowlist entries), `registry/`, or live `docs/` (db_01/db_04/db_05; archived ADR body excluded from edits).
- Historical analysis: churn from `git log --since=30.days` — `test_db_store_impl.py` 5, `db_01` 4, `db_04` 1, `db_05` 3, `store_impl.py` 2, `store_protocols.py` 2, `__init__.py` 3, `session_store_repo.py` 1; `store_impl.py` last touched 2026-12-10 (ragrem010) — evidence of standing maintenance cost; facade deletion 2026-11-07 (`implementations/done/20261107-091221_01_scripts_db_store.py.md`) is the split that left this surface. `tools/fill_affected_areas.py` records the churn/bus-factor columns after plan fill.
- Operational dependency inspection: N/A — no live socket or DB lock is involved (source-file deletion, not a database operation); `fuser` not installed on this host, so the DB-file lock check was not run and is not applicable to this change.
- Persisted schema check: N/A: no DDL, schema version, or persisted-database migration is touched; the `documents`/`chunks` tables remain because the live RAG path uses them.
- Validation quality baseline (Step 5): suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation; after the deletion, changed `scripts/` lines are deletions only, and diff coverage applies to the remaining added lines (the edited `store_protocols.py`/`__init__.py` regions are exercised by `tests/db/`).
- Consumer scan (`tools/scan_change_consumers.py --seed SQLiteDocumentStore`): candidates limited to `tests/db/test_db_store_impl.py` (the deleted test file); no production consumer, matching the `rg` inventory.

## Implementation steps
1. **Phase 1: Code deletion**
   - [ ] Delete `scripts/db/store_impl.py` and `tests/db/test_db_store_impl.py` (REQ-001; `scripts/db/store_impl.py`)
   - [ ] Remove the `VectorStore`/`DocumentStore` protocol bodies and the docstring mapping block from `scripts/db/store_protocols.py`; keep the embedding helpers byte-identical (REQ-002; `scripts/db/store_protocols.py`)
   - [ ] Remove the `db.store_impl` import block, the two `__all__` entries, and the package-layout docstring line from `scripts/db/__init__.py` (REQ-001; `scripts/db/__init__.py`)
   - [ ] Run `uv run pytest tests/db -q` and `PYTHONPATH=scripts uv run lint-imports` (REQ-001, REQ-002; `tests/db/test_db_public_api.py`)
2. **Phase 2: Inventory and precedent-citation cleanup**
   - [ ] Remove the `db/store_impl.py` line from `tools/check_docstrings_baseline.txt` (REQ-004; `tools/check_docstrings_baseline.txt`)
   - [ ] Remove the `tests/db/test_db_store_impl.py` entry from the `tools/check_suppression_justification.py` allowlist (REQ-004; `tools/check_suppression_justification.py`)
   - [ ] Drop the stale `store_impl.py` precedent citation from `scripts/agent/session_store_repo.py`'s docstring (REQ-003; `scripts/agent/session_store_repo.py`)
3. **Phase 3: Documentation and invariant decision record**
   - [ ] Update `docs/41_db/db_01` section 3, `docs/41_db/db_04` section 1a (rule and add-a-store guidance), and `docs/41_db/db_05` protocol/backend sections to the remaining surface (REQ-003; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`)
   - [ ] Update the ADR-009 INV-06/INV-11 entries of `registry/manifests/invariant_coverage.yaml` and `docs/10_adr/adr_01_index.md` to record the maintainer decision (scope removed by deletion, evidence: this Plan and its commit) (REQ-005; `registry/manifests/invariant_coverage.yaml`, `docs/10_adr/adr_01_index.md`; Step 4 mapping decision 2026-12-21: mapped — both items modify the cited rows, the original check-verb wording read as check-only)
4. **Phase 4: Verification, deploy hand-off**
   - [ ] Run `tools/check_docs_consistency.py --domain db`, `tools/check_docs_structure.py`, `tools/check_docstrings.py`, `tools/check_suppression_justification.py`, `tools/check_adr_invariant_matrix.py` (REQ-003, REQ-004, REQ-005)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/` and `tools/` files are touched by Phases 1-2, so deploy after the commit is pushed; deploying is the user's decision (approval gate) (REQ-001; `scripts/db/store_impl.py`; Step 4 mapping decision 2026-12-21: check-only, left unmapped)

### Release units
**Unit**: Code and inventory deletion | **Phases**: 1, 2 | **Reason**: after Phase 1 deletes files, only the Phase 2 inventory entries keep `tools/check_docstrings.py`, `tools/check_suppression_justification.py`, and `tests/db` green; the unit validates alone.
**Unit**: Documentation and decision record | **Phases**: 3, 4 | **Reason**: docs, manifest, and ADR index text describe the already-deleted surface; validation and deploy hand-off close the unit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/store_protocols.py`, `scripts/db/__init__.py` | Unit | `uv run pytest tests/db -q`; `PYTHONPATH=scripts uv run lint-imports` | Green; 10 contracts kept, 0 broken |
| `scripts/db/store_impl.py`, `tests/db/test_db_store_impl.py` | Deletion verification | `rg "SQLiteDocumentStore\|SQLiteVectorStore\|db\.store_impl" scripts/ tests/ tools/ registry/ docs/` | No live references remain |
| `tools/check_docstrings_baseline.txt`, `tools/check_suppression_justification.py` | Gate self-check | `uv run python tools/check_docstrings.py`; `uv run python tools/check_suppression_justification.py` | Pass, no stale entries |
| `docs/41_db/db_01...md`, `db_04`, `db_05` | Consistency check | `uv run python tools/check_docs_consistency.py --domain db`; `uv run python tools/check_docs_structure.py` | No issues |
| `registry/manifests/invariant_coverage.yaml`, `docs/10_adr/adr_01_index.md` | Matrix check | `uv run python tools/check_adr_invariant_matrix.py` | Pass |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py --full` | Pass; changed-line coverage at least 90% |

## Risks
- **Risk**: the owner chooses keep after approving this Plan's scaffolding → **Mitigation**: no file is deleted until the approved Plan's procedure runs; the keep route would re-open this Plan before Phase 1 (the freeze table would be amended through the Plan, not through silent drift).
- **Risk**: an external script outside this repository imports the deleted names → **Mitigation**: the repository's public surface is the `db` package re-exports; no consumer was found in `scripts/`, `tests/`, `tools/`, `registry/`, or deployed configs; the deletion is a single revertable commit.
- **Risk**: the invariant-matrix or docstring gate tools fail on format assumptions when their entries change → **Mitigation**: Phase 3/4 run `tools/check_adr_invariant_matrix.py` and `tools/check_docstrings.py` immediately after the edits; `tests/tools/test_check_adr_invariant_matrix.py` pins the expected entry shape.
- **Risk**: shared `store_protocols.py` and `db_01` with sibling Plans of this batch (dbrev005, dbrev001) → **Mitigation**: `tools/check_plan_target_overlaps.py --plan` runs at freeze; dbrev005 records a `Depends on` bullet for this Plan's decision; shared rows are grouped by `plan-to-implementation-procedure` frozen-row grouping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: code deletion + tests/lint-imports | Completed | — | 20261222-073735 |  |
| 2 | Phase 2: inventory and precedent-citation cleanup | Completed | — | 20261222-073735 |  |
| 3 | Phase 3: docs and invariant decision record | Completed | — | 20261222-073735 |  |
| 4 | Phase 4: verification, deploy hand-off | Completed | — | 20261222-101603 | Verification covered by the end-of-batch full suite at batch close (commit 0d5edb41e). Deploy hand-off closed as an owner-executed procedure per owner decision on 20261222; the agent does not execute the deploy |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-204443_01_scripts_db_store_impl.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261221-204443_03_scripts_db_store_protocols.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-204443_04_scripts_db___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-204443_05_scripts_agent_session_store_repo.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-204443_06_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-204443_07_tools_check_suppression_justification.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261221-204443_08_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-204443_09_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-204443_10_docs_41_db_db_05_api_and_operations-protocol-and-backend.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-204443_11_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-204443_12_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-135740
- **Evidence revision**: eb302c61e2b68fa3ac915d413bcb3ac478ec13f7
- **Related target files**: `scripts/db/store_impl.py`, `scripts/db/store_protocols.py`, `scripts/db/__init__.py`, `tests/db/test_db_store_impl.py`, `scripts/agent/session_store_repo.py`, `tools/check_docstrings_baseline.txt`, `tools/check_suppression_justification.py`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`, `registry/manifests/invariant_coverage.yaml`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background / Required Changes; `rg` inventory 2026-12-21 | `scripts/db/store_impl.py` | 1, 4 | AC-001 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-001 | Required Changes (deletion list) | `tests/db/test_db_store_impl.py` | 1, 2 | AC-001 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-002 | Constraints (helpers stay); `scripts/db/store_protocols.py:6-8`, `:60-145` | `scripts/db/store_protocols.py` | 1 | AC-002 | `tests/db/test_embedding_dimension.py` | Explicit in issue |
| REQ-001 | Target Files or Areas; `scripts/db/__init__.py:9,60-63,88,90` | `scripts/db/__init__.py` | 1 | AC-001 | `tests/db/test_db_public_api.py` | Explicit in issue |
| REQ-003 | Required Changes ("No import-rule text continues..."); `scripts/agent/session_store_repo.py:62` | `scripts/agent/session_store_repo.py` | 2 | AC-003 | N/A | Derived from Step 2 verification |
| REQ-004 | Step 2 verification: stale entries fail their checkers; `tools/check_docstrings_baseline.txt:100` | `tools/check_docstrings_baseline.txt` | 2 | AC-004 | N/A | Derived from Step 2 verification |
| REQ-004 | Step 2 verification; `tools/check_suppression_justification.py:80` | `tools/check_suppression_justification.py` | 2, 4 | AC-004 | `tests/tools/` | Derived from Step 2 verification |
| REQ-003 | Documentation Impact; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:30,38` | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 3 | AC-003 | N/A | Explicit in issue |
| REQ-003 | Documentation Impact; `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md:25,29` | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 3 | AC-003 | N/A | Explicit in issue |
| REQ-003 | Step 2 verification: `docs/41_db/db_05_api_and_operations-protocol-and-backend.md:22,28` documents the removed surface | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 3 | AC-003 | N/A | Derived from Step 2 verification |
| REQ-005 | Step 2 verification; `registry/manifests/invariant_coverage.yaml:476` expects this maintainer decision | `registry/manifests/invariant_coverage.yaml` | 3 | AC-005 | `tests/tools/test_check_adr_invariant_matrix.py` | Derived from Step 2 verification |
| REQ-005 | Step 2 verification; `docs/10_adr/adr_01_index.md:238,240` unverified-scope rows | `docs/10_adr/adr_01_index.md` | 3 | AC-005 | `tests/tools/test_check_adr_invariant_matrix.py` | Derived from Step 2 verification |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-204443 -->

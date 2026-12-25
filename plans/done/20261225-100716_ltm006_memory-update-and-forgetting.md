## Goal
- A failure that was fixed becomes resolved, an entry replaced by a newer statement of the same type is no longer injected, and retention can remove resolved duplicates and resolution pairs.

## Priority
Medium

## Scope
- **In-Scope**: lifecycle rules for resolution, supersede and recurrence; the retrieval exclusion of superseded entries; the retention relation rule; tests; documentation.
- **Out-of-Scope**: extraction classification; new states, relation types or schema changes; expiry of unresolved rows by age; semantic (embedding) linking of a fix to a failure.
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD. The linking rules assume that a negated fix creates no resolution (ltm005) and that a session history is not extracted twice (ltm010). Repository scope comes from ltm008.
  - **Depends on**: plans/20261225-095226_ltm005_memory-extraction-false-positives.md | phase all | without it a negated or proposed fix would resolve a failure.
  - **Depends on**: plans/20261225-094242_ltm010_memory-extraction-position-persistence.md | phase all | repeated extraction of old messages would reopen resolved failures.
  - **Depends on**: plans/20261225-100148_ltm008_memory-repository-scoping.md | phase all | the candidate scope is the repository identity, and both change the duplicate search.

## Background
Filed from a review at `fb87250b3`. Re-verified at HEAD:

- Only `resolution` events are created resolved. No code changes the state afterwards.
- Retention deletes only resolved or verified rows without any relation. `duplicate_of` relations therefore protect duplicated rows, and retrieval ignores them.
- `resolution_of` exists in the vocabulary and is never written.
- One message yields one event per type with identical content, and the near-duplicate search does not filter by type, so it links different types of one message as duplicates.
- Correction to the Issue: that per-type periods do not reach unresolved rows is a documented decision, not an oversight. ADR-008 DD-23 states that age alone never authorizes deletion, and the memory specification protects unresolved rows.

Measurement (2026-12-25, configured embedding server on the local network, synthetic sentences only): a fix is 0.65 to 0.98 away from its own failure in 10 pairs, but a different failure of the same subsystem came as close as 0.62. Distance cannot decide which failure a fix belongs to.

## Problem
Retention periods have little effect, and old and new statements are recalled side by side.

## Reason for Change
Recall quality degrades and the database grows.

## Implementation Intent
Use only the existing state and relation vocabulary. Link conservatively, hide superseded rows without deleting them, and let relations that record history stop blocking retention.

## Requirements
- `REQ-001`: when a `resolution` event is stored or matches a stored one, an unresolved failure of the same repository and session MUST be marked `resolved` with a `resolution_of` relation if its normalized content equals the resolution's, or if it is the only distinct unresolved failure of that session. Otherwise nothing changes. The rows it supersedes are resolved with it.
- `REQ-002`: a near-duplicate `duplicate_of` relation MUST be written only between events of the same type.
- `REQ-003`: a row that is the target of a `duplicate_of` relation from a row of the same type MUST NOT be returned by retrieval. It stays stored.
- `REQ-004`: exact-hash dedup MUST ignore superseded rows, so a restated older statement becomes the newest one. An exact repeat of a resolved failure MUST set it back to `unresolved`.
- `REQ-005`: retention MUST treat only `evidence_of` relations as protecting. State, importance and age rules stay unchanged.
- `REQ-006`: the documentation MUST state the lifecycle rules.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify: add the resolve and reopen writes and the queries for superseded rows and open failures. | This module owns canonical writes and no state update exists. | `REQ-001`, `REQ-004` / `AC-1`, `AC-4` | `scripts/agent/memory/write_ops.py` `increment_recurrence`, `write_relation`; no state update (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify the persist path: skip superseded rows in the dedup index, reopen on repeat, filter near duplicates by type, and link failures when a resolution is persisted. | The lifecycle rules act at write time. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-2`, `AC-4` | `scripts/agent/memory/ingestion.py` `_persist_event_with_dedup`, `_canonical_neighbor_ids` with `limit=5` (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify both search statements: exclude superseded rows. | Retrieval ignores relations. | `REQ-003` / `AC-2` | `scripts/agent/memory/retriever.py` `_build_search_query`, `knn_search` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Verified |
| `scripts/db/episodic_retention.py` | Modify the relation clause of the protection predicate: `evidence_of` only. | Every relation blocks deletion. | `REQ-005` / `AC-3` | `scripts/db/episodic_retention.py` `_PROTECTION_SQL` `NOT EXISTS` (checked in Step 2) | `tests/db/test_episodic_retention.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify: add lifecycle cases on a temporary database. | No case covers state changes. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-2`, `AC-4` | `tests/agent/memory/test_memory_layer.py` `test_near_duplicate_links_through_write_relation` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: add superseded-exclusion cases for text, vector and hybrid search. | New rule. | `REQ-003` / `AC-2` | `tests/agent/memory/test_memory_retriever.py` has no relation case (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify the test schema: add the relations table. | The search now reads it. | `REQ-003` / `AC-2` | prototype run failed with `no such table: episodic_relations` (checked in Step 3) | itself | Verified |
| `tests/db/test_episodic_retention.py` | Modify: add cases for resolved rows linked by `duplicate_of` and `resolution_of`, and for orphan relations. | Only the `evidence_of` case exists. | `REQ-005` / `AC-3` | `tests/db/test_episodic_retention.py` `_insert_relation` inserts `evidence_of` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the retention and duplicate statements: lifecycle rules and the protecting relation. | It states that any relation protects and defines no transitions. | `REQ-006` / `AC-5` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md:59` protection order; `:110` `duplicate_of` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the filtering note: superseded rows are not returned. | It lists the retrieval filters. | `REQ-006` / `AC-5` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:55` filter note (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/episodic_values.py` | State and relation vocabulary; unchanged. | `REQ-001` |
| `scripts/db/schema_sql.py` | Relation primary key and cascade; unchanged. | `REQ-001`, `REQ-005` |
| `scripts/agent/memory/extract.py` | Event order per message and initial state; unchanged. | `REQ-001` |
| `scripts/agent/memory/scoring.py` | Already ranks resolved rows; unchanged. | `REQ-001` |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | DD-23 state-aware retention; unchanged. | `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a failure followed in its session by its fix becomes resolved; with two distinct open failures and a differing fix, both stay unresolved; another session or repository is untouched.
- `AC-2` (`REQ-002`, `REQ-003`): a newer near-duplicate of the same type hides the older one from text, vector and hybrid search; events of different types of one message are not linked and none is hidden by the other.
- `AC-3` (`REQ-005`): a resolved row past its period with a `duplicate_of` or `resolution_of` relation is deleted and leaves no orphan; an `evidence_of` participant and every unresolved row survive.
- `AC-4` (`REQ-004`): restating a superseded statement creates the newest row; repeating a resolved failure reopens it.
- `AC-5` (`REQ-006`): the pages match the behaviour and the documentation gates pass.

## Tests
- `tests/agent/memory/test_memory_layer.py` (`REQ-001`, `REQ-002`, `REQ-004`): each branch of the linking rule, same message, later turn, no session, no embedding.
- `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` (`REQ-003`).
- `tests/db/test_episodic_retention.py` (`REQ-005`).

## Documentation Impact
Memory lifecycle statements on two pages (`REQ-006`). No ADR: no new state or relation, and DD-23 stays true.

## Assumptions
- Decision D-1 (unresolved rows): they still never expire by age. Deletion cannot be undone, ADR-008 DD-23 forbids age alone, and open failures and findings are the point of memory. The Issue's "where intended" is read as: resolved failures and resolved duplicates. Superseded unresolved rows are hidden, not deleted. Follow-up for the owner: whether informational types (`investigation_result`, `work_result`, `decision_history`) need an end state.
- Decision D-2 (linking): same session only, identical content or a single open failure. Rejected: distance-based linking (measurement above); all open failures of the session (would expire unrelated ones). A fix made in a later session does not resolve the failure.
- Decision D-3 (supersede): newer wins within one type; reversible by deleting the relation. Existing cross-type links are ignored by the exclusion.
- Decision D-4 (retention): `duplicate_of` and `resolution_of` record history and no longer protect. The first retention run after deploy can delete rows that were protected before; the run is started by the operator.
- Overlap judgments (compatible): ltm001, ltm002, ltm004 and ltm007 change other statements of the shared modules and pages; cmdrm001 has only completed rows; the sequencing overlaps are the Depends on entries.- Adversarial verification (2026-12-25): no counter-evidence. A message stating both a failure and its fix yields identical content, so the identical-content rule links them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How many stored rows the changed retention rule makes deletable. | Production databases were not read. | The deploy hand-off backs up the session database before the first run. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/write_ops.py` | Modify | Medium: memory lifecycle | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium: memory lifecycle | 10 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: memory lifecycle | 11 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/episodic_retention.py` | Modify | Medium: memory lifecycle | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low: test only | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify | Low: test only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_episodic_retention.py` | Modify | Low: test only | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation or generated | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation or generated | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: write path, retrieval and retention change together.

- Supersede condition, used in both searches and as a query for dedup: a `duplicate_of` relation whose target is the row and whose source has the same `event_type`.
- Linking runs when a resolution is persisted, so only failures already stored or earlier in the batch are candidates. The state update, the superseded rows and the relation (`INSERT OR IGNORE`) are one transaction.
- The neighbour search asks for 20 candidates and keeps those of the event's type, because other types of the same message are at distance 0.
- The new event is the relation source and the older one the target, as the ingestion code writes it today. Without embeddings no near-duplicate relation is written; only identical content and the single-failure rule act.
- A failed lifecycle write is logged and does not stop ingestion, as relation writes do today.
- Retention deletes relation rows through the existing cascade. Deleting a superseding row removes its relation, so an older row that is still stored (for example one protected by importance) becomes visible again.

Consumer scan: `run_retention` is called by the session maintenance service; `write_relation` by ingestion only.

Persisted-schema checklist: no DDL change. Item 7: existing `duplicate_of` rows gain a meaning (hide the older same-type row); rows are kept, and D-4 records the retention effect.

Prototype (scratch copy): with the exclusion clause and the retention change, only the test schema without the relations table failed.

## Implementation steps
1. **Phase 1: Writes**
   - [ ] Add the writes and queries to `scripts/agent/memory/write_ops.py` and apply the rules in `scripts/agent/memory/ingestion.py` (`REQ-001`, `REQ-002`, `REQ-004`).
2. **Phase 2: Retrieval and retention**
   - [ ] Update `scripts/agent/memory/retriever.py` (`REQ-003`) and `scripts/db/episodic_retention.py` (`REQ-005`).
3. **Phase 3: Tests**
   - [ ] Update `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` and `tests/db/test_episodic_retention.py` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`); confirm the new cases fail before Phases 1 and 2.
4. **Phase 4: Documentation**
   - [ ] Update `docs/23_agent/agent_11_01_memory-overview-and-modes.md` and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (`REQ-006`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision. State that the session database is backed up before the first retention run.

### Release units
**Unit**: lifecycle | **Phases**: 1, 2, 3 | **Reason**: the exclusion without the type filter would hide rows through cross-type links, and the tests need both.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/`, `tests/db/test_episodic_retention.py` | Integration (temporary database) | `uv run pytest tests/agent/memory tests/db/test_episodic_retention.py tests/integration/test_session_recovery.py tests/agent/test_session_memory_boundary.py` | pass | Not run on the unchanged tree for this set; the memory package passed 360 tests |
| `scripts/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: a fix of an uncaptured problem resolves the only open failure of the session. → **Mitigation**: the relation records the link, the row stays for its full period, and an exact repeat reopens it.
- **Risk**: a near duplicate that states the opposite hides the older row. → **Mitigation**: the threshold 0.3 keeps only near-identical text (an opposite decision measured 0.43); rows are kept.
- **Risk**: retention deletes more rows than before. → **Mitigation**: operator-run with confirmation; only resolved rows below the importance threshold and past their period; backup in the hand-off.
- **Risk**: the added subquery slows retrieval. → **Mitigation**: the relations table primary key starts with the source and the table is small; the implementer checks the query plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Writes | In Progress | — | — |  |
| 2 | Retrieval and retention | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-124144_01_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-124144_02_scripts_agent_memory_ingestion.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-124144_03_scripts_agent_memory_retriever.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-124144_04_scripts_db_episodic_retention.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-124144_05_tests_agent_memory_test_memory_layer.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-124144_09_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-124144_10_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211818_ltm006_memory-update-and-forgetting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-100716
- **Evidence revision**: de1df5677cd7ae02120100248661b8511a479186
- **Related target files**: `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/retriever.py`, `scripts/db/episodic_retention.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py`, `tests/db/test_episodic_retention.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-4 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-004 | Implementation Intent | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-4 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/ingestion.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Step 2 evidence | `scripts/agent/memory/ingestion.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent | `scripts/agent/memory/ingestion.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `scripts/agent/memory/retriever.py` | 2 | AC-2 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/db/episodic_retention.py` | 2 | AC-3 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_layer.py` | 3 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Step 2 evidence | `tests/agent/memory/test_memory_layer.py` | 3 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent | `tests/agent/memory/test_memory_layer.py` | 3 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_regression_memory_branch.py` | 3 | AC-2 | `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-005 | Required Changes | `tests/db/test_episodic_retention.py` | 3 | AC-3 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-124144 -->

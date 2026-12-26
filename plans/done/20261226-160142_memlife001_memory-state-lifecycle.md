## Goal
- Let retention delete every configured event type when no other protection applies, and record a failure as resolved only when the evidence ties the resolution to it.

## Priority
High

## Scope
- **In-Scope**: Which event types carry a resolution state, the retention predicate, source-order persistence, and the failure-resolution matching rule.
- **Out-of-Scope**: Retention scheduling; the importance protection threshold; a writer for the `verified` state; splitting of long messages (the memextract001 Plan stores one evidencing statement per message).
- **Dependencies**: N/A: none. The memextract001 Plan changes the same extraction files and is ordered after this one.

## Background
Retention is configured per event type and protects unresolved rows (`docs/23_agent/agent_11_01_memory-overview-and-modes.md`, Episodic Memory).

## Problem
- Confirmed: `_make_event` in `scripts/agent/memory/extract.py` stores every type except `resolution` as `unresolved`; only failures have a path to `resolved` (`resolve_failures` in `scripts/agent/memory/write_ops.py`); no code sets `verified`. Retention in `scripts/db/episodic_retention.py` expires only resolved or verified rows, so `review_finding`, `investigation_result`, `work_result`, and `decision_history` rows never expire.
- Confirmed (reproduced): `extract_memories` orders candidates by importance and `scripts/agent/memory/ingestion.py` persists in that order, resolving only failures already stored. When the resolution has the higher importance, the failure stays `unresolved` with no relation. The defect depends on the importance order, not on every history.
- Confirmed (reproduced): a resolution message that names the problem ("fixed the timeout") also yields a `failure` event with the same content. If it is persisted after the `resolution`, it stays `unresolved` for good.
- Confirmed (existing test `test_the_fix_resolves_the_only_open_failure` in `tests/agent/memory/test_memory_lifecycle.py`): the single-open-failure rule resolves a failure that shares no term with the fix statement, so any later fix statement can close an unrelated failure.
- Confirmed (reproduced): a failure longer than the 500-character content limit is stored as several distinct `failure` rows, and the single-open-failure rule never resolves them.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Only `failure` carries a resolution state. The retention state rule applies to stateful types only, so existing rows need no migration. Selected events are persisted in source order, and resolution needs equal content or a shared significant term with exactly one open failure.

## Requirements
- `REQ-001`: The stateful event types MUST be declared once in `shared.episodic_values` and contain `failure` only.
- `REQ-002`: Retention MUST apply the resolution-state protection to stateful types only, keep importance, `evidence_of`, age, and unmapped-type protection unchanged, and need no data change for existing rows.
- `REQ-003`: The importance-limited selection MUST be persisted in source order: message order, then the declared type order within a message.
- `REQ-004`: A resolution MUST resolve every open failure of the same repository and session with equal normalized content, and additionally one failure with different content only when it is the only such failure sharing a significant term with the resolution.
- `REQ-005`: The retention and state rules MUST be stated in the memory overview document.
- `REQ-006`: ADR-008 DD-23 MUST state that the resolution-state protection applies to event types that have a resolution state. This amendment needs formal ADR approval and is not approved by this Plan.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/statement_filter.py` | Modify: add a pure function that returns the significant terms of a text (ASCII words of 4 or more characters and katakana or kanji runs of 2 or more, without stop words and evidence keywords). | The matching rule needs a term extractor. | REQ-004 | `asserts`, `authored_text` (checked in Step 3) | `tests/agent/memory/test_memory_lifecycle.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify `extract_memories` to select by importance and then restore source order. | Persist order decides whether a failure exists when its resolution is stored. | REQ-003 | `candidates.sort(key=lambda e: e.importance, reverse=True)` (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify `MemoryIngestionService._apply_lifecycle` with the two-part match. | The sole-open-failure rule closes unrelated failures. | REQ-004 | `_apply_lifecycle`, `open_failures` call (checked in Step 2) | `tests/agent/memory/test_memory_lifecycle.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: add source-order tests. | New behavior needs coverage. | REQ-003 | Extraction tests (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_lifecycle.py` | Modify: add same-history resolution and unrelated-fix tests; update tests that rely on the sole-open rule. | `test_the_fix_resolves_the_only_open_failure` pins the old rule. | REQ-003, REQ-004 | `test_the_fix_resolves_the_only_open_failure` (checked in Step 2) | itself | Verified |
| `scripts/shared/episodic_values.py` | Modify: add the stateful event type tuple. | `db` may import only `shared`. | REQ-001 | `EXPIRING_RESOLUTION_STATES` (checked in Step 3) | `tests/db/test_episodic_retention.py` | Verified |
| `scripts/db/episodic_retention.py` | Modify `_PROTECTION_SQL` and `_protection_predicate` so that the state rule is limited to stateful types. | Stateless rows never expire today. | REQ-002 | `_PROTECTION_SQL` `resolution_state IN` clause (checked in Step 2) | `tests/db/test_episodic_retention.py` | Verified |
| `tests/db/test_episodic_retention.py` | Modify: add one expiry test per configured type and keep the protection tests. | Acceptance criterion of the Issue. | REQ-001, REQ-002 | `TestProtectionPrecedence` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the Episodic Memory retention bullet and the Lifecycle rules list. | They state the old rules. | REQ-005 | `Retention is configurable per event type`, `Lifecycle rules` (checked in Step 3) | N/A: documentation only | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify DD-23 and INV-21 wording after approval. | The decision text says state protection without limiting it to stateful types. | REQ-006 | DD-23, INV-21, Approval section (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/write_ops.py` | `open_failures` and `resolve_failures` contract. | REQ-004 |
| `config/agent.toml` | The six configured periods. | REQ-002 |
| `tests/agent/memory/test_memory_extract_eval.py` | Evaluation set that must not regress. | REQ-003 |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Acceptance Evidence Standard for REQ-006. | REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): A retention run deletes an expired, below-threshold, unreferenced row of each of the six configured types, `failure` only when resolved.
- `AC-2` (REQ-003): A failure followed by its resolution in one history ends `resolved` with a `resolution_of` relation, also when the resolution has the higher importance and when the resolution message itself names the failure.
- `AC-3` (REQ-004): A fix statement that shares no term with the only open failure leaves it `unresolved`; two open failures that both share a term stay `unresolved`.
- `AC-4` (REQ-005): The memory overview states which types carry a state and the matching rule.
- `AC-5` (REQ-006): DD-23 is amended and the approval is recorded in the ADR Approval section.

## Tests
- REQ-001, REQ-002: one expiry case per type; unresolved `failure` still protected; stateless `unresolved` row below the threshold deletable; unmapped type still protected.
- REQ-003: order of the returned events; same-history failure and resolution with higher resolution importance; resolution message that also yields a `failure`.
- REQ-004: equal content; one shared term; no shared term; two candidates sharing a term; Japanese term.
- REQ-005, REQ-006: documentation gates.

## Documentation Impact
The memory overview (REQ-005) and ADR-008 (REQ-006).

## Assumptions
- `review_finding`, `investigation_result`, `work_result`, and `decision_history` have no path to a resolved state and are records of something that happened.
- A missed resolution is preferred to a false one: a false one leads to deletion, a missed one to retention.
- Rows stored as `resolution` keep their `resolved` state.
- Compatible overlap with the open mypy-cleanup Plans (tmagent001, tmdb001): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): only `failure` is stateful. Alternative rejected: store other types as `resolved`, which needs a data change and alters the recurrence extension. | ADR approval of REQ-006 | Phase 2 waits for the maintainer's ADR-008 approval | False |
| UNK-02 | How often a real fix statement shares no term with its failure. | No production sample | Review the unresolved failure count after deployment | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/statement_filter.py` | Modify | Low | 1 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/memory/extract.py` | Modify | Medium: persistence order | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium: lifecycle state | 12 | High (94% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low | 6 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/memory/test_memory_lifecycle.py` | Modify | Low | 2 | High (100% single author) | not applicable (not deployed) |
| `scripts/shared/episodic_values.py` | Modify | Low: additive constant | 1 | High (100% single author) | not applicable (not deployed) |
| `scripts/db/episodic_retention.py` | Modify | High: deletes data | 5 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_episodic_retention.py` | Modify | Low | 8 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 21 | High (100% single author) | not applicable (not deployed) |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low: needs approval | 18 | High (100% single author) | not applicable (not deployed) |

## Design
Retention predicate: `(event_type NOT IN (<stateful>) OR resolution_state IN (<expiring>))` replaces `resolution_state IN (<expiring>)`. The period `CASE` still yields NULL for an unmapped type, so unknown types stay protected. `count_blocked_events` derives from the same predicate.

Effect to disclose at deployment: rows of the four stateless types older than their period become deletable at the next retention run.

Matching: `matched = exact ∪ overlap`, where `overlap` is the failure content that shares a significant term, only when exactly one distinct non-exact content does.

Source order: keep the index of each candidate, cut to `max_events_per_session` by importance, then sort by the index. A shutdown deadline now drops the latest messages instead of the least important ones.

Consumer scan: `EXPIRING_RESOLUTION_STATES` has one consumer (`db/episodic_retention.py`); `run_retention` is called by `db_maintenance_service`, unchanged. Module size: all files stay below 32768 B.

## Implementation steps
1. **Phase 1: Source order and matching**
   - [ ] Add the significant-term function (REQ-004; `scripts/agent/memory/statement_filter.py`)
   - [ ] Restore source order after selection (REQ-003; `scripts/agent/memory/extract.py`)
   - [ ] Change the failure match (REQ-004; `scripts/agent/memory/ingestion.py`)
   - [ ] Add extraction order tests (REQ-003; `tests/agent/memory/test_memory_extract.py`)
   - [ ] Update and add lifecycle tests (REQ-003, REQ-004; `tests/agent/memory/test_memory_lifecycle.py`)
2. **Phase 2: Retention rule (starts after ADR approval)**
   - [ ] Add the stateful type tuple (REQ-001; `scripts/shared/episodic_values.py`)
   - [ ] Limit the state rule in the predicate (REQ-002; `scripts/db/episodic_retention.py`)
   - [ ] Add per-type retention tests (REQ-001, REQ-002; `tests/db/test_episodic_retention.py`)
3. **Phase 3: Documentation**
   - [ ] Update retention and lifecycle rules (REQ-005; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
   - [ ] Amend DD-23 and INV-21 and record the approval (REQ-006; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/episodic_retention.py` | Unit | `uv run pytest tests/db/test_episodic_retention.py tests/db/test_db_maintenance.py` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| `scripts/agent/memory/ingestion.py` | Unit/Integration on a temporary database | `uv run pytest tests/agent/memory` | All pass | Passed within the baseline run |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: Retention deletes more rows than operators expect at the first run. → **Mitigation**: State it in the document and the report; importance and `evidence_of` protection stay.
- **Risk**: The stricter match leaves failures unresolved, so they never expire. → **Mitigation**: Accepted trade-off, recorded in Unknowns.
- **Risk**: Phase 2 is implemented without ADR approval. → **Mitigation**: Phase 2 is gated on the approval record.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Source order and matching | Completed | — | 20261226-172910 |  |
| 2 | Retention rule (starts after ADR approval) | Blocked | — | — | Not implemented: awaiting maintainer approval of the ADR-008 DD-23 amendment (REQ-006). Procedures 06-08 stay open. |
| 3 | Documentation | In Progress | — | — | Lifecycle rules landed (procedure 09 open for the retention bullet); ADR amendment (procedure 10) not made. Generated manifest registry/manifests/memory_api.yaml and agent_11_04 reference regenerated for significant_terms (fallout). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | ADR-008 DD-23 amendment (REQ-006) has no maintainer approval | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-172641_01_scripts_agent_memory_statement_filter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-172641_02_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-172641_03_scripts_agent_memory_ingestion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-172641_05_tests_agent_memory_test_memory_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-172641_06_scripts_shared_episodic_values.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-172641_07_scripts_db_episodic_retention.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-172641_08_tests_db_test_episodic_retention.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261226-172641_09_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261226-172641_10_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152532_memlife001_memory-state-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160142
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/memory/statement_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_lifecycle.py`, `scripts/shared/episodic_values.py`, `scripts/db/episodic_retention.py`, `tests/db/test_episodic_retention.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Problem, fourth item; Required Changes | `scripts/agent/memory/statement_filter.py` | 1 | AC-3 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Problem, second and third items | `scripts/agent/memory/extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-004 | Problem, fourth item; Required Changes | `scripts/agent/memory/ingestion.py` | 1 | AC-3 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Problem, second and third items | `tests/agent/memory/test_memory_extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-003 | Problem, second and third items | `tests/agent/memory/test_memory_lifecycle.py` | 1 | AC-2 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Problem, fourth item; Required Changes | `tests/agent/memory/test_memory_lifecycle.py` | 1 | AC-3 | `tests/agent/memory/test_memory_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Unresolved Questions | `scripts/shared/episodic_values.py` | 2 | AC-1 | `tests/db/test_episodic_retention.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item; Constraints | `scripts/db/episodic_retention.py` | 2 | AC-1 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |
| REQ-001 | Unresolved Questions | `tests/db/test_episodic_retention.py` | 2 | AC-1 | `tests/db/test_episodic_retention.py` | Derived from confirmed evidence |
| REQ-002 | Problem, first item; Constraints | `tests/db/test_episodic_retention.py` | 2 | AC-1 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-4 | Documentation gates | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 3 | AC-5 | Documentation gates | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-172641 -->

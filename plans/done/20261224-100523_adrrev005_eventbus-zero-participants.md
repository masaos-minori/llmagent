## Goal
- State in ADR-006, as a pending amendment, that an Event is purge-eligible when no retention participant is registered, and tie the re-evaluation of participant registration to the introduction of the first EventBus consumer; add an explicitly named test of that behavior.

## Priority
Medium

## Scope
- **In-Scope**: one ADR-006 sentence for Decision Details 18/19 plus a Review Trigger, the pending bullet and ledger entry, and one explicit unit test.
- **Out-of-Scope**: any change to the purge SQL or to when participants register; ADR-013 text; enabling retention.
- **Dependencies**: N/A: none.

## Background
- `scripts/eventbus/retention.py` `_ELIGIBLE_EVENT_SQL` and `_BLOCKED_COUNT_SQL` block an Event on an unacknowledged active participant via `NOT EXISTS`; with zero participants only a pending or failed `dlq_outbox` row or the legal hold blocks a purge.
- ADR-006 Decision Detail 18 registers a participant in the transaction of its first successful ACK; Decision Detail 14 states that no producer or consumer is defined and that this is intentional.
- Retention is inert by default: `config.py` defaults `retention_enabled` to False, `config/eventbus.toml` sets it false with a comment that no purge runs until it is flipped in a planned window.
- `test_eligibility_is_oldest_first_by_seq` purges with no participant registered, so the behavior is covered implicitly but never named. ADR-013's first Review Trigger is "A first publisher or consumer client of any kind is added to the EventBus"; ADR-006's Review Triggers are generic.

## Problem
Once retention is enabled and before a consumer first ACKs, every Event is purge-eligible, so a future consumer could miss Events published before its first ACK. The ADR states neither the consequence nor when to revisit it.

## Reason for Change
Not time-sensitive (no consumer exists, retention is disabled), but the first consumer introduction would silently expose the gap; the cost of stating it now is one sentence.

## Implementation Intent
No design or code change. State the consequence in Decision Detail 19, add a Review Trigger that points at the first-consumer trigger (re-evaluate registering participants at authorization or first subscription), record the wording as a pending amendment (it adds a stated consequence to approved decision text), and name the behavior with a test.

## Requirements
- `REQ-001`: ADR-006 states the zero-participant eligibility and a Review Trigger for the first consumer, with a pending bullet and a ledger entry.
- `REQ-002`: A named unit test asserts that with no registered participant and no blocker the oldest Event is purged, and that a registered unacknowledged participant blocks it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify Decision Detail 19, the Review Triggers list, and the Approval Record (pending bullet only). | The consequence is unstated. | `REQ-001`, `AC-1` | Decision 19 defines purge eligibility by active participants; Review Triggers lines 325-333 are generic (checked in Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the ledger by adding one entry (next free `AAL-NNN`). | A pending bullet must cite a ledger entry (Part 5). | `REQ-001`, `AC-1` | Part 5 Rules; `AAL-044` shows the layout (checked in Step 3) | N/A: documentation | Verified |
| `tests/eventbus/test_eventbus_retention.py` | Modify by adding the explicit zero-participant test. | Names the behavior the ADR will state. | `REQ-002`, `AC-2` | Helpers `_insert_event`, `_participant`, `_delivery`, and the `db` fixture exist; the oldest-first test already purges with no participant (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/retention.py` | Purge eligibility SQL. | `REQ-002` |
| `config/eventbus.toml` | Shows `retention_enabled = false`. | `REQ-001` |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Source of the first-consumer Review Trigger. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): ADR-006 contains the sentence and the Review Trigger and a pending bullet citing a ledger entry that exists; `uv run python tools/check_adr_structure.py`, `check_adr_authority.py`, and `run_validation_gates.py` pass.
- `AC-2` (`REQ-002`): the new test passes on the current code and fails if the eligibility query treated an empty participant set as a blocker (verified by reading the SQL, not by mutating production code).

## Tests
- `REQ-002`: one test with no participant (purged) and one assertion with an unacknowledged active participant (blocked), in `tests/eventbus/test_eventbus_retention.py`; run `uv run pytest tests/eventbus/test_eventbus_retention.py -q`.

## Documentation Impact
- ADR-006 (Decision Detail 19, Review Triggers, Approval Record) and the governance ledger.

## Assumptions
- No code change is wanted (the issue's recommendation); retention stays disabled.
- Compatible overlap on `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with the other Plans that add or remove ledger entries: each takes the next free `AAL-NNN` at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the deployed `/opt/llm` configuration also keeps retention disabled. | The host cannot reach the deployment from this plan. | Owner check at enablement time. | False |
| UNK-02 | The agent-reported gap between ADR-006 Decisions 18/19 and ADR-013 `consumer_authorization`. | Not verified. | Handled by the ADR matrix-consistency Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |
| `tests/eventbus/test_eventbus_retention.py` | Modify | Low | N/A | N/A | none |

## Design
- Decision: document and test only. Rejected: registering participants at authorization time now (a design change without a consumer to validate it).
- Path A: two documentation files and one test; no interface or schema change (checked in Step 3).
- Consumer scan: not applicable (no symbol changes).

## Implementation steps
1. **Phase 1: ADR amendment**
   - [ ] Add the Decision Detail 19 sentence, the Review Trigger, and the pending bullet without approval text (`REQ-001`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
   - [ ] Add the ledger entry with the next free `AAL-NNN` (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Test**
   - [ ] Add the explicit zero-participant test (`REQ-002`; `tests/eventbus/test_eventbus_retention.py`).
3. **Phase 3: Verification**
   - [ ] Run `uv run pytest tests/eventbus/test_eventbus_retention.py -q`, the ADR checkers, and `uv run python tools/run_validation_gates.py`; no deploy step (documentation and a test only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/eventbus/test_eventbus_retention.py` | Unit | `uv run pytest tests/eventbus/test_eventbus_retention.py -q` | passes with the new test | Not run on host: the new test does not exist at plan time; hand off to code-implementation |
| ADR-006 and the ledger | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the sentence is read as a defect report → **Mitigation**: it states the consequence as current behavior and ties re-evaluation to the first-consumer trigger.
- **Risk**: approval text is written by the implementer → **Mitigation**: the bullet states pending only; approver and date stay "Not recorded".

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-006 amendment and ledger entry | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Explicit zero-participant test | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-103023_01_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103023_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095253_adrrev005_eventbus-zero-participants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100523
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `tests/eventbus/test_eventbus_retention.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 1 | AC-1 | `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (test), Testing Expectations | `tests/eventbus/test_eventbus_retention.py` | 2 | AC-2 | `tests/eventbus/test_eventbus_retention.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-103023 -->

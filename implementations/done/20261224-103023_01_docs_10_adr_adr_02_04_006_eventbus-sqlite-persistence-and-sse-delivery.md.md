## Goal
State the zero-participant consequence of Decision Detail 19 and its re-evaluation trigger as a pending amendment (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Decision Detail 19 (line 91), the Review Triggers list (line 325), and one `### Approval Record` bullet.

## Assumptions
- The ledger ID cited by the bullet is the one document 02 allocates.

- Retention is disabled by default (`retention_enabled = false` in `config/eventbus.toml`); the deployed value is unknown (UNK-01) and is not asserted anywhere.
- The pending form is used; the owner approval is not recorded and is not written here.
- Cross-plan: the store-count Plan also edits ADR-006 and the ledger on different lines (compatible).

## Design decisions
- Append one sentence to Decision 19 and one bullet to Review Triggers; keep the existing text.

## Alternatives considered
- Registering participants at authorization time now: rejected in the Plan Design (a design change without a consumer to validate it).

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure
- Append to Decision 19: when no retention participant is registered, no participant blocks a purge, so an Event is purge-eligible once no other blocker applies; this is the implemented behavior while retention is enabled and no consumer has registered.
- Add a Review Trigger bullet: the first EventBus consumer is introduced, so that participant registration at authorization time is re-evaluated.
- Add `- **Current Decision Approval (pending)**: ADR-006 Decision Detail 19 states the zero-participant purge eligibility and a Review Trigger for the first EventBus consumer; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.` at the end of the Approval Record list.

### Method
- Use Edit on the end of line 91, after the last Review Triggers bullet, and after the last Approval Record bullet.

### Details
- Do not add the wording 'by default retention is disabled' to the ADR; it is configuration, not decision text.
- Review the diff by hand; `check_adr_preservation.py` is not a gate for Approval edits.

### Companion test files
- `tests/eventbus/test_eventbus_retention.py`
  - Procedure: Add `test_event_is_purgeable_with_no_registered_participant` (new) to `TestRetentionEligibility` after `test_eligibility_is_oldest_first_by_seq`: insert one Event with `_insert_event`, assert no `retention_participants` row exists, run `retention.run_retention_cycle(db, clock=_fixed_clock())`, and assert the result is `{"status": "ok", "purged_seq": seq}` and `_row_counts(db, event_id)["events"] == 0`.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_retention.py -q -k no_registered_participant`; confirm the assertion on the participants table fails if a participant is inserted first.

## Compatibility considerations
- Documentation and one added test; no schema, API, or retention behavior changes.

## Security considerations
N/A: documentation and a test; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`
- `uv run pytest tests/eventbus/test_eventbus_retention.py -q`

## Completion criteria
- Decision 19, the Review Triggers list, and the pending bullet carry the amendment; the explicit test passes.

## Out of Scope
- Other Decision Details.

- Changing retention behavior, registering participants, and the ADR-006 / ADR-013 consistency question (UNK-02, the matrix-consistency Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-095253_adrrev005_eventbus-zero-participants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100523_adrrev005_eventbus-zero-participants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103023
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `tests/eventbus/test_eventbus_retention.py`

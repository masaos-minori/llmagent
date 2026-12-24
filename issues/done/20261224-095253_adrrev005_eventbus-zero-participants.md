# Document the zero-participant purge behavior of the EventBus retention policy

## Priority
Medium

## Summary
With no retention participant registered, every Event is purge-eligible. The ADR describes participants becoming registered at first ACK but does not state this consequence or a re-evaluation trigger.

## Background
- `scripts/eventbus/retention.py` `_ELIGIBLE_EVENT_SQL` and `_BLOCKED_COUNT_SQL` check unacknowledged active participants with `NOT EXISTS`; with zero participants the condition is true, so only the `dlq_outbox` blockers and the legal hold prevent purge.
- ADR-006 Decision 18 registers a participant in the transaction of its first successful ACK; Decision 14 states no consumer is currently defined.
- Adversarial verification result (narrows the first draft): retention is inert by default. `scripts/eventbus/config.py` defaults `retention_enabled` to False and `config/eventbus.toml` sets `retention_enabled = false` with a comment that no purge runs until it is flipped in a planned window; `retention_loop` does nothing while it is false. The zero-participant purge is therefore reachable only after an operator enables retention. The behavior is already exercised implicitly by `tests/eventbus/test_eventbus_retention.py` `test_eligibility_is_oldest_first_by_seq` (no participant is registered and the oldest Event is purged) but no test or ADR sentence names it.
- ADR-013 Review Triggers already start with "A first publisher or consumer client of any kind is added to the EventBus"; ADR-006's Review Triggers are generic and name neither retention nor a consumer.
- Evidence: Confirmed by reading the SQL and the configuration.

## Problem
Until a consumer ACKs once, retained Events are not protected, so eventbus.sqlite does not act as a durable log. A future consumer could miss Events published before its first ACK.

## Reason for Change
Not time-sensitive today (no consumer), but the first consumer introduction would silently expose the gap.

## Implementation Intent
Recommended: no design change now. State the behavior in ADR-006 and bind a re-evaluation (register at authorization or first subscription instead of first ACK) to the same trigger as ADR-013's first Review Trigger (introducing a consumer). Wording that adds a consequence is a decision-text change: use the pending form.

## Target Files or Areas
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` (Review Triggers)
- `scripts/eventbus/retention.py` (read only)

## Required Changes
- Add a statement of the zero-participant behavior and the re-evaluation trigger.
- Add an explicitly named test of the zero-participant purge result (an implicit one exists, see Background).

## Constraints
- No retention logic change. Owner approval record is written by the owner.

## Acceptance Criteria
- The ADR states the behavior and trigger; a test or matrix row evidences it.
- ADR checkers and validation gates pass.

## Testing Expectations
Add or point to one unit test of `run_retention_cycle` with zero participants (`uv run pytest tests/eventbus -q`).

## Documentation Impact
ADR-006 (decision text, matrix evidence), ADR-013 Review Triggers.

## Out of Scope
- Changing when participants register.

## Dependencies
- N/A: none (sibling check: `--grep "participant"` found only completed procedures).

## Unresolved Questions
- Whether the deployed `/opt/llm` configuration also keeps `retention_enabled = false`: 不明 (the repository default and `config/eventbus.toml` do).
- The agent-reported cross-ADR retention-participant gap (ADR-006 Decisions 18/19 versus ADR-013 `consumer_authorization`) is Needs confirmation.

## AI Implementation Instruction
Documentation and one test only. Do not alter the purge SQL.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095253
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `scripts/eventbus/retention.py`

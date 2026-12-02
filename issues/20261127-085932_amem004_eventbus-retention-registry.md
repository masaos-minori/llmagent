# Implement the EventBus retention-participant registry and safe purge

## Priority
High

## Summary
Record the pending retention-participant decision (only from a maintainer-supplied approval) and implement the persistent registry, explicit consumer lifecycle, legal holds, state-aware purge, replay floor, and an independent retention task.

## Background
Source: bundle item H-04. Verified against master on 2026-11-27:
- `Explicit in code`: `earliest_available_seq` and `replay_position_expired` appear in docs only and have no match under `scripts/` or `tests/`.
- `Documentation only`: Known Issue `EVENTBUS-002` (High, open) and the pending approval `AAL-042` (approver and date `Not recorded`) are in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; `AAL-042` covers the registry schema, registration rules, decommission procedure, and ownership.
- This overlaps the open issue `issues/20261125-103310_adrr004_eventbus-retention-replay.md`, which already files the purge, replay floor, HTTP 410, and health signals with a constraint not to implement the registry, purge, or maintenance task before `AAL-042` is approved and not to write approval text. This issue adds the registry lifecycle APIs, legal holds, and the independent retention task.
- Re-verify this issue against current source after that sibling is resolved or merged.

## Problem
EventBus cannot safely delete events without an authoritative, persistent set of retention participants. Connected subscribers, authorization generations, offsets, and delivery rows are incomplete proxies; treating disconnect, token expiry, or authorization TTL expiry as decommission would cause silent event loss.

## Reason for Change
`EVENTBUS-002` is High and open, and storage grows without bound. The registry, schema, lifecycle, purge predicate, replay behavior, health, and tests modify one EventBus boundary, so they are one issue.

## Implementation Intent
Use `eventbus.sqlite` as the source of truth for retention participation. Purge stays fail-closed unless every active participant has acknowledged the event or was explicitly decommissioned and no dead-letter, outbox, legal-hold, or lineage blocker remains.

## Target Files or Areas
- `scripts/eventbus/`, `tests/eventbus/`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `docs/24_eventbus/`, the EventBus API manifest under `registry/manifests/`
- EventBus configuration and deployment files under `config/` and `deploy/` (`Needs confirmation`)

## Required Changes
- Approval and contract: record the approval of a persistent EventBus-owned registry only from a maintainer-supplied decision, never an invented approver or date; define active participants as registered and not explicitly decommissioned; make registration and decommission explicit administrative actions; prohibit consumer-ID reuse; make normal decommission fail while unprocessed events remain; define forced decommission as a separate privileged and audited operation; define fail-closed purge for missing, unreadable, or inconsistent registry state; remove the pending ledger entry only after the ADR Approval Record is complete.
- Schema and implementation: add authoritative registry state (consumer ID, participant flag, registration and decommission time, actor, reason code, update time); keep last-seen and last-ack values derived or non-authoritative; add legal-hold state separately; add retention-task execution state, indexes, and uniqueness constraints; update the schema fingerprint and use archive and recreate on mismatch; implement dedicated registration, decommission, and forced-decommission APIs that do not reuse runtime authorization endpoints; ensure authorization TTL expiry cannot decommission; block purge when any participant or blocker state is uncertain; preserve unacknowledged events, pending or failed outbox rows, incomplete dead-letter work, legal holds, and required lineage; delete events and dependent rows as one referentially consistent unit; run retention independently from the dead-letter repair loop; implement `earliest_available_seq` and `latest_available_seq`; return HTTP 410 `replay_position_expired` for expired replay and subscribe positions; never silently advance consumer offsets; expose registry, retention, purge lag, failure, and readiness state.

## Constraints
- Do not use authorization state as the registry source of truth and do not delete events by age alone.
- Do not close `EVENTBUS-002` before implementation, documentation, and verification are complete.
- Do not implement the registry, purge, or task before the maintainer approves `AAL-042`; persisted-schema changes follow `rules/persisted-schema-change.md`.

## Acceptance Criteria
- The registry decision is approved and recorded correctly, by the maintainer.
- No purge occurs with an uncertain participant set and no orphan EventBus rows remain after a purge.
- Replay expiration is explicit, returns 410, and never changes an offset.
- ADR-006 retention invariants have real automated evidence or remain accurately marked incomplete.

## Testing Expectations
Registry schema and fingerprint; registration, duplicate registration, and ID reuse; normal and forced decommission; disconnect, token expiry, authorization TTL expiry, and restart are not decommission; missing or inconsistent registry fails closed; purge blockers and referential integrity; replay and subscribe 410; offset preservation; retention task lifecycle and shutdown; health and readiness. Run the validation sequence in `rules/toolchain.md`.

## Documentation Impact
ADR-006 evidence, the Approval Ledger, the Known Issue, and EventBus schema, administration, replay, retention, and health documents, handled in issues/20261127-085937_amem009_docs-manifests-sync.md and issues/20261127-085938_amem010_final-validation-gate.md. Follow `skills/DESIGN.md`.

## Out of Scope
- Deciding the registry model (a maintainer decision) and removing `events.jsonl` (issues/20261125-103311_adrr005_eventbus-jsonl-removal.md).

## Dependencies
- Overlaps issues/20261125-103310_adrr004_eventbus-retention-replay.md; fix order: resolve or merge that sibling first, or split ownership at plan time.
- Blocked by the maintainer's approval of `AAL-042`.
- Blocks issues/20261127-085937_amem009_docs-manifests-sync.md.

## Unresolved Questions
- `不明`: whether this issue should be merged into issues/20261125-103310_adrr004_eventbus-retention-replay.md (a user decision).
- `不明`: the approved registry schema, registration timing, decommission transitions, and maintenance boundaries (`AAL-042`).
- `不明`: which `config/` and `deploy/` files carry EventBus retention settings.

## AI Implementation Instruction
Stop before implementation if the `AAL-042` approval is not recorded. Never write approval text, an approver, or a date. Do not implement purge on age alone.

## Adversarial Verification (2026-12-02)
Most of the Background is stale: the sibling `adrr004` was executed and archived, and the retention engine exists on master.
- Refuted: "`earliest_available_seq` and `replay_position_expired` appear in docs only". They exist in `scripts/eventbus/schema.sql` (line 81), `retention.py` (`get_earliest_available_seq`), `replay_route.py` (lines 60, 77), `subscribe_route.py` (line 141, HTTP 410), and `health_route.py` (285), with tests `tests/eventbus/test_eventbus_retention.py`, `test_eventbus_replay_floor.py`, `test_eventbus_replay_subscribe.py`.
- Refuted: "pending approval `AAL-042` (approver and date `Not recorded`)". `AAL-042` in `governance_03_issue-and-uncertainty-management.md` records approver `masaos-minori (repository owner)`, date 2026-11-29, in a deliberately minimal form. The "Blocked by the maintainer's approval of `AAL-042`" dependency and the "Stop before implementation if the approval is not recorded" instruction are therefore obsolete.
- Refuted: "overlaps the open issue `adrr004`". `issues/20261125-103310_adrr004_eventbus-retention-replay.md` is in `issues/done/` (commit `4208eb063`, "execute the 37 retention and replay procedures"). The fix-order dependency is satisfied.
- Not confirmed: Known Issue `EVENTBUS-002` was not found in `governance_03` by `grep` (only `SHARED-004` to `SHARED-006` and `AAL-042` were located). Re-check before relying on "close `EVENTBUS-002`".
- Already implemented (do not re-plan): table `retention_participants` (`consumer_id`, `status` `active|decommissioned`, `registered_at`, `updated_at`); single-row `retention_state` (`earliest_available_seq`, `legal_hold`, `last_retention_result`, `last_retention_at`); state-aware eligibility SQL in `retention.py` (pending or failed `dlq_outbox`, unacknowledged active participant, global legal hold; no age criterion); one-event-per-cycle purge with dependent `consumer_delivery` and `dlq_outbox` rows; `retention_loop` as a task separate from the DLQ worker; `POST /admin/consumers/{consumer_id}/decommission` (`admin_route.py` 303); schema fingerprint gate with archive-and-recreate (`schema.py` uses `shared.schema_fingerprint`); health signals and thresholds in `config/eventbus.toml` (lines 58-75) and `scripts/eventbus/config.py` (103-116); retention is off by default (`retention_enabled = false`).
- Real gaps against this issue's Required Changes (the remaining scope): 
  1. Registration is implicit (first successful ACK, `delivery_repo.py` around line 235), as approved in `AAL-042`; this issue asks for explicit administrative registration. That is a change of an approved decision, not an implementation of it.
  2. The approved registry has no actor, reason code, or decommission time columns; this issue requires them. Also a change to the approved model.
  3. Normal versus forced decommission, and the "normal decommission fails while unprocessed events remain" rule: `admin_route.py` 303-375 updates the row to `decommissioned` unconditionally (no blocker check was seen); a forced variant does not exist.
  4. Consumer-ID reuse prohibition: not seen in code.
  5. Legal hold is one global flag read by the purge query; no API or admin route sets it (the only writers found are the schema default and tests); this issue asks for separate legal-hold state.
  6. `latest_available_seq` is documented (`eventbus_11_replay_endpoint.md` 68, ADR-006 line 98) but has no match under `scripts/`.
  7. Purge is one Event per cycle, so throughput is bounded by `retention_interval_seconds` (3600 s default); whether that is acceptable for the backlog is an open sizing question.
- Defect: items 1 to 2 and 5 contradict the "approved minimal form" and require a new, owner-supplied amendment of `AAL-042`/ADR-006 Decision Detail 18 before any code. The AI must not draft the approval.

## Proposed Realization Approach
- Re-scope this issue to a delta issue titled around "EventBus retention: close gaps beyond the minimal AAL-042 registry". Split into two units:
  - Unit A, no new approval needed: (a) add `latest_available_seq` to the replay response and health state, computed from `MAX(seq)` of retained events and covered by tests (file: `replay_route.py`, `health_route.py`, `retention.py`); (b) make normal decommission fail with a typed error while the participant still has unacknowledged events (reuse the blocker predicate in `_BLOCKED_COUNT_SQL`, restricted to the consumer); (c) a read-and-set admin operation for the existing `legal_hold` flag (ADMIN role, audited like decommission); (d) tests that disconnect, token expiry, authorization TTL expiry, and restart do not change `retention_participants` (search first; several may already exist in `test_authz_generation_ttl.py` and `test_eventbus_retention.py`).
  - Unit B, blocked on an owner decision: explicit registration, actor and reason columns, forced decommission, consumer-ID reuse prohibition, and per-event or per-consumer legal holds. Present the decision as options with consequences (additive columns are a schema change under `rules/persisted-schema-change.md` and, because EventBus uses an exact fingerprint with archive-and-recreate, an upgrade would archive the existing database; the owner must accept that) and stop.
- Re-run the sibling-based test inventory before planning, to avoid duplicating the 37 executed procedures; update the Documentation Impact to ADR-006 and `docs/24_eventbus/` wording only where Unit A changes behavior.
- Close nothing in the ledger from this issue until the evidence exists.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261127-085932
- **Related target files**: `scripts/eventbus/`, `tests/eventbus/`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/24_eventbus/`

## Goal
- Implement ADR-006 Decision Details 18 to 20 and INV-19 to INV-22: a persisted retention-participant registry with a state-aware purge transaction, a persisted replay floor enforced with HTTP 410 by `/replay` and `/subscribe`, and capacity/retention health signals whose critical levels make readiness false, closing Known Issue `EVENTBUS-002`. Implementation is gated on the maintainer approval `AAL-042`.

## Priority
High

## Scope
- **In-Scope**: participant registry and maintenance state tables; one-transaction state-aware purge with blocker checks; persisted `earliest_available_seq` replay floor enforced by `/replay` and `/subscribe` with HTTP 410 `replay_position_expired`; capacity and retention health signals with warning/critical levels and readiness behavior; `scripts/eventbus/schema.sql` retention-comment correction; tests and evidence registration in ADR-006, the ADR index, the invariant manifest, governance, and the EventBus operations docs.
- **Out-of-Scope**: deciding the registry model (maintainer decision, AAL-042); removal of `events.jsonl` (issue adrr005); changes to `scripts/db/` databases (retention is EventBus-local per the `eventbus-is-isolated` contract).
- **Dependencies**: blocked by the maintainer's approval of `AAL-042` and the status of `AAL-007` (governance ledger entries, not issues or plans). Coordinate the governance-evidence edits with issue adrr005 where both edit `governance_03_issue-and-uncertainty-management.md` evidence; sequencing note only, no ordering dependency bullet.

## Background
ADR-006 Decision Details 18 to 20 and INV-19 to INV-22 define state-aware retention, a replay floor, and capacity/readiness rules. Verified against master on 2026-11-28: no retention task, purge, replay-floor check, HTTP 410, or capacity signal exists under `scripts/eventbus/` (grep for `retention|purge|410|expired|capacity` finds only the capacity-warning checks in `health_route.py:129-138`); `scripts/eventbus/schema.sql:3,24,49` states "no row is deleted automatically; growth is an accepted risk"; the replay route has no floor check (`replay_route.py:30-60` reads through `fetch_events_since`, and its `offset` is a pagination parameter); no test asserts replay offset invariance (no match for offset-invariance assertions under `tests/eventbus/`). Known Issue `EVENTBUS-002` (High, open) tracks this gap; ADR-006 `## Known Issue` and `docs/10_adr/adr_01_index.md` list INV-19 to INV-22 as `Not verified`. The Issue's partly-refuted claim was confirmed: `health_route.py:68` documents that a capacity-only degraded reason (HTTP 503) does not change liveness or readiness, so the missing part is the critical level and the retention signals, not the existing 503 behavior.

## Problem
EventBus storage grows without bound, a purged start position cannot be detected by consumers, and readiness does not reflect retention or critical capacity.

## Reason for Change
ADR-006 INV-19 to INV-22 are `Not verified` and unimplemented; this is the High-severity Known Issue `EVENTBUS-002`.

## Implementation Intent
Deliver one coherent lifecycle: participant registry and maintenance state from the approved model (AAL-042), one purge transaction over `events`, `consumer_delivery`, and `dlq_outbox` state, a persisted replay floor enforced by replay and subscribe, and health results that read the same retention state. Purge stays disabled until the approval record exists.

## Requirements
- `REQ-001`: Persist the retention-participant registry and maintenance state exactly as approved under AAL-042 (schema, registration timing, active/decommissioned transitions).
- `REQ-002`: Implement state-aware purge in one transaction: never purge by age alone; block purge on pending or failed `dlq_outbox` rows, legal hold, required requeue lineage, or unacknowledged active participants; delete the Event and its dependent `consumer_delivery` and `dlq_outbox` rows as one unit (INV-19, INV-21).
- `REQ-003`: Persist `earliest_available_seq` and enforce it: `/replay` and `/subscribe` resume below it fail with HTTP 410 `replay_position_expired` and advance no consumer offset (INV-20).
- `REQ-004`: Add the capacity and retention health signals — database size, WAL size, free disk, purge lag, retention-blocked count, oldest retained Event age, last retention result — each with a warning and a critical level; critical disk shortage or a retention-invariant failure makes readiness false; keep warning semantics (503, readiness true) unchanged (Decision Detail 20, INV-22).
- `REQ-005`: Correct the `scripts/eventbus/schema.sql` retention comments so unbounded growth is stated as an implementation gap, not accepted design.
- `REQ-006`: Add automated evidence for INV-19 to INV-22 and register it in ADR-006, `docs/10_adr/adr_01_index.md`, and `registry/manifests/invariant_coverage.yaml`; close `EVENTBUS-002` only after implementation and evidence.

## Implementation Target Files
**Freeze status**: Frozen (Implementation Target Files Validation passed at Step 8:
one row per file, every row `Verified`, `tools/audit_plan_target_paths.py` reports 0 findings).
Amended 2026-11-29 (fallout): added docs/24_eventbus/eventbus_00_document-guide.md — The guide citation sentence names EVENTBUS-002 among open items; closing the issue would leave a stale citation
Amended 2026-11-29 (fallout): added docs/24_eventbus/eventbus_01_system-overview.md — The overview states retention is not yet implemented citing EVENTBUS-002; that claim conflicts with this Plan's evidence once the issue closes
Amended 2026-11-29 (fallout): added docs/24_eventbus/eventbus_03_dlq_operations.md — Closing EVENTBUS-002 leaves these two clauses citing a closed issue
Amended 2026-11-29 (fallout): added docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md — Seven clauses cite EVENTBUS-002 as unimplemented; closing the issue would leave stale citations and needs an explicit home for the two growth gaps
Amended 2026-11-29 (fallout): added tools/_docs_size_exceptions.py — All three cited docs sit exactly at their recorded ceilings and must grow when this Plan's evidence and closure edits land, so the exception entries must be re-recorded in the same commit

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/schema.sql` | Modify: add the retention-participant registry table and the maintenance-state table (`earliest_available_seq`, last retention result) with the exact shape approved under AAL-042; correct the retention comments at `:3,24,49` | No retention tables exist; the comments state "no row is deleted automatically; growth is an accepted risk" | `REQ-001`, `REQ-005`; AC-1, AC-5 | `schema.sql` defines only `events`, `consumer_delivery`, `consumer_offsets`, `dlq_outbox` (`:5,26,40,51`); the retention comments are at `:3,24,49` (checked in Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `scripts/eventbus/config.py` | Modify: add retention config fields (enable flag with a `False` default, task interval, warning and critical thresholds for database size, WAL size, free disk, purge lag) with validation | No retention configuration exists on `EventBusConfig` | `REQ-004`; AC-4 | `EventBusConfig.__post_init__` validates existing fields (`config.py:106-137`); no retention field is present (checked in Step 3) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `config/eventbus.toml` | Modify: add the retention config keys with a disabled-by-default flag and threshold comments | The deployed config carries no retention keys | `REQ-004`; AC-4 | `config/eventbus.toml` lists DLQ outbox keys only (`outbox_max_attempts` block, checked in Step 3); `deploy/deploy.sh:172` already copies this file | `tests/eventbus/test_eventbus_config.py` | Verified |
| `scripts/eventbus/retention.py` | Create: participant-registry access, purge-eligibility queries (participant acknowledgement, DLQ blockers, `dlq_outbox` `pending`/`failed` status, legal hold, requeue lineage), the one-transaction purge unit, floor advancement, last-result recording, and the dedicated maintenance-task coroutine respecting `db_conn` locking and shutdown | No purge, registry access, or retention task exists under `scripts/eventbus/` | `REQ-001`, `REQ-002`, `REQ-004`; AC-1, AC-2, AC-7 | grep for `retention|purge|replay_floor|410` over `scripts/eventbus/` finds no purge or task code (checked in Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `scripts/eventbus/app.py` | Modify: start and stop the retention task in `lifespan` alongside `dlq_task` and `authz_sweep_task`; initialize retention state on `app.state` | No retention task is wired into the application lifecycle | `REQ-002`, `REQ-004`; AC-7 | `lifespan` creates `app.state.dlq_task` (`:100`) and `app.state.authz_sweep_task` (`:101`); `_shutdown_lifespan` (`:133`) stops background tasks (checked in Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `scripts/eventbus/replay_route.py` | Modify: reject `since_seq` below the persisted `earliest_available_seq` with HTTP 410 `replay_position_expired` before fetching or counting | No floor check exists in the replay handler | `REQ-003`; AC-3 | `replay_route.py:30-60` reads through `fetch_events_since` with no floor comparison; `offset` (`:62`) is pagination-only (checked in Step 3) | `tests/eventbus/test_eventbus_replay_floor.py` | Verified |
| `scripts/eventbus/subscribe_route.py` | Modify: reject a start position (query `since_seq`, resume position, or `Last-Event-ID`) below the persisted floor with HTTP 410 `replay_position_expired` before any delivery or offset write | Resume positions are validated only against `max_seq`, not against a retention floor | `REQ-003`; AC-3 | `subscribe_route.py:86-112` resolves `Last-Event-ID`, resume position, and `since_seq` precedence, and `:104-107` checks only `last_event_id > max_seq` (checked in Step 3) | `tests/eventbus/test_eventbus_replay_floor.py` | Verified |
| `scripts/eventbus/health_route.py` | Modify: add the capacity and retention signals with warning and critical levels; make critical disk shortage or a retention-invariant failure set readiness false; keep warning semantics (503, readiness true) | Signals exist only for subscriber capacity, lock wait, and query duration | `REQ-004`; AC-4 | `health_route.py:129-138` covers `subscribers_at_capacity`, `lock_wait_high`, `query_duration_high`; `:65-71` documents that a capacity-only 503 does not change liveness or readiness; readiness is `db_ok` only (`:161`) (checked in Step 3) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_eventbus_retention.py` | Create: purge-eligibility, blocker, one-unit purge-transaction, registry, disabled-flag, and dedicated-task tests | No retention test exists | `REQ-001`, `REQ-002`; AC-1, AC-2, AC-7 | `ls tests/eventbus/` shows no retention test file (checked in Step 3) | `tests/eventbus/test_eventbus_retention.py` | Verified |
| `tests/eventbus/test_eventbus_replay_floor.py` | Create: HTTP 410 tests on `/replay` and `/subscribe`, floor advancement after purge, and consumer-offset invariance on rejection | No test asserts replay-floor behavior | `REQ-003`; AC-3 | `tests/eventbus/` has replay and subscribe tests (`test_eventbus_replay_pagination.py`, `test_eventbus_replay_subscribe.py`) but none asserts `410` or a floor (checked in Step 3) | `tests/eventbus/test_eventbus_replay_floor.py` | Verified |
| `tests/eventbus/test_eventbus_health.py` | Modify: add tests for each new signal at warning and critical level, readiness-false on critical, 503-only on warning | Existing health tests cover only current signals and the existing readiness gate | `REQ-004`; AC-4 | `test_eventbus_health.py:181-223` asserts the current `is_ready(liveness, readiness)` gate and existing degraded reasons (checked in Step 3) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify: document the retention tables, purge unit, floor semantics, and archive-and-recreate consequence of the schema change | The persistence doc predates the retention design | `REQ-001`, `REQ-003`; AC-1, AC-3 | The doc covers the current four tables and replay behavior (checked in Step 3 via `docs/24_eventbus/eventbus_00_document-guide.md`) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify: document the HTTP 410 `replay_position_expired` contract and consumer handling | The replay doc does not state a floor error contract | `REQ-003`; AC-3 | No `410` text exists in the EventBus docs (grep, checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Modify: add the 410 response to the `/replay` and `/subscribe` rows | The reference index lists neither endpoint's 410 | `REQ-003`; AC-3 | `/replay` and `/subscribe` rows exist without a 410 (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify: document the new capacity and retention signals and the readiness behavior at critical level | The health doc covers only current signals | `REQ-004`; AC-4 | `deploy/setup_services.sh:212` names `scripts/eventbus/health_route.py` as the deployment gate contract; the doc describes the current payload (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify: document the retention config keys, the disabled-by-default flag, the maintenance task, and the archive-and-recreate operational step for existing databases | The operations doc has no retention section | `REQ-001`, `REQ-004`; AC-1, AC-4 | The doc covers current config keys only (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify (after evidence lands): update the Known Deviations and the verification status of Decision Detail 18-20 and INV-19 to INV-22 to cite the new tests | The ADR records them as Not verified with no implementation | `REQ-006`; AC-6 | ADR-006 `:292` and `:301` state INV-18 to INV-22 are Not verified and list expected evidence (checked in Step 3) | `N/A: documentation row, checked by ADR checkers` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify (after evidence lands): update the ADR-006 INV-19 to INV-22 coverage rows with the new test evidence | The index rows say "Not verified (no retention implementation exists, EVENTBUS-002)" | `REQ-006`; AC-6 | Index rows `:209-212` quote EVENTBUS-002 and expected evidence (checked in Step 3) | `N/A: documentation row, checked by ADR checkers` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify (after evidence lands): update the ADR-006 INV-19 to INV-22 entries with verification status and test paths | The manifest entries carry the Not-verified state | `REQ-006`; AC-6 | ADR-006 manifest entries carry these invariants at `:242,248,254,260` (re-verified); the identically-numbered ADR-008 entries at `:329-347` are a different invariant set this Plan does not change | `N/A: manifest row, checked by coverage checkers` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify (after evidence lands): close Known Issue `EVENTBUS-002` with the closing evidence; record implementation status against `AAL-042` | The issue is open pending this implementation | `REQ-006`; AC-6 | `governance_03:214-232` carries the EVENTBUS-002 entry related to AAL-042 (re-verified at Step 2 of this workflow; the earlier `:214-226` range predates the entry's Current Description and Resolution Target fields) | `N/A: governance row, checked by governance checkers` | Verified |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Modify: drop the EVENTBUS-002 item from the Known Issue citation sentence once this Plan closes the issue | The guide citation sentence names EVENTBUS-002 among open items; closing the issue would leave a stale citation | REQ-006 / AC-6 | eventbus_00_document-guide.md:73 names 'EVENTBUS-002: no retention, purge, capacity signal, replay floor, or HTTP 410 yet' (re-verified at Step 2) | N/A: documentation row, checked by docs checkers | Verified |
| `docs/24_eventbus/eventbus_01_system-overview.md` | Modify: rewrite the Retention bullet and the Known Issues sentence so a closed EVENTBUS-002 is no longer described as unimplemented | The overview states retention is not yet implemented citing EVENTBUS-002; that claim conflicts with this Plan's evidence once the issue closes | REQ-006 / AC-6 | eventbus_01_system-overview.md:39 and :61 cite EVENTBUS-002 as not implemented (re-verified at Step 2) | N/A: documentation row, checked by docs checkers | Verified |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify: rewrite the two 'not yet implemented (EVENTBUS-002)' clauses (resume-position rule and error-behavior table row) to the implemented 410 replay_position_expired contract | Closing EVENTBUS-002 leaves these two clauses citing a closed issue | REQ-006 / AC-6 | eventbus_03_dlq_operations.md:78 and :179 mark the replay floor and HTTP 410 as not implemented (re-verified at Step 2) | N/A: documentation row, checked by docs checkers | Verified |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Modify: rewrite the seven EVENTBUS-002 clauses: replay-floor, retention-task, and bounds statements to the implemented contract; the archive-archive-growth and deadletter-file-growth statements keep their gap stated without citing the closed issue | Seven clauses cite EVENTBUS-002 as unimplemented; closing the issue would leave stale citations and needs an explicit home for the two growth gaps | REQ-006 / AC-6 | eventbus_05_dlq_offsets_and_delivery_semantics.md:127, :177, :191, :198, :203, :205, :293 cite EVENTBUS-002 (re-verified at Step 2) | N/A: documentation row, checked by docs checkers | Verified |
| `tools/_docs_size_exceptions.py` | Modify: raise the ceiling entries for adr_01_index.md, governance_03_issue-and-uncertainty-management.md, and adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md with dated re-acceptance comments naming this Plan and the before and after byte counts | All three cited docs sit exactly at their recorded ceilings and must grow when this Plan's evidence and closure edits land, so the exception entries must be re-recorded in the same commit | REQ-006 / AC-6 | tools/_docs_size_exceptions.py:74 (ADR-006: 40950), :108 (adr_01_index.md: 45685), :127 (governance_03: 40884); wc -c matches each ceiling (re-verified at Step 2) | `tests/tools/test_check_docs_structure.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/schema.py` | `_init_schema` derives the expected fingerprint from `schema.sql` at runtime and refuses mismatched databases; no fingerprint constant must be edited | `scripts/eventbus/schema.sql`; `REQ-001` |
| `scripts/shared/schema_fingerprint.py` | Defines the shape comparison and the archive-and-recreate refusal text that the operations doc must describe | `scripts/eventbus/schema.sql`; `docs/24_eventbus/eventbus_07_configuration-and-operations.md` |
| `scripts/eventbus/db_conn.py` | `get_db_lock`, the shutdown flags, and `run_with_db_lock` semantics the retention task must respect | `scripts/eventbus/retention.py`; `REQ-002` |
| `scripts/eventbus/event_repo.py` | `fetch_events_since` (`:89`) is the replay read path; its signature stays unchanged | `scripts/eventbus/replay_route.py`; `REQ-003` |
| `scripts/eventbus/dlq_repo.py` | Source of the `dlq_outbox` `pending`/`failed` status checks that block purge | `scripts/eventbus/retention.py`; `REQ-002` |
| `scripts/eventbus/delivery_repo.py` | Consumer-offset and delivery row access needed to assert offsets are not advanced on a 410 and to delete the purge unit consistently | `scripts/eventbus/subscribe_route.py`, `scripts/eventbus/retention.py`; `REQ-002`, `REQ-003` |
| `tests/eventbus/eventbus_helpers.py` | Shared EventBus app/DB test fixtures the new test files must reuse | `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py` |
| `rules/persisted-schema-change.md` | Scratch-database recipe and checklist items this Plan's Design section records | `scripts/eventbus/schema.sql`; `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the approved registry and maintenance-state tables exist in `scripts/eventbus/schema.sql`; a fresh database created from it matches the runtime fingerprint; retention is disabled unless the approved config flag is set.
- AC-2 (`REQ-002`): tests show age alone never makes an Event purge-eligible; `pending` or `failed` `dlq_outbox` rows, an unacknowledged active participant, a legal hold, or retained requeue lineage block purge; an eligible purge deletes the `events`, `consumer_delivery`, and `dlq_outbox` rows of one Event in a single transaction; any age test uses an EventBus-generated timestamp.
- AC-3 (`REQ-003`): `/replay` with `since_seq` below `earliest_available_seq` and `/subscribe` with a below-floor query, resume, or `Last-Event-ID` position each return 410 with `error="replay_position_expired"`; `consumer_offsets` is unchanged after each rejection; the default floor is 0 so existing replay and subscribe tests keep passing; the floor advances only after a purge removes rows.
- AC-4 (`REQ-004`): `/health` reports database size, WAL size, free disk, purge lag, retention-blocked count, oldest retained Event age, and last retention result, each with warning and critical levels; a critical disk shortage or a retention-invariant failure sets `readiness` false (deployment gate fails); a warning returns 503 with `readiness` unchanged; `tests/eventbus/test_eventbus_health.py` existing assertions still pass.
- AC-5 (`REQ-005`): the `scripts/eventbus/schema.sql` comments state unbounded growth as an implementation gap pending this Plan, not accepted design.
- AC-6 (`REQ-006`): ADR-006, `docs/10_adr/adr_01_index.md`, and `registry/manifests/invariant_coverage.yaml` cite the new test evidence for INV-19 to INV-22; `EVENTBUS-002` is closed with the closing evidence after implementation; the ADR and coverage checkers pass.
- AC-7 (`REQ-002`): the retention task starts and stops with the lifespan alongside `dlq_task` and `authz_sweep_task`, is a separate task object from the DLQ loop, and shutdown awaits the in-flight cycle without deadlocking the DB lock.
- AC-8 (all): `uv run pytest tests/eventbus -q`, the static toolchain, the import-linter contracts, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: fresh-database creation includes the new tables; registry registration and decommission transitions follow the approved model (content gated on AAL-042).
- `REQ-002`: parametrized purge-eligibility tests (age-only, unacknowledged participant, `pending`/`failed` outbox row, legal hold, requeue lineage) and a purge-unit test asserting all three tables' rows for one Event are removed atomically (rollback keeps all rows on simulated failure).
- `REQ-003`: 410 tests for `/replay` and `/subscribe` at and below the floor, above-the-floor regression, floor advancement after purge, and a `consumer_offsets` invariance assertion on rejection.
- `REQ-004`: signal presence and level tests; critical sets `readiness` false and fails the gate; warning yields 503 with unchanged liveness/readiness; disabled retention reports a neutral last-result.
- `REQ-006`: evidence registration validated by `check_adr_structure.py`, `check_adr_invariant_matrix.py`, and the invariant-coverage checker named by `rules/tool-gates.md`.

## Documentation Impact
- Yes. `REQ-001`, `REQ-003`, `REQ-004` drive updates to the EventBus reference and operations docs reached through `docs/00_index.md` "Document References by Task" (EventBus rows): persistence schema and replay, the replay endpoint, the API reference index, the health endpoint, and configuration and operations. `REQ-006` drives the evidence updates in ADR-006, `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (its Area: EventBus row). All target docs are individually listed as rows of `Implementation Target Files`.

## Assumptions
- Retention ships disabled by default (config flag with a `False` default) and is enabled only after the maintainer records the `AAL-042` approval; this keeps the code mergeable while the registry model is undecided.
- The registry tables, registration rules, decommission procedure, and ownership will take their exact shape from the `AAL-042` approval; this Plan fixes the files and responsibilities, not the column list.
- Adding tables only (no change to existing tables or columns) keeps existing EventBus tests green because every test builds a fresh database from `schema.sql`; existing deployed databases are handled by the documented archive-and-recreate step.
- `earliest_available_seq` defaults to 0 (no rows purged), so no existing replay or subscribe test sees a 410.
- Legal hold is represented as a persisted blocker (column or registry entry) read by the purge query; no legal-hold UI or endpoint is built.
- Cross-plan overlaps (re-judged with `tools/check_plan_dependency_order.py` at Step 2 of this workflow): six other Frozen Plans also target the shared files — adrr005 (`governance_03` `EVENTBUS-001` entry, ADR-006 `:301`-area wording, and the EVENTBUS-001 clauses in `eventbus_00`, `eventbus_03`, `eventbus_05`, `eventbus_06` — including the same `eventbus_00:73` citation sentence, where this Plan drops the EVENTBUS-002 item and adrr005 drops the EVENTBUS-001 item; different items in the sentence, mergeable with a rebase), adrr006 (`governance_03` Part 3 conflict entry), adrr007 (ADR index and manifest ADR-002 rows), adrr008 (ADR index and manifest ADR-009 rows), adrr009 (ADR index and manifest ADR-008 INV-19 row), adrr010 (`governance_03` `SHARED-003` entry only; its Assumptions already record that this Plan closes `EVENTBUS-002`); judged **compatible** — no entry, matrix row, or manifest entry is written by two Plans, so the edits stay mergeable with a rebase between the Plan commits (sequencing note only, no ordering dependency). Re-run the manifest regeneration after each merged Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact registry schema, registration timing, decommission procedure, and ownership approved under `AAL-042` | The approval is not recorded (`governance_03` AAL-042 entry: approver, date, scope not recorded) | Maintainer records the approval; rows `scripts/eventbus/schema.sql` and `scripts/eventbus/retention.py` are implemented to the approved shape | True |
| UNK-02 | How "legal hold" is persisted and who sets it (ADR-006 Decision Detail 19 names it as a purge blocker; no mechanism exists in the repository) | No legal-hold storage, column, or procedure exists under `scripts/eventbus/` | Decide the minimal persisted blocker with the maintainer in the same approval as `AAL-042`; the purge query treats an unset blocker as absent | False |
| UNK-03 | How "requeue lineage that must be retained" is identified (requeue currently records the promoted event, not a lineage set) | `scripts/eventbus/dlq.py` and the `events` table carry no lineage column (checked in Step 3) | Resolve with the `AAL-042` approval: either define the lineage check over `dlq_at`/requeue status columns or record the retention scope decision in the ADR | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/schema.sql` | Modify | High: canonical DDL; the runtime fingerprint changes, so existing deployed databases are refused at startup until archived and recreated | 8 | Medium (2 authors) | not applicable (rsynced; no new file) |
| `scripts/eventbus/config.py` | Modify | Medium: imported by `admin_route.py`, `app.py`, `auth.py`, `authz_ttl.py`, `broker.py`, `dlq.py`, `db_tools.py`; new fields only | 5 | Medium (2 authors) | not applicable (rsynced) |
| `config/eventbus.toml` | Modify | Low: already copied by `deploy/deploy.sh:172` | 3 | High (100% single author) | covered (existing `cp` row) |
| `scripts/eventbus/retention.py` | Create | Low: new module inside the isolated `eventbus` package | 0 | N/A: new file | not applicable (rsynced) |
| `scripts/eventbus/app.py` | Modify | Medium: process entry (`eventbus.app:app`, `deploy/setup_services.sh:200`) and lifespan used by the whole `tests/eventbus/` suite | 14 | Medium (2 authors) | not applicable (rsynced) |
| `scripts/eventbus/replay_route.py` | Modify | Medium: public `/replay` contract adds a 410 | 3 | Medium (2 authors) | not applicable (rsynced) |
| `scripts/eventbus/subscribe_route.py` | Modify | Medium: public `/subscribe` contract adds a 410 | 3 | Medium (2 authors) | not applicable (rsynced) |
| `scripts/eventbus/health_route.py` | Modify | Medium: `/health` is the deployment gate contract (`deploy/setup_services.sh:212`); readiness semantics change only for new critical reasons | 5 | Medium (2 authors) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_retention.py` | Create | Low: test-only | 0 | N/A: new file | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_replay_floor.py` | Create | Low: test-only | 0 | N/A: new file | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low: test-only | 4 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify | Low: documentation only | 7 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify | Low: documentation only | 1 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_02_api-reference-index.md` | Modify | Low: documentation only | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify | Low: documentation only | 4 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low: documentation only | 5 | Medium (2 authors) | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low: documentation only | 16 | Medium (2 authors) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: documentation only | 25 | Medium (2 authors) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Medium: consumed by coverage checkers | 12 | Medium (2 authors) | rsynced via `deploy/deploy.sh:82` (registry) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: documentation only | 30 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Modify | Not assessed (amendment 2026-11-29) | N/A | N/A | Not assessed (amendment 2026-11-29) |
| `docs/24_eventbus/eventbus_01_system-overview.md` | Modify | Not assessed (amendment 2026-11-29) | N/A | N/A | Not assessed (amendment 2026-11-29) |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify | Not assessed (amendment 2026-11-29) | N/A | N/A | Not assessed (amendment 2026-11-29) |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Modify | Not assessed (amendment 2026-11-29) | N/A | N/A | Not assessed (amendment 2026-11-29) |
| `tools/_docs_size_exceptions.py` | Modify | Not assessed (amendment 2026-11-29) | N/A | N/A | Not assessed (amendment 2026-11-29) |

## Design
- Path B: a persisted schema change, a public HTTP error contract on two endpoints (`410 replay_position_expired`), a new background task, and a changed health payload; 20 target rows.
- Flow: `retention.py` reads the registry and blocker state, runs one purge transaction per eligible Event, advances `earliest_available_seq` in the maintenance-state table, and records the last result; `/replay` and `/subscribe` read that floor before serving; `/health` reads the same maintenance state plus filesystem and database size measurements. The three readers never recompute eligibility themselves.
- Consumer scan (all candidates recorded; testmon state: used, `.testmondata` 0.2 days old; the report lists candidates only):
  - `fetch_events_since`: only caller `scripts/eventbus/replay_route.py:54` (target row 6; signature unchanged, `not affected`); recorded testmon candidates (`test_eventbus_publish.py`, `test_eventbus_replay_*.py`, `test_eventbus_requeue_edge_cases.py`, `test_eventbus_restart_resume.py`, others) read through the unchanged function (`not affected`).
  - `is_ready` (EventBus): consumed by `tests/eventbus/test_eventbus_health.py:181-223` (target row 11; signature unchanged, semantics change only with new critical reasons); the `scripts/agent/` `HealthChecker.is_ready` matches are a different predicate (`not affected`).
  - `scripts/eventbus/config.py`: importers `admin_route.py:22`, `app.py:26`, `auth.py:24`, `authz_ttl.py:24`, `broker.py:12`, `dlq.py:19`, `db_tools.py:27`, `deploy/load_env.sh:119`, and the `tests/eventbus/` fixture users (`not affected`: new fields added with defaults; no existing field or constructor signature changes).
  - `scripts/eventbus/health_route.py`, `replay_route.py`, `subscribe_route.py`: external consumers are `app.py:45,48,58` router includes (`not affected`: no router or signature change) and `deploy/setup_services.sh:212` (recorded as the health gate contract; row 15 documents it).
  - `scripts/eventbus/app.py`: entry point `eventbus.app:app` (`app.py:274`, `deploy/setup_services.sh:200`) and the suite-wide shutdown helper `_shutdown_lifespan` (`:133-141`); the new task is added to the existing stop sequence (`not affected` callers).
  - `consumer_delivery`, `dlq_outbox`, `consumer_offsets` (table names): readers are the ack/delivery/DLQ routes and tests (`not affected`: no column or index changes; purge only deletes rows). `earliest_available_seq`: no existing consumers (new symbol).
  - The scan's adr-test-citation candidates that name EventBus evidence (ADR-006 `:263` resume tests; index rows `:209-212`) are covered by target rows 17-20 or are unchanged existing evidence.
- Predictable fallout check: module sizes stay under the 24576 B gate (`subscribe_route.py` 11273 B, `app.py` 11028 B, `health_route.py` 7026 B before the change); no route is added, so the route-registry counts in `tests/eventbus/test_eventbus_route_registry.py` are unchanged; no new tool or skill text; the runtime fingerprint is derived from `schema.sql` in `schema.py`, so no pinned fingerprint constant exists to update (`not affected`); the `eventbus-is-isolated` import-linter contract is preserved because `retention.py` imports only `eventbus` and `shared`-safe modules; `docs/10_adr/adr_01_index.md` (45685 B), `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (40884 B), and ADR-006 (40950 B) sit exactly at their `tools/_docs_size_exceptions.py` ceilings and must grow when the evidence rows land, so the ceiling entries are re-recorded with dated comments (row added by amendment).
- Persisted-schema checklist outcome (`rules/persisted-schema-change.md`): items 3 and 5 apply — `open_db` refuses an existing database whose shape no longer matches the new `schema.sql` fingerprint, so a deployed `eventbus.sqlite` must be archived and recreated (or the new tables created manually to re-establish the exact shape); item 4: no `user_version` gate exists (fingerprint regime, `test_eventbus_schema_version.py` header); item 7: the scratch-database recipe is recorded in the Validation plan; items 1-2: tables are added only, no existing column is touched; foreign keys from `dlq_outbox.event_id` to `events` (`schema.sql:52`) mean the purge unit order matters inside the transaction.
- Operational dependency inspection: single EventBus process; the new asyncio task must acquire `db_conn.get_db_lock()` like other workers and must terminate cleanly under `set_shutdown_flag()`; `config/eventbus.toml` already has a `deploy/deploy.sh:172` copy row, so no deploy change is needed.

## Implementation steps
1. **Phase 1: Schema and configuration groundwork (`REQ-001`, `REQ-004`, `REQ-005`; gated on the `AAL-042` approval for the exact table shape)**
   - [ ] Add the registry and maintenance-state tables and correct the retention comments (`REQ-001`, `REQ-005`; `scripts/eventbus/schema.sql`)
   - [ ] Add the retention config fields with the disabled-by-default flag (`REQ-004`; `scripts/eventbus/config.py`)
   - [ ] Add the retention config keys (`REQ-004`; `config/eventbus.toml`)
2. **Phase 2: Retention engine and task (`REQ-001`, `REQ-002`)**
   - [ ] Implement registry access, eligibility and blocker queries, the one-transaction purge unit, floor advancement, result recording, and the maintenance-task coroutine (`REQ-001`, `REQ-002`; `scripts/eventbus/retention.py`)
   - [ ] Wire task start/stop and retention state into the lifespan (`REQ-002`; `scripts/eventbus/app.py`)
3. **Phase 3: Replay floor enforcement (`REQ-003`)**
   - [ ] Add the floor check and 410 response to the replay handler (`REQ-003`; `scripts/eventbus/replay_route.py`)
   - [ ] Add the floor check to the subscribe start-position resolution (`REQ-003`; `scripts/eventbus/subscribe_route.py`)
4. **Phase 4: Health signals (`REQ-004`)**
   - [ ] Add the capacity and retention signals with warning/critical levels and the readiness rule (`REQ-004`; `scripts/eventbus/health_route.py`)
5. **Phase 5: Tests (`REQ-001` to `REQ-004`)**
   - [ ] Add retention engine and task tests (`REQ-001`, `REQ-002`; `tests/eventbus/test_eventbus_retention.py`)
   - [ ] Add replay-floor 410 and offset-invariance tests (`REQ-003`; `tests/eventbus/test_eventbus_replay_floor.py`)
   - [ ] Add health-signal level and readiness tests (`REQ-004`; `tests/eventbus/test_eventbus_health.py`)
6. **Phase 6: EventBus documentation (`REQ-001`, `REQ-003`, `REQ-004`)**
   - [ ] Document the tables, purge unit, floor, and archive-and-recreate consequence (`REQ-001`, `REQ-003`; `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`)
   - [ ] Document the 410 contract (`REQ-003`; `docs/24_eventbus/eventbus_11_replay_endpoint.md`)
   - [ ] Update the `/replay` and `/subscribe` rows (`REQ-003`; `docs/24_eventbus/eventbus_02_api-reference-index.md`)
   - [ ] Document the signals and readiness behavior (`REQ-004`; `docs/24_eventbus/eventbus_10_health_endpoint.md`)
   - [ ] Document the config keys, disabled default, and operational recreate step (`REQ-001`, `REQ-004`; `docs/24_eventbus/eventbus_07_configuration-and-operations.md`)
7. **Phase 7: Evidence registration, validation, and deploy hand-off (`REQ-006`)**
   - [ ] Update the ADR-006 Known Deviations and verification status (`REQ-006`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Update the INV-19 to INV-22 index rows (`REQ-006`; `docs/10_adr/adr_01_index.md`)
   - [ ] Update the manifest entries (`REQ-006`; `registry/manifests/invariant_coverage.yaml`)
   - [ ] Close `EVENTBUS-002` and record status against `AAL-042` (`REQ-006`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Run the Validation plan commands and the scratch-database recipe; because `scripts/` changes, commit and push first, then hand off to the deploy skill (approval gate; operator must archive and recreate `eventbus.sqlite` on the deployed host)
   - [ ] Modify: drop the EVENTBUS-002 item from the Known Issue citation sentence once this Plan closes the issue (REQ-006; `docs/24_eventbus/eventbus_00_document-guide.md`) — amendment 2026-11-29
   - [ ] Modify: rewrite the Retention bullet and the Known Issues sentence so a closed EVENTBUS-002 is no longer described as unimplemented (REQ-006; `docs/24_eventbus/eventbus_01_system-overview.md`) — amendment 2026-11-29
   - [ ] Modify: rewrite the two 'not yet implemented (EVENTBUS-002)' clauses (resume-position rule and error-behavior table row) to the implemented 410 replay_position_expired contract (REQ-006; `docs/24_eventbus/eventbus_03_dlq_operations.md`) — amendment 2026-11-29
   - [ ] Modify: rewrite the seven EVENTBUS-002 clauses: replay-floor, retention-task, and bounds statements to the implemented contract; the archive-archive-growth and deadletter-file-growth statements keep their gap stated without citing the closed issue (REQ-006; `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`) — amendment 2026-11-29
   - [ ] Modify: raise the ceiling entries for adr_01_index.md, governance_03_issue-and-uncertainty-management.md, and adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md with dated re-acceptance comments naming this Plan and the before and after byte counts (REQ-006; `tools/_docs_size_exceptions.py`) — amendment 2026-11-29

### Release units
**Unit**: retention-core | **Phases**: 1, 2, 3 | **Reason**: the tables, config fields, engine, task wiring, and floor checks are one lifecycle — the engine cannot run without the tables, and the 410 path is untestable until the floor is written; a Phase-1-only release would refuse existing deployed databases at startup with no retention code using the new tables

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/retention.py`, `scripts/eventbus/app.py` | Unit + integration (TestClient lifespan) | `uv run pytest tests/eventbus/test_eventbus_retention.py tests/eventbus/test_eventbus_shutdown.py tests/eventbus/test_eventbus_startup.py -q` | All pass; task starts and stops cleanly |
| `scripts/eventbus/replay_route.py`, `scripts/eventbus/subscribe_route.py` | Integration | `uv run pytest tests/eventbus/test_eventbus_replay_floor.py tests/eventbus/test_eventbus_replay_pagination.py tests/eventbus/test_eventbus_replay_subscribe.py tests/eventbus/test_eventbus_subscribe.py tests/eventbus/test_eventbus_offsets.py -q` | New 410 tests pass; existing replay/subscribe tests unchanged |
| `scripts/eventbus/health_route.py`, `scripts/eventbus/config.py` | Integration | `uv run pytest tests/eventbus/test_eventbus_health.py tests/eventbus/test_eventbus_config.py -q` | New level/readiness tests pass; existing gate assertions unchanged |
| `scripts/eventbus/schema.sql` | Scratch-database recipe (`rules/persisted-schema-change.md`): fresh DB from the new DDL, old-shape DB refused byte-identical, recreated DB accepted | `uv run python tools/check_eventbus_schema_fingerprint.py` if present, else the recipe's scratch commands plus `uv run pytest tests/eventbus/test_eventbus_schema_version.py tests/eventbus/test_eventbus_db_migration.py -q` | Fresh shape matches; mismatch refused with the archive-and-recreate message |
| `scripts/eventbus/` whole package | Static | `uv run ruff format scripts/eventbus && uv run ruff check scripts/eventbus && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && uv run bandit -c pyproject.toml scripts/eventbus` | Clean |
| `scripts/eventbus/` architecture | Import-linter | `uv run lint-imports` | All contracts KEPT, including `eventbus-is-isolated` |
| Docs and manifest rows | Documentation checks | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/generate_reference_table.py --check` | No findings |
| All target files | Gate run | `uv run python tools/run_validation_gates.py` | Pass; run `diff-cover` per `rules/toolchain.md` section 7 and meet its threshold (baseline recorded at implementation time) |

## Risks
- **Risk**: the schema change makes every existing deployed `eventbus.sqlite` fail the fingerprint check at startup → **Mitigation**: retention ships disabled; the operations doc (row 16) records the archive-and-recreate step; the deploy skill gate runs after the operator plans the maintenance window; a scratch-database test proves the refusal behavior before deploy.
- **Risk**: purge deletes rows irreversibly and a bug in the eligibility query could delete unacknowledged Events → **Mitigation**: disabled-by-default flag; INV-19 tests enumerate every blocker; the purge unit runs in one transaction with rollback; the feature cannot be enabled before the `AAL-042` approval is recorded.
- **Risk**: a live subscriber whose resume position is below the floor starts receiving 410 and must handle it → **Mitigation**: the floor is 0 until the first purge; the 410 contract is documented (rows 13-14); no offset advances on rejection.
- **Risk**: the retention task contends with request traffic on the single DB connection → **Mitigation**: the task acquires `db_conn.get_db_lock()` like existing workers and processes one purge unit per cycle; `test_eventbus_concurrent.py` stays in the validation set.
- **Risk**: health payload changes affect the deployment gate script → **Mitigation**: readiness stays true for warnings (`health_route.py:65-71` semantics preserved and tested); only critical disk or retention-invariant states newly flip readiness, which is the ADR-mandated behavior.
- **Risk**: overlapping governance edits with issue adrr005 (both touch `governance_03` evidence) → **Mitigation**: implement the two Plans in memo order and rebase between them (Scope sequencing note).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Schema and config groundwork in `scripts/eventbus/schema.sql`, `scripts/eventbus/config.py`, `config/eventbus.toml` | Blocked | — | — | Gated on the `AAL-042` approval (UNK-01) |
| 2 | Retention engine and task in `scripts/eventbus/retention.py`, `scripts/eventbus/app.py` | Blocked | — | — | Depends on step 1 |
| 3 | Replay floor enforcement in `scripts/eventbus/replay_route.py`, `scripts/eventbus/subscribe_route.py` | Pending | — | — |  |
| 4 | Health signals in `scripts/eventbus/health_route.py` | Pending | — | — |  |
| 5 | Tests in `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py` | Pending | — | — |  |
| 6 | EventBus documentation in `docs/24_eventbus/` target rows | Pending | — | — |  |
| 7 | Evidence registration and validation in the ADR, index, manifest, and governance rows | Pending | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Maintainer approval `AAL-042` (retention-participant registry schema and wording) is not recorded in `governance_03` | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |


## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261128-182251
- **Evidence revision**: 1069d602e8f3b10b1b00b30d6c8600f1ec2e9c93
- **Related target files**: `scripts/eventbus/schema.sql`, `scripts/eventbus/config.py`, `config/eventbus.toml`, `scripts/eventbus/retention.py`, `scripts/eventbus/app.py`, `scripts/eventbus/replay_route.py`, `scripts/eventbus/subscribe_route.py`, `scripts/eventbus/health_route.py`, `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md`, `docs/24_eventbus/eventbus_02_api-reference-index.md`, `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_01_system-overview.md`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`, `tools/_docs_size_exceptions.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and ADR-006 Decision Detail 18-19 (`adr_02_04_006:91`); AAL-042 entry (`governance_03:704-710`) | `scripts/eventbus/schema.sql` | Step 1 | AC-1 | `tests/eventbus/test_eventbus_retention.py`; scratch-database recipe | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (registry, maintenance state) | `scripts/eventbus/retention.py` | Step 2 | AC-1, AC-2 | Retention engine tests | Explicit in issue |
| REQ-002 | Issue Summary (state-aware purge in one transaction); ADR-006 INV-19, INV-21 (`adr_02_04_006:215`) | `scripts/eventbus/retention.py` | Step 2 | AC-2 | Purge-eligibility and purge-unit tests | Confirmed by repository evidence |
| REQ-002 | ADR-006 Decision Detail 20 dedicated task (`adr_02_04_006:92`) | `scripts/eventbus/app.py` | Step 2 | AC-7 | Task start/stop tests with the lifespan suite | Derived from confirmed evidence |
| REQ-002 | ADR-006 INV-19 blocker set | `tests/eventbus/test_eventbus_retention.py` | Step 5 | AC-2 | Parametrized blocker tests | Explicit in issue |
| REQ-003 | Issue Summary (replay floor, HTTP 410); ADR-006 INV-20 | `scripts/eventbus/replay_route.py` | Step 3 | AC-3 | 410 test at and above the floor | Confirmed by repository evidence (`replay_route.py:30-60` has no floor check) |
| REQ-003 | ADR-006 INV-20 covers `/subscribe` resume | `scripts/eventbus/subscribe_route.py` | Step 3 | AC-3 | 410 test on query, resume, and `Last-Event-ID` positions | Confirmed by repository evidence (`subscribe_route.py:86-112`) |
| REQ-003 | Issue Acceptance Criteria (no offset advance) | `tests/eventbus/test_eventbus_replay_floor.py` | Step 5 | AC-3 | Floor tests with `consumer_offsets` invariance | Explicit in issue |
| REQ-004 | ADR-006 Decision Detail 20 signal list (`adr_02_04_006:92`); Issue part of the claim partly refuted (`health_route.py:68` already keeps capacity warnings out of readiness) | `scripts/eventbus/config.py` | Step 1 | AC-4 | Config validation tests | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (config keys) | `config/eventbus.toml` | Step 1 | AC-4 | `tests/eventbus/test_eventbus_config.py` | Explicit in issue |
| REQ-004 | ADR-006 INV-22 readiness rule (`adr_02_04_006:218`) | `scripts/eventbus/health_route.py` | Step 4 | AC-4 | Level and readiness tests | Confirmed by repository evidence (`health_route.py:129-138,161`) |
| REQ-004 | Issue Testing Expectations (health) | `tests/eventbus/test_eventbus_health.py` | Step 5 | AC-4 | Signal level and gate tests | Explicit in issue |
| REQ-005 | Issue Background (`schema.sql:3,24,49` "growth is an accepted risk") | `scripts/eventbus/schema.sql` | Step 1 | AC-5 | Docs/structure checkers | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; ADR-006 `:292,301` Not-verified rows | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Step 7 | AC-6 | `check_adr_structure.py`, `check_adr_invariant_matrix.py` | Confirmed by repository evidence |
| REQ-006 | Index rows `:209-212` | `docs/10_adr/adr_01_index.md` | Step 7 | AC-6 | `check_adr_invariant_matrix.py` | Confirmed by repository evidence |
| REQ-006 | Manifest entries `:242-260,329-347` | `registry/manifests/invariant_coverage.yaml` | Step 7 | AC-6 | Invariant-coverage checker per `rules/tool-gates.md` | Confirmed by repository evidence |
| REQ-006 | Issue Background (Known Issue `EVENTBUS-002`, `governance_03:214-232`) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Step 7 | AC-6 | Governance checkers | Confirmed by repository evidence |
| REQ-001, REQ-003 | Issue Documentation Impact | `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md`, `docs/24_eventbus/eventbus_02_api-reference-index.md` | Step 6 | AC-1, AC-3 | `generate_reference_table.py --check`, docs checkers | Derived from confirmed evidence |
| REQ-004 | Issue Documentation Impact | `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Step 6 | AC-4 | Docs checkers | Derived from confirmed evidence |
| REQ-006 | Amendment 2026-11-29: The guide citation sentence names EVENTBUS-002 among open items; closing the issue would leave a stale citation | docs/24_eventbus/eventbus_00_document-guide.md | Phase 7 | AC-6 | N/A: documentation row, checked by docs checkers | Confirmed by repository evidence |
| REQ-006 | Amendment 2026-11-29: The overview states retention is not yet implemented citing EVENTBUS-002; that claim conflicts with this Plan's evidence once the issue closes | docs/24_eventbus/eventbus_01_system-overview.md | Phase 7 | AC-6 | N/A: documentation row, checked by docs checkers | Confirmed by repository evidence |
| REQ-006 | Amendment 2026-11-29: Closing EVENTBUS-002 leaves these two clauses citing a closed issue | docs/24_eventbus/eventbus_03_dlq_operations.md | Phase 7 | AC-6 | N/A: documentation row, checked by docs checkers | Confirmed by repository evidence |
| REQ-006 | Amendment 2026-11-29: Seven clauses cite EVENTBUS-002 as unimplemented; closing the issue would leave stale citations and needs an explicit home for the two growth gaps | docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md | Phase 7 | AC-6 | N/A: documentation row, checked by docs checkers | Confirmed by repository evidence |
| REQ-006 | Amendment 2026-11-29: All three cited docs sit exactly at their recorded ceilings and must grow when this Plan's evidence and closure edits land, so the exception entries must be re-recorded in the same commit | tools/_docs_size_exceptions.py | Phase 7 | AC-6 | tests/tools/test_check_docs_structure.py | Confirmed by repository evidence |

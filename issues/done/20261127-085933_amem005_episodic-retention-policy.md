# Implement state-aware Episodic Memory retention

## Priority
High

## Summary
Define configuration-managed Episodic Memory retention defaults and implement state-aware retention using event type, resolution state, recurrence, importance, relations, legal hold, backup state, and database consistency.

## Background
Source: bundle item H-05. Verified against master on 2026-11-27:
- `Explicit in code`: `memory_retention_days` and `prune_old_memories` exist in `scripts/` and `tests/`; legacy retention is a single age-based setting.
- `Explicit in code`: `scripts/db/maintenance.py`, `scripts/db/store_impl.py`, `scripts/db/schema_sql.py`, `scripts/agent/config_dataclasses.py`, and `scripts/agent/services/config_validators.py` exist.
- `Documentation only`: Known Issues `SHARED-004` and `SHARED-005` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` track the undecided event categories and per-event-type periods; ADR-008 holds the stable principles.
- `Needs confirmation`: the numeric defaults below come from the source bundle; they are configuration defaults, not ADR decisions, and must be confirmed by the maintainer before they are fixed in `config/agent.toml`.

## Problem
Age-only retention cannot protect unresolved failures, recurring failures, open review findings, legal holds, unknown event types, or events required by active relations, and it does not guarantee consistent deletion of canonical events and derived FTS or Vector state.

## Reason for Change
Retention must exist before the legacy removal (issues/20261127-085936_amem008_legacy-memory-removal.md) retires the single legacy setting. It depends on the canonical schema, taxonomy, and relations of issues/20261127-085931_amem003_episodic-core-recovery.md, and not on EventBus retention or other stores' capacity.

## Implementation Intent
Keep stable principles in ADR-008; keep changeable day counts, intervals, batch limits, and thresholds as typed defaults in Agent configuration. Delete an event only when eligibility is proven and canonical and derived state can be updated consistently.

## Target Files or Areas
- `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`
- `scripts/agent/memory/`, `scripts/db/maintenance.py`, `scripts/db/store_impl.py`, `scripts/db/schema_sql.py`
- `tests/agent/memory/`, `tests/agent/config/`, `tests/db/`
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

## Required Changes
- Configuration: replace the single `memory_retention_days` setting with event-type-specific settings; add defaults of 90 days for `investigation_result` and `work_result`, 180 days for `resolution` and resolved `review_finding`, 365 days for `decision_history`, and 180 days for a resolved `failure` (from `resolved_at`) and a recurring `failure` (from `last_recurred_at`); add maintenance defaults (interval 24 hours, batch size 500, maximum 1,000 rows per cycle, high-importance threshold 0.8); define unresolved failures, unresolved review findings, and legal hold as non-expiring by age; preserve unknown event types; add typed fields and validators, including `batch_size <= max_rows_per_cycle`.
- Retention: implement state-aware eligibility queries over event type, resolution state, recurrence, importance, active relations, legal hold, backup state, and database consistency; use `resolved_at` and `last_recurred_at` per the canonical contract; delete canonical events and derived FTS and Vector state as one consistent operation; add a dedicated bounded retention task integrated with the lifecycle; record last run, result, deleted count, blocked count, and failure reason; separate or retire the age-only `prune_old_memories()` path; remove the legacy single field from the active configuration contract; update `SHARED-004` and `SHARED-005` only after evidence exists.

## Constraints
- Do not place numeric retention values in ADR-008 or copy them into design documents (`skills/DESIGN.md` No concrete configuration values).
- Do not reuse age-only pruning; do not delete an event when eligibility cannot be proven.
- Do not close `SHARED-004` or `SHARED-005` through documentation alone.

## Acceptance Criteria
- Configuration, typed models, validators, and canonical documentation agree.
- No Episodic event is deleted solely because of age, and unknown types are preserved.
- Canonical events and derived indexes remain consistent after a purge.
- Retention is bounded by the batch and per-cycle limits.
- `SHARED-004` and `SHARED-005` can be removed with implementation and test evidence.

## Testing Expectations
Defaults and validation; cross-field validation; event-type and state eligibility; unresolved failure and review-finding preservation; recurring failures; legal hold and relations; unknown-type fail-closed; FTS and optional Vector consistency; batch and per-cycle limits; task lifecycle and failure diagnostics. Run `rules/toolchain.md`.

## Documentation Impact
Retention principles and failure behavior in the Agent memory documents; defaults are described by policy and point to `config/agent.toml`. Handled in issues/20261127-085937_amem009_docs-manifests-sync.md.

## Out of Scope
- EventBus retention (issues/20261127-085932_amem004_eventbus-retention-registry.md) and capacity for the five other stores (issues/20261127-085934_amem006_sqlite-capacity-policies.md).

## Dependencies
- Depends on issues/20261127-085931_amem003_episodic-core-recovery.md.
- Blocks issues/20261127-085936_amem008_legacy-memory-removal.md and issues/20261127-085937_amem009_docs-manifests-sync.md.

## Unresolved Questions
- `不明`: maintainer confirmation of the numeric defaults and of the `last_recurred_at` and `resolved_at` field contract.
- `不明`: the approved definition of legal hold and backup-state eligibility.

## AI Implementation Instruction
Implement retention only for Episodic events. Do not add speculative defaults beyond those listed. Stop and report if the canonical event contract from issues/20261127-085931_amem003_episodic-core-recovery.md does not yet define `resolved_at` and `last_recurred_at`.

## Adversarial Verification (2026-12-02)
- Confirmed: `memory_retention_days` is a single `MemoryConfig` field (`config_dataclasses.py` 232, default 90) built in `config_section_builders.py` 232 and 250, validated in `services/config_validators.py` 276, registered in `services/config_field_registry.py` 250, and used by `agent/memory/store.py` 224 and `agent/commands/memory_data_ops.py` 498 through `db.maintenance.prune_old_memories` (age-only, `maintenance.py` 601). Tests that must change with the field: `tests/agent/test_config_dataclasses.py`, `test_config_builders.py`, `_config_test_defaults.py`, `tests/agent/services/test_config_reload_parity.py`.
- Precondition not met: the issue depends on `amem003` for `resolved_at` and `last_recurred_at`. `amem003` is archived (its plan is in `plans/done/20261201-211818_amem003_episodic-core-recovery.md`, and the implementation procedure `implementations/20261201-222749_01_scripts_db_schema_sql.py.md` is open), but `episodic_events` appears nowhere under `scripts/` or `tests/`, and the frozen plan contains no `resolved_at`, `last_recurred_at`, or `resolution` match. The current `memories` table (`schema_sql.py` 100-120) has only `memory_type` (`semantic|episodic`), `importance`, `pinned`, `created_at`, `updated_at`; there is no event type, resolution state, or recurrence. Eligibility over those attributes cannot be written or tested today. The issue's own instruction ("stop and report if the contract does not define them") applies now.
- Defect: rule conflict. "Unresolved failures are non-expiring by age" and "a recurring failure expires 180 days after `last_recurred_at`" collide for an unresolved recurring failure; the precedence is undefined. Also undefined: a failure that is resolved and recurred afterwards. Needs an owner ruling (recommendation: any unresolved state wins; a recurrence resets the clock only for resolved failures).
- Defect: "high-importance threshold 0.8" is listed as a default but its effect is never stated (protect from deletion? extend the period?). `importance` defaults to 0.5 in the schema. Do not add a default whose behavior is undefined (the issue forbids speculative defaults).
- Defect: "legal hold" and "backup state" have no representation in `session.sqlite` and no approved definition (the issue admits this under Unresolved Questions). They cannot be eligibility inputs until defined; a conservative interim is to fail closed (treat undefined as blocked) and not ship those two inputs.
- Risk: `memory_links` declares `ON DELETE CASCADE` on both endpoints (`schema_sql.py` 125-127), so deleting an event silently deletes its links; "events required by active relations" must be checked before delete, not rely on the foreign key. Derived state: `memories_fts` is a virtual table with no foreign key; `memories_vec` is optional (`sqlite-vec`). Whether `SQLiteMemoryDeleteStore.delete_memories_before` already removes FTS and Vector rows was not traced (Needs Confirmation); the new delete path must do it in one transaction.

### Correction (2026-12-03)

Verified again against current source while this issue was processed; the plan is `plans/20261202-235450_amem005_episodic-retention-policy.md`.

- Superseded: "episodic_events appears nowhere under `scripts/` or `tests/`" no longer holds. The canonical tables are declared at `scripts/db/schema_sql.py:149-166` (`episodic_events`) and `scripts/db/schema_sql.py:167-173` (`episodic_relations`, `ON DELETE CASCADE` on both endpoints), and are read by `scripts/agent/memory/write_ops.py` and `scripts/db/session_consistency.py`. The Step 2 precondition is met, so this issue is plannable and `amem003`'s open procedure no longer blocks it.
- Still true: the canonical contract defines no `resolved_at` or `last_recurred_at` column, so those two clock anchors cannot be used as the Issue states them. The Plan anchors the age clock on `event_time` (`scripts/db/schema_sql.py:163`, indexed at `scripts/db/schema_sql.py:187`) and derives eligibility only from `event_type`, `resolution_state`, `recurrence`, and `importance` (`scripts/db/schema_sql.py:151-162`); no DDL column is added.
- Relation protection applies to `episodic_relations`, not to the legacy `memory_links`; the legacy link path stays with `amem008`.
- Line-number corrections: `config_section_builders.py` 232 is the `memory_retention_days` read inside `_build_memory_config`, which begins at `scripts/agent/config_section_builders.py:208`; the second number belongs to `scripts/agent/services/config_field_registry.py:250`. `scripts/agent/memory/store.py` 224 is `_maintenance_connection`, not a reader of `memory_retention_days`; the only reader is `scripts/agent/commands/memory_data_ops.py:498`, so `scripts/agent/memory/` is not an implementation target.
- Owner rulings that resolve the open questions (precedence conflict, the `0.8` threshold meaning, relation protection, the retired-key fence, the run record, the entry point, the new module) are recorded in the Plan's `### Owner rulings`; `maintenance_interval_hours` is dropped from the Plan because an interval cannot be enforced without persisted run state.
- Boundary risk: the retention task lifecycle should reuse the existing maintenance machinery in `scripts/agent/services/maintenance_jobs.py` (`MaintenanceJob`, `OperationProfile`, `StoreTarget`) and `db_maintenance_service.py` rather than add a second scheduler; not confirmed which one the issue means by "integrated with the lifecycle".

## Proposed Realization Approach
- Hold implementation until `amem003` code lands; meanwhile this issue can be planned, because the typed configuration and validators do not depend on the schema.
- Configuration (independent of `amem003`): add a frozen `EpisodicRetentionConfig` dataclass nested in `MemoryConfig` with `days_by_event_type: Mapping[str, int]` limited to the approved keys, `maintenance_interval_hours`, `batch_size`, `max_rows_per_cycle`; validators in `services/config_validators.py` enforce positive integers and `batch_size <= max_rows_per_cycle`; register in `config_field_registry.py` so reload parity tests cover it; keep the numeric defaults in code constants and `config/agent.toml` only (no ADR-008 or design-document values, per `skills/DESIGN.md`). Remove `memory_retention_days` from the active contract in the same change as the last reader (`store.py`, `memory_data_ops.py`), and update the four test files above; the physical removal of legacy data stays in `amem008`.
- Eligibility (after `amem003`): one SQL module `scripts/db/` function `select_retention_candidates(conn, now, cfg, limit)` returning ids with a reason code for each blocked row; use parameterized SQL; the predicate is a disjunction of the explicit allowed (type, state, age-from-field) triples; any row not matching a triple is preserved, which makes unknown types fail closed by construction. Blockers (relations, legal hold, backup state) are separate `NOT EXISTS` clauses.
- Deletion: one transaction per batch deleting `memories_fts` rows, optional `memories_vec` rows, links, and canonical rows together, then a post-check that counts orphans; reuse the consistency checks in `scripts/db/session_consistency.py` for the test oracle.
- Task: a retention job registered with the existing maintenance job registry, bounded by `batch_size` per transaction and `max_rows_per_cycle` per run; record `last_run`, `result`, `deleted`, `blocked`, `failure_reason` in a small state row in `session.sqlite` (a schema change: follow `rules/persisted-schema-change.md`, and note session DDL is create-only, see `schema_sql.py` line 79, so the table must ship with the new Episodic schema from `amem003`).
- Retire `prune_old_memories` as the Episodic path: keep the function only if the semantic memory still needs it; otherwise remove with `amem008`.
- Ledger: `SHARED-004` and `SHARED-005` are touched only after tests exist.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261127-085933
- **Related target files**: `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/memory/`, `scripts/db/maintenance.py`, `scripts/db/store_impl.py`, `scripts/db/schema_sql.py`

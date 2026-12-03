## Goal
- Define the configuration-managed Episodic retention policy over the canonical `episodic_events` columns and implement state-aware retention as a bounded on-demand maintenance job, so that no Episodic event is deleted on elapsed age alone (ADR-008 Decision Detail 23, INV-21, SHARED-004).

## Priority
High

## Scope
- **In-Scope**: typed retention configuration (per-event-type periods, batch and per-cycle bounds, importance protection threshold, recurrence step) with validators and registry entries; the state-aware eligibility decision; a single-transaction delete of canonical events with their derived FTS and Vector rows; the per-run record on the maintenance job record plus a typed run result; the on-demand job profile and its `/session retention` entry point; the documentation and governance records this Plan produces.
- **Out-of-Scope**: `resolved_at` and `last_recurred_at` DDL columns and any other schema change (owner ruling 2026-12-02: eligibility is derived from existing canonical columns); persisted retention state (`session.sqlite` has no retention table and none is added); legal hold and backup-state eligibility (no approved definition); physical removal of the retired `memory_retention_days` key and the age-only `prune_old_memories` path (amem008); EventBus retention; capacity policy for the other stores.
- **Dependencies**: Depends on `amem003` (closed 2026-12-01), which delivered the canonical `episodic_events` shape, taxonomy and `episodic_relations`. Blocks `amem008` and `amem009`.
  - **Depends on**: issues/20261127-085931_amem003_episodic-core-recovery.md | all | the eligibility predicate reads the canonical columns (`event_type`, `resolution_state`, `recurrence`, `importance`, `event_time`) and `episodic_relations` that that issue defined; its plan explicitly excluded retention.

## Background
ADR-008 Decision Detail 23 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139`) states that Episodic retention is state-aware: age alone never authorizes deletion, and the periods and their defaults are configuration owned by the Agent Memory specification. Governance entries SHARED-004 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:194`) and SHARED-005 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:214`) record that neither the retention behavior nor its configuration is defined, and INV-21 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285`) is Not verified. The only retention that exists in code is the age-only `memory_retention_days` setting and `prune_old_memories`, which belongs to the memory surface ADR-008 no longer permits.

## Problem
Age-only retention cannot protect unresolved failures, recurring events, high-importance events, or events referenced by active relations, and the current delete path covers only the retired `memories` shape. There is no canonical Episodic delete path, so a purge of canonical events would leave `episodic_events_fts` and `episodic_events_vec` rows that no longer resolve to an event (the orphan findings in `scripts/db/session_consistency.py:118-127`).

## Reason for Change
Retention must exist before `amem008` retires the single legacy setting, and SHARED-004/SHARED-005 can only be closed with implementation and test evidence, not with documentation. The canonical shape now exists (`scripts/db/schema_sql.py:149-173`), so the eligibility decision can be written and tested.

## Implementation Intent
Keep the stable principles in ADR-008 and put the changeable values in typed Agent configuration. Decide eligibility from canonical columns only, evaluate protection before age, fail closed on anything the policy does not approve, and delete only what the decision approved, in one transaction with its derived rows. Run retention as an on-demand job through the existing maintenance job registry rather than a new scheduler, and record each run on the job record plus a typed result object.

## Requirements
- `REQ-001`: Typed retention configuration in the Memory section: per-event-type periods, `batch_size`, `max_rows_per_cycle`, the importance protection threshold, and the recurrence step, as dataclass fields built from the raw config dict.
- `REQ-002`: Validation for those fields: positive integers, and the cross-field rule `batch_size <= max_rows_per_cycle`, through the same validator/registry pair the reload path uses (parity between startup build and `/reload`).
- `REQ-003`: State-aware eligibility: age alone never authorizes deletion.
- `REQ-004`: Precedence: an unresolved state wins, so the age clock runs only for resolved or verified events (owner ruling 2026-12-02).
- `REQ-005`: An event whose `importance` is at or above the protection threshold is never deleted by age (the threshold means protection, per the owner ruling).
- `REQ-006`: Recurrence extends the period as `period(event_type) + recurrence × step` for resolved events only; the clock anchor is `event_time` (owner ruling 2026-12-02), because `increment_recurrence` (`scripts/agent/memory/write_ops.py:296-311`) does not touch `updated_at` and no resolution-state UPDATE path exists.
- `REQ-007`: An event referenced by an active `episodic_relations` row is preserved; the plan does not rely on `ON DELETE CASCADE` (`scripts/db/schema_sql.py:168-171`).
- `REQ-008`: Fail closed: an event whose event type is not in the approved policy, or whose state is `unresolved`, is preserved with a recorded blocked reason.
- `REQ-009`: Delete the canonical event and its derived `episodic_events_fts` and `episodic_events_vec` rows in one transaction, and re-check after the run that no orphan row remains (`scripts/db/session_consistency.py:102-170`).
- `REQ-010`: Bound the run: `batch_size` rows per transaction, `max_rows_per_cycle` rows per run.
- `REQ-011`: Record each run — result, deleted count, blocked count, failure reason — on the maintenance job record (`scripts/agent/services/maintenance_jobs.py:89-93`) and in the typed run result; no persisted retention table is added (owner ruling 2026-12-02).
- `REQ-012`: Execute retention as a job registered with the existing `MaintenanceJobRegistry` under a declared `OperationProfile`, and expose it as the `/session retention` subcommand (owner ruling 2026-12-02).
- `REQ-013`: Do not reuse the age-only path: `prune_old_memories` (`scripts/db/maintenance.py:601-637`) and the retired `memory_retention_days` key stay as they are; physical removal belongs to `amem008`, and the fence test still requires the key in `config/agent.toml`.
- `REQ-014`: Record the retention decisions in the ADR-008 Approval Record before the delete path is implemented (Decision Detail 27 gate, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`), and update INV-21 coverage plus SHARED-004/SHARED-005 only after the tests exist.
- `REQ-015`: Legal hold and backup state are not eligibility inputs in this Plan: no approved definition and no representation in `session.sqlite` (the Issue's own Unresolved Questions). They stay recorded as unknowns and the implementation does not ship them.

## Implementation Target Files
**Freeze status**: Frozen (all 33 rows `Verified`; no path appears in both `Implementation Target Files` and `Reference Files`; no directory, glob, or group value. Verified at the recorded `Evidence revision`.)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | Record the retention decisions (state-aware precedence, protection, relation protection, recurrence extension) in the Approval Record, and update the INV-21 verification row with the test citation once the test lands | REQ-014; AC-09 | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:139-143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:361`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:417-424` | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` (ADR-cited), `tests/agent/test_safety_tier_single_source.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Add the typed retention fields to `MemoryConfig` with the approved defaults | REQ-001; AC-01 | `scripts/agent/config_dataclasses.py:213`, `scripts/agent/config_dataclasses.py:232`; `scripts/agent/config_dataclasses.py:181` (`dict[str, int]` field precedent) | `tests/agent/test_config_dataclasses.py`, `tests/agent/_config_test_defaults.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Build the new fields from the raw config dict in `_build_memory_config` | REQ-001; AC-01 | `scripts/agent/config_section_builders.py:208-242`, `scripts/agent/config_section_builders.py:184` (`_get_dict` precedent) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Add the per-field validators and the cross-field `batch_size <= max_rows_per_cycle` validator | REQ-002; AC-01 | `scripts/agent/services/config_validators.py:276-280` (`validate_memory_retention_days`, `_require_at_least`) | `tests/agent/services/test_typed_validators.py`, `tests/agent/services/test_config_reload_parity.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the new fields in `CONFIG_FIELD_REGISTRY` with the shared rule objects | REQ-002; AC-01 | `scripts/agent/services/config_field_registry.py:250-256`; `scripts/shared/config_field_types.py:39`, `scripts/shared/config_field_types.py:44` | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Verified |
| `config/agent.toml` | Modify | Add the retention keys to the Memory section; `memory_retention_days` stays present | REQ-001, REQ-013; AC-01, AC-08 | `config/agent.toml:86-102`; `tests/tools/test_legacy_memory_surface_inventory.py:55-59`, `tests/tools/test_legacy_memory_surface_inventory.py:189-191` | `tests/tools/test_legacy_memory_surface_inventory.py`, `tests/agent/test_config_builders.py` | Verified |
| `scripts/db/episodic_retention.py` | Create | New file: the eligibility decision and the bounded single-transaction delete. Lives in `db/` because `db` may import only `shared` (`lint-imports`), so it receives plain typed values, never the agent config dataclass | REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010; AC-02, AC-03, AC-04, AC-05 | `scripts/db/schema_sql.py:149-173` (canonical events and the relation cascade), `scripts/db/schema_sql.py:174-180` (FTS), `scripts/db/schema_sql.py:195-199` (Vector), `scripts/db/schema_sql.py:187` (the `event_time` index the predicate uses); `scripts/db/maintenance.py:148-176` (`_retention_guard`, `DbMaintenanceConfig` pattern); `scripts/db/store_impl.py:177-213` (the bounded single-transaction delete pattern); `scripts/db/maintenance.py` is 23658 B against the 24576 B gate (`rules/tool-gates.md:21`), 918 B headroom, so the engine cannot be added there | `tests/db/test_episodic_retention.py` | Verified |
| `scripts/db/__init__.py` | Modify | Document the new subpackage and export its public symbols | REQ-009; AC-04 | `scripts/db/__init__.py:11`, `scripts/db/__init__.py:16`, `scripts/db/__init__.py:69` | `tests/db/test_db_public_api.py` | Verified |
| `scripts/agent/services/models.py` | Modify | Add the typed run result (result, deleted, blocked, failure reason, verified) beside `DbPurgeResult` | REQ-011; AC-06 | `scripts/agent/services/models.py:258-270` | `tests/agent/services/test_maintenance_jobs.py` | Verified |
| `scripts/agent/services/db_maintenance_service.py` | Modify | Add the retention run method that calls the engine and returns the typed result | REQ-011, REQ-012; AC-06, AC-07 | `scripts/agent/services/db_maintenance_service.py:40-45`, `scripts/agent/services/db_maintenance_service.py:125-165` | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Verified |
| `scripts/agent/services/maintenance_jobs.py` | Modify | Declare the `retention` `OperationProfile` (confirm level, cooperative cancelability, write) in `OPERATION_PROFILES` | REQ-012; AC-07 | `scripts/agent/services/maintenance_jobs.py:128-174`, `scripts/agent/services/maintenance_jobs.py:60-63` | `tests/agent/services/test_maintenance_jobs.py` | Verified |
| `scripts/agent/commands/enums.py` | Modify | Add the `retention` action to `DbAction` | REQ-012; AC-07 | `scripts/agent/commands/enums.py:37-47` (`DbAction`; the former `:34-44` started at `MemoryAction.PRUNE`) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify | Add the `/session retention` subcommand spec and the help string | REQ-012; AC-07 | `scripts/agent/commands/command_defs_list.py:107`, `scripts/agent/commands/command_defs_list.py:135` | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/db_session_ops.py` | Modify | Dispatch `retention` to the service method | REQ-012; AC-07 | `scripts/agent/commands/db_session_ops.py:75` | `tests/agent/commands/test_command_blocking_offload.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify | Register the job and render the run outcome | REQ-011, REQ-012; AC-06, AC-07 | `scripts/agent/commands/cmd_session.py:310-330`, `scripts/agent/commands/cmd_session.py:428` | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | Assert the new fields and their defaults | REQ-001; AC-01 | `tests/agent/test_config_dataclasses.py:288` (`MemoryConfig(...)` construction) | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify | Add the new keys to the builder value table | REQ-001; AC-01 | `tests/agent/test_config_builders.py:150`, `tests/agent/test_config_builders.py:179` | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/_config_test_defaults.py` | Modify | Extend the Memory defaults table | REQ-001; AC-01 | `tests/agent/_config_test_defaults.py:144-149` | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/services/test_config_reload.py` | Modify | Extend the pinned Memory section field set | REQ-002; AC-01 | `tests/agent/services/test_config_reload.py:1075-1095` | `tests/agent/services/test_config_reload.py` | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Add the retention fields to the shared value table; the mapping field needs the dedicated case the module docstring already defines for structured entries | REQ-002; AC-01 | `tests/agent/services/test_config_reload_parity.py:13-18` (the docstring paragraph; the former `:17-24` fell on its last lines and the import block) | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `tests/db/test_episodic_retention.py` | Create | New file: contract tests for eligibility, protection precedence, recurrence extension, relation protection, fail-closed types, batch bounds, and post-run consistency; `pytestmark = pytest.mark.contract` with the ADR path citation | REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-015; AC-02, AC-03, AC-04, AC-05, AC-10 | `rules/toolchain.md:117-122` and `tools/check_test_taxonomy.py:28-34` (citation forms); oracle `scripts/db/session_consistency.py:102-170`, `scripts/db/session_consistency.py:362` | `tests/db/test_episodic_retention.py` | Verified |
| `tests/agent/services/test_maintenance_jobs.py` | Modify | Assert the new operation profile and its cancelability through the registry | REQ-012; AC-07 | `tests/agent/services/test_maintenance_jobs.py` (module exists, 12031 B) | `tests/agent/services/test_maintenance_jobs.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Add the `/session retention` dispatch and run-record test | REQ-011, REQ-012; AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py:803-836`, `tests/agent/commands/test_agent_cmd_session.py:446-450` | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify | Regenerate for the new public symbol in `scripts/agent/services/models.py` and the new service method module entries | REQ-011, REQ-014; AC-09 | `tools/generate_reference_table.py:476`, `tools/generate_reference_table.py:1052`; `registry/manifests/agent_api.yaml` | `uv run python tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the generated block for the new symbols | REQ-011, REQ-014; AC-09 | `tools/generate_reference_table.py:112`, `tools/generate_reference_table.py:477`; `docs/23_agent/agent_14_reference-api-subpackages-generated.md:134` | `uv run python tools/generate_reference_table.py --check` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify | Update the INV-21 coverage row from Not verified to the new contract test | REQ-014; AC-09 | `docs/10_adr/adr_01_index.md:223` (the ADR-008 INV-21 row, `Not verified`) and `docs/10_adr/adr_01_index.md:263` (the `Not verified` summary row); `tools/generate_reference_table.py:525` | `uv run python tools/generate_reference_table.py --check` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify | Regenerated fact manifest for the INV-21 row | REQ-014; AC-09 | `tools/generate_reference_table.py:549`; `registry/manifests/invariant_coverage.yaml:383-385` (the ADR-008 INV-21 row, `Not verified`); the INV-21 row at `registry/manifests/invariant_coverage.yaml:288-290` is ADR-006 EventBus retention, a different invariant with the same number, so it does not change | `uv run python tools/generate_reference_table.py --check` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Update SHARED-004 and SHARED-005 with the implementation and test evidence, and register the Needs-confirmation marker for the recurrence step value | REQ-014, REQ-015; AC-09 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:194`, `tests/tools/test_check_needs_confirmation_inventory.py:41` (the live governance file is the inventory source), `tools/check_needs_confirmation_inventory.py:363-409` (the fields an active entry must carry) | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | State the retention policy (protection before age, precedence, fail-closed) without numeric values, and reword the "no command gives users a way to delete it" line so the maintenance run is described as a maintenance operation, not CRUD | REQ-003, REQ-004, REQ-008, REQ-015; AC-02, AC-09, AC-10 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md:32`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md:57`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md:119` | `tests/agent/memory/test_memory_docs_examples.py`, `uv run python tools/check_docs_content_policy.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | List the new Memory keys in the key table; `memory_retention_days` stays described as retired and removal-pending | REQ-001, REQ-013; AC-01, AC-08 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207` | `uv run python tools/check_docs_consistency.py --domain agent` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Add the `/session retention` row and the off-loop subcommand list entry | REQ-012; AC-07 | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:70-74` | `uv run python tools/check_docs_consistency.py --domain agent` | Verified |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Update the subcommand-to-service mapping and the service-coverage operation list; the job-record statement itself is not in this file, it is in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (row 31) | REQ-012; AC-07 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:59` (the mapping line) and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:55` (the service coverage list that names the operations) | `uv run python tools/check_docs_consistency.py --domain agent` | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Document the new `db/episodic_retention.py` module and its boundary; `prune_old_memories` stays described as removal-pending | REQ-009, REQ-013; AC-04, AC-08 | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:17`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:24` | `uv run python tools/check_docs_consistency.py --domain db` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Canonical Episodic shape and the create-only session DDL; the Plan adds no DDL, so the file is read to confirm the columns the predicate uses | `scripts/db/episodic_retention.py`; REQ-003 |
| `scripts/db/maintenance.py` | Supplies the typed-config-from-owning-process pattern (`DbMaintenanceConfig`, `_retention_guard`) that the new engine follows, and the age-only path this Plan must not reuse | `scripts/db/episodic_retention.py`; REQ-001, REQ-013 |
| `scripts/db/session_consistency.py` | Canonical, FTS, Vector and relation counts used as the post-run oracle in the tests | `tests/db/test_episodic_retention.py`; REQ-009 |
| `scripts/agent/memory/write_ops.py` | Shows that `increment_recurrence` does not update `updated_at`, which is why the clock is anchored on `event_time`, and that the canonical save path is not a delete path | REQ-006 |
| `scripts/agent/production_config_validator.py` | Derives the accepted `config/agent.toml` keys from the dataclass fields; adding fields needs no change here | REQ-001 |
| `scripts/agent/commands/memory_data_ops.py` | The last reader of the retired `memory_retention_days`; read to confirm the Plan does not change it | REQ-013 |
| `tests/tools/test_legacy_memory_surface_inventory.py` | Fence that fails when a retired memory key is removed from `config/agent.toml`; it pins the Plan's decision to keep the key | REQ-013 |
| `tests/agent/commands/test_command_registry_consistency.py` | Generic handler/subcommand consistency check that the new subcommand must pass without modification | REQ-012 |
| `tests/db/test_db_public_api.py` | Generic `__all__` resolution check that covers the new exports | REQ-009 |
| `config/documentation_canonical_sources.toml` | Canonical Source Registry: the memory document already owns the taxonomy and retention defaults, so no new entry is added; the registry checker must still pass | REQ-014 |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Named by the Issue, but its prose sync belongs to `amem009`; read only to confirm no numeric values are written there | REQ-014 |

## Acceptance Criteria
- `AC-01` (REQ-001, REQ-002): the dataclass fields, builder, validators, registry entries, and `config/agent.toml` agree on every retention key, and the startup build and the `/reload` path accept and reject the same values with the same field-level text.
- `AC-02` (REQ-003, REQ-004, REQ-008): no Episodic event is deleted solely because of elapsed age; an unresolved event and any event type outside the approved policy are preserved and reported as blocked with a reason.
- `AC-03` (REQ-005, REQ-006, REQ-007): protection is evaluated before age — importance at or above the threshold is preserved, recurrence extends the period as `period + recurrence × step` from `event_time` for resolved events only, and an event referenced by an active relation is preserved.
- `AC-04` (REQ-009): after a run the canonical, FTS and Vector counts are consistent and no orphan row remains; a Vector failure does not invalidate canonical rows.
- `AC-05` (REQ-010): a run deletes at most `batch_size` rows per transaction and `max_rows_per_cycle` rows in total.
- `AC-06` (REQ-011): the run result reports result, deleted, blocked and failure reason, and the same values are recorded on the job record.
- `AC-07` (REQ-012): `/session retention` runs as a registered job with the declared profile (confirm level, cooperative cancelability, write) and the single session writer slot.
- `AC-08` (REQ-013): the age-only `prune_old_memories` path and `memory_retention_days` are unchanged, and the retired-key fence test still passes.
- `AC-09` (REQ-014): the ADR-008 Approval Record holds the retention decisions, INV-21 coverage cites the new contract test, and SHARED-004/SHARED-005 carry implementation and test evidence.
- `AC-10` (REQ-015): legal hold and backup state are absent from the eligibility predicate and recorded as open unknowns.

## Tests
- `REQ-001`, `REQ-002`: defaults and cross-field validation, plus the startup-build/reload parity table (`tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/_config_test_defaults.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`).
- `REQ-003`-`REQ-008`: eligibility by event type, resolution state, recurrence, importance threshold, active relations, and fail-closed preservation of unmapped types (`tests/db/test_episodic_retention.py`, `pytestmark = pytest.mark.contract`).
- `REQ-009`: single-transaction delete of canonical plus derived rows, with the consistency counts from `scripts/db/session_consistency.py` as the oracle, and a Vector-absent case.
- `REQ-010`: batch and per-cycle bounds, including a run that stops at the limit and a cancellation at a progress callback.
- `REQ-011`, `REQ-012`: run record and job profile through the registry (`tests/agent/services/test_maintenance_jobs.py`) and the command dispatch (`tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`).
- `REQ-013`: the retired-key fence (`tests/tools/test_legacy_memory_surface_inventory.py`) and the existing `prune_old_memories` tests must pass unchanged.
- `REQ-014`: `uv run python tools/generate_reference_table.py --check`, `uv run python .github/run_cited_adr_tests.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_needs_confirmation_inventory.py`.
- `REQ-015`: a test that an event with no policy entry for its type is preserved; no test asserts legal-hold behavior.

## Documentation Impact
Required. The policy statement (protection before age, precedence, fail-closed) is the Agent Memory specification's content, in the document that owns the event-type taxonomy per ADR-008 Decision Detail 24 (`docs/23_agent/agent_11_01_memory-overview-and-modes.md`); `docs/00_index.md`'s memory-layer task mapping names `agent_04_01`, `agent_08_01` and `agent_11_03`, not this file, and `config/documentation_canonical_sources.toml` has no entry for it, so the row rests on the ADR delegation rather than the task mapping or the registry, driven by REQ-003, REQ-004, REQ-008, REQ-014; it must state the policy without numeric values (`skills/DESIGN.md` No concrete configuration values). The configuration key list is driven by REQ-001 (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`), the new subcommand by REQ-012 (`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`), the module boundary by REQ-009 (`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`), and the Approval Record plus INV-21 coverage by REQ-014 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`). The Issue assigns the general prose sync to `amem009`; this Plan carries only the rows above, which the consistency and content-policy checkers require for the change itself.

## Assumptions
- The numeric defaults from the Issue (90 days for `investigation_result` and `work_result`, 180 for `resolution` and resolved `review_finding`, 365 for `decision_history`, 180 for `failure`, batch 500, per-cycle 1000, protection threshold 0.8) are treated as approved configuration defaults by the owner (2026-12-02); they are configuration values, not ADR decisions, and stay out of ADR and design documents.
- `'verified'` in `resolution_state` (`scripts/db/schema_sql.py:152`) counts as a resolved state for the clock.
- The clock anchor is `event_time`; `updated_at` is not used because no write path updates it on state change or recurrence.
- The per-run record lives on the job record and the typed result; it is not persisted across runs, so `last run` means the current run's record visible through the job registry, not a stored history.
- Protection is evaluated before age; the order is state, protection, relations, then age.
- Citation positions and `Churn (30d)` values are those at the recorded `Evidence revision`. The four documentation and manifest files that drifted after the freeze (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`) were re-read there; every claim still holds, and only line positions (one or two lines) and commit counts moved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-001 | The recurrence step value (candidate 15 days) is not part of the Issue's listed defaults | No maintainer approval for a per-recurrence extension value | Owner ruling; the value ships as a code default with a Needs-confirmation marker registered in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` until confirmed. It only qualifies a configuration value, not which file or symbol a target row changes | False |
| UNK-002 | The approved definition of legal hold | No definition and no representation in `session.sqlite` | Owner decision; excluded from eligibility in this Plan (REQ-015) | False |
| UNK-003 | The approved definition of backup-state eligibility | No definition; ADR-008 DD-22 makes a verified backup a recovery source only | Owner decision; excluded from eligibility in this Plan (REQ-015) | False |
| UNK-004 | `pyan3` and `git-fame` are not installed on this host | Call graph and per-author contribution data | Blast radius uses direct importer counts from `rg`; Bus Factor comes from `git log` author shares via `tools/fill_affected_areas.py` | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns. The `File` column covers every `Implementation Target Files` row. Importer counts come from `tools/scan_blast_radius.py`, measured at the recorded `Evidence revision`; an earlier estimate for `scripts/agent/config_dataclasses.py` (13 scripts / 31 tests) is replaced by the measured 12 scripts / 32 test files. (static imports only, so a zero is not proof of absence); module sizes and headroom against the 24576 B gate are from `tools/fill_affected_areas.py`.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/episodic_retention.py` | Create | 1 importer (`db_maintenance_service`); new module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | 12 scripts importers, 32 test files | 16 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | 3 scripts importers, 4 test files | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | 4 scripts importers, 4 test files | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/maintenance_jobs.py` | Modify | 5 scripts importers, 8 test files | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/models.py` | Modify | 19 scripts importers, 14 test files | 9 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | 1 script importer, 4 test files; 22296 B against the 24576 B gate | 6 | High (94% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | read at startup by the agent process; production values mirrored in `/opt/llm/config/` | 22 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | documentation; read by `tools/check_adr_authority.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py` and `.github/run_cited_adr_tests.py` | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | 2 scripts importers, 3 test files | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/__init__.py` | Modify | 64 scripts importers, 59 test files (public API surface) | 4 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/services/db_maintenance_service.py` | Modify | 2 scripts importers, 0 test files; reached through the command dispatch | 4 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/commands/enums.py` | Modify | 1 script importer, 1 test file | 0 | High (83% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | 2 scripts importers, 8 test files | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/commands/db_session_ops.py` | Modify | 1 script importer, 2 test files | 2 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | test module; no importers | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | test module; no importers | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/_config_test_defaults.py` | Modify | shared defaults table read by `tests/agent/test_config_dataclasses.py` and `tests/agent/test_config_builders.py` | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | test module; no importers | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | test module; no importers | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_episodic_retention.py` | Create | new test module; no importers | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/services/test_maintenance_jobs.py` | Modify | test module; no importers | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | test module; no importers | 5 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | fact manifest; read by `tools/generate_reference_table.py --check` | 42 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | generated block; read by `tools/generate_reference_table.py --check` | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | generated row; read by `tools/generate_reference_table.py --check` | 32 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | fact manifest; read by `tools/generate_reference_table.py --check` | 19 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | governance entry; read by `tools/check_needs_confirmation_inventory.py` and `tests/tools/test_check_needs_confirmation_inventory.py` | 40 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | documentation; read by `tools/check_docs_content_policy.py` and `tests/agent/memory/test_memory_docs_examples.py` | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | documentation; read by `tools/check_docs_consistency.py --domain agent` (config key presence) | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | documentation; read by `tools/check_docs_consistency.py --domain agent` (command index check) | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | documentation; read by `tools/check_docs_consistency.py --domain agent` | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | documentation; read by `tools/check_docs_consistency.py --domain db` | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Architecture: the policy values live in the agent configuration layer; the eligibility decision and the delete live in the `db/` layer, because `lint-imports` keeps the contract `db must not import from agent, mcp_servers, or rag` (verified at the evidence revision: 9 contracts kept, 0 broken). The engine receives a frozen typed policy built by the process that owns the configuration file, following the `DbMaintenanceConfig` precedent (`scripts/db/maintenance.py:171`), so no `db/` module reads a configuration file.

The engine lives in a new module `scripts/db/episodic_retention.py` rather than in `scripts/db/maintenance.py`, which is 23658 B against the 24576 B `scripts/` gate (918 B headroom, `rules/tool-gates.md:21`); adding the predicate, the delete and the post-check there was predicted to breach the gate.

Eligibility is one parameterized SELECT over `event_type`, `resolution_state`, `recurrence`, `importance`, `event_time` and an `EXISTS` check on `episodic_relations`. The predicate is a disjunction of the approved (type, state) triples; a row matching no triple is preserved and reported with a blocked reason, which makes unmapped types fail closed by construction. The DDL CHECK (`scripts/db/schema_sql.py:151`) already rejects event types outside the approved taxonomy, so an unknown type can only arrive from a restored backup or a manual row, and fail-closed covers that case.

Protection order is fixed: state precedence (REQ-004) → importance threshold (REQ-005) → active relation (REQ-007) → age against the effective period. Deleting is one transaction per batch that removes the canonical row, its `episodic_events_fts` row and, when the Vector store is enabled, its `episodic_events_vec` row; `episodic_relations` rows are not relied on through `ON DELETE CASCADE` because relation protection means they must not be reached. The post-run check uses the canonical and orphan counts in `scripts/db/session_consistency.py:102-170`.

Consumer scan for `MemoryConfig` and `memory_retention_days` (`tools/scan_change_consumers.py`, testmon used, data 0.2 days old): 35 `scripts/` candidates, 15 doc candidates, 8 ADR-test citations, plus 20 test files referencing `MemoryConfig`. Recorded as: target rows `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`; reference rows `scripts/agent/production_config_validator.py`, `scripts/agent/commands/memory_data_ops.py` (not affected: the Plan does not change the retired reader), `tests/tools/test_legacy_memory_surface_inventory.py` (not affected: the fence requires the key to stay in `config/agent.toml`, which is the owner's ruling); docs candidates `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md` (not affected: it states the key is retired and removal-pending under SHARED-003, which this Plan does not change), `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_01_index.md`.

Predictable fallout check: `tests/agent/services/test_config_reload.py:1075-1095` pins the Memory section field set and must gain the new keys; `tests/agent/_config_test_defaults.py:144-149` and `tests/agent/test_config_builders.py:150` pin the defaults tables; `tests/agent/services/test_config_reload_parity.py:254-261` (`_MEMORY_LIVE`) is the shared value table that must gain the retention keys; `tests/tools/test_check_needs_confirmation_inventory.py` parses fixture input, not the live governance file, so its entry counts are unchanged by updating SHARED-004/SHARED-005 in place, and only `tests/tools/test_check_needs_confirmation_inventory.py:41` reads the real document; `tests/tools/test_check_compat_shims.py:795` (count 18) is not affected; `tests/db/test_db_public_api.py:38-63` covers the new `__all__` names generically; `tests/agent/commands/test_command_registry_consistency.py` reads `_COMMANDS` generically; `tests/agent/services/test_config_reload_parity.py:17-24` states that a mapping field cannot run through the generic table, which is why the retention mapping needs a dedicated case. `tools/generate_reference_table.py --check` compares the generated blocks with `registry/manifests/agent_api.yaml` and `registry/manifests/invariant_coverage.yaml`, so both are target rows.

Run record: `MaintenanceJob` already carries `outcome` and `verified` (`scripts/agent/services/maintenance_jobs.py:89-93`), so the run record is the job record plus a typed result in `scripts/agent/services/models.py`; no persisted state table is added. The consequence is recorded as a deviation: the Issue's proposed single-row state table is replaced, and the maintenance interval default is dropped because a run record that is not persisted cannot enforce an interval (owner ruling 2026-12-02/2026-12-03).

Operational check: no process holds a lock on `session.sqlite` that this Plan changes; `fuser` is not installed on this host, so the lock check is stated as not run. The listening service on 127.0.0.1:8015 is the agent process, which reads `config/agent.toml` at startup and through `/reload`.

### Owner rulings (2026-12-02 and 2026-12-03)

These are the decisions the Issue left open; they are recorded here because the Plan is built on them.

- Eligibility is derived from existing canonical columns only: no `resolved_at` or `last_recurred_at` DDL column, and no other schema change (the Issue asked for those two columns; the canonical contract does not define them).
- The age clock anchor is `event_time`, an immutable indexed column, because no write path updates `updated_at` on a state change or a recurrence.
- Precedence conflict resolved: an unresolved state wins; the recurrence extension applies only to resolved events.
- Recurrence formula: `effective_period = period(event_type) + recurrence x step`; `step` is a configuration-managed value whose default (15 days) is not approved (UNK-001).
- An event referenced by `episodic_relations` is protected from deletion rather than left to `ON DELETE CASCADE`.
- `memory_retention_days` stays in `config/agent.toml`; the new canonical keys are added alongside it; physical removal is deferred to `amem008`, and the retired-key fence test is not modified.
- The `0.8` high-importance threshold means protection (never delete by age); numeric defaults are treated as approved configuration values.
- The run record (last run, result, deleted, blocked, failure reason) lives on the maintenance job record plus a typed result object; no persisted retention state table, so no `session.sqlite` schema change.
- Entry point: the `/session retention` subcommand registered as an `OperationProfile("retention")` job; no new periodic scheduler.
- `maintenance_interval_hours` is not added: with no persisted run record an interval cannot be enforced, so the Issue's 24-hour maintenance default is dropped from this Plan. `batch_size` and `max_rows_per_cycle` remain because they bound a single run.
- Legal hold and backup state stay out of the eligibility inputs (undefined; the interim posture is fail closed through the approved-triple rule).
- The engine is a new module `scripts/db/episodic_retention.py` because `scripts/db/maintenance.py` has about 900 B of headroom under the module-size gate.

## Implementation steps

1. **Phase 1: Decision record and configuration contract**
   - [ ] Record the retention decisions in the ADR-008 Approval Record before any delete-path code is written (REQ-014; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Add the typed retention fields to `scripts/agent/config_dataclasses.py` (REQ-001; `scripts/agent/config_dataclasses.py`)
   - [ ] Build them from the raw dict in `scripts/agent/config_section_builders.py` (REQ-001; `scripts/agent/config_section_builders.py`)
   - [ ] Add the per-field and cross-field validators in `scripts/agent/services/config_validators.py` (REQ-002; `scripts/agent/services/config_validators.py`)
   - [ ] Register the fields in `scripts/agent/services/config_field_registry.py` (REQ-002; `scripts/agent/services/config_field_registry.py`)
   - [ ] Add the keys to the Memory section of `config/agent.toml`; keep `memory_retention_days` (REQ-001, REQ-013; `config/agent.toml`)

2. **Phase 2: Eligibility and delete engine**
   - [ ] Create `scripts/db/episodic_retention.py` with the frozen policy dataclass, the parameterized eligibility SELECT, the blocked-reason codes, and the bounded single-transaction delete with the post-run consistency check (REQ-003..REQ-010; `scripts/db/episodic_retention.py`)
   - [ ] Export the new symbols and the subpackage line in `scripts/db/__init__.py` (REQ-009; `scripts/db/__init__.py`)

3. **Phase 3: Run record, service method and command entry point**
   - [ ] Add the typed run result in `scripts/agent/services/models.py` (REQ-011; `scripts/agent/services/models.py`)
   - [ ] Add the retention run method in `scripts/agent/services/db_maintenance_service.py` (REQ-011, REQ-012; `scripts/agent/services/db_maintenance_service.py`)
   - [ ] Declare the `retention` operation profile in `scripts/agent/services/maintenance_jobs.py` (REQ-012; `scripts/agent/services/maintenance_jobs.py`)
   - [ ] Add the `retention` action in `scripts/agent/commands/enums.py` (REQ-012; `scripts/agent/commands/enums.py`)
   - [ ] Add the subcommand spec and help string in `scripts/agent/commands/command_defs_list.py` (REQ-012; `scripts/agent/commands/command_defs_list.py`)
   - [ ] Dispatch `retention` in `scripts/agent/commands/db_session_ops.py` (REQ-012; `scripts/agent/commands/db_session_ops.py`)
   - [ ] Register the job and render the run outcome in `scripts/agent/commands/cmd_session.py` (REQ-011, REQ-012; `scripts/agent/commands/cmd_session.py`)

4. **Phase 4: Tests**
   - [ ] Extend the config tests for the new fields, defaults and cross-field validation (REQ-001, REQ-002; `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/_config_test_defaults.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`)
   - [ ] Write the contract module for eligibility, protection precedence, relation protection, fail-closed types, batch bounds and post-run consistency (REQ-003..REQ-010, REQ-015; `tests/db/test_episodic_retention.py`)
   - [ ] Add the operation profile and cancelability case (REQ-012; `tests/agent/services/test_maintenance_jobs.py`)
   - [ ] Add the `/session retention` dispatch and run-record case (REQ-011, REQ-012; `tests/agent/commands/test_agent_cmd_session.py`)

5. **Phase 5: Generated blocks, documentation and governance, and deployment verification**
   - [ ] Regenerate `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-011; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
   - [ ] Update the INV-21 coverage row and regenerate `registry/manifests/invariant_coverage.yaml` after the contract test lands (REQ-014; `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`)
   - [ ] Update SHARED-004 and SHARED-005 with the implementation and test evidence and register the Needs-confirmation marker for UNK-01 (REQ-014, REQ-015; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Update the memory policy statement, the config key table, the command table, the subcommand-to-service mapping, and the db maintenance module list (REQ-003, REQ-004, REQ-008, REQ-009, REQ-012, REQ-013; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`)
   - [ ] Deployment validation: `config/agent.toml` is copied by the existing `deploy/deploy.sh`:152 `cp` line and `scripts/` is rsync'd wholesale, so no `deploy.sh` change is required; confirm no new `config/*.toml` file is added, run `bash deploy/deploy.sh` for the touched files, and confirm `session.sqlite` needs no migration because the Plan adds no DDL (REQ-001, REQ-009; `config/agent.toml`)

### Release units
**Unit**: config contract | **Phases**: 1, 4 | **Reason**: adding the fields breaks the pinned Memory section field set, the defaults tables and the parity table until the Phase 4 tests are updated, so Phase 1 cannot be validated alone
**Unit**: run path | **Phases**: 2, 3 | **Reason**: the command dispatch calls the service method that calls the engine, and the profile is asserted through a run, so the engine, the result object and the wiring cannot be validated independently
**Unit**: evidence and governance | **Phases**: 4, 5 | **Reason**: the INV-21 coverage row, the generated manifests and SHARED-004/SHARED-005 cite the Phase 4 tests; recording them before the tests land leaves claims without evidence and generated-block drift

Phase 4 is listed in two `Phases` lines, so a Phase 4 row's `Release unit` is taken from the unit whose `Reason` names the mechanism that row protects: the config test rows (`tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/_config_test_defaults.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`) are named by the `config contract` Reason (pinned field set, defaults tables, parity table), and the remaining Phase 4 rows (`tests/db/test_episodic_retention.py`, `tests/agent/services/test_maintenance_jobs.py`, `tests/agent/commands/test_agent_cmd_session.py`) are named by the `evidence and governance` Reason (that unit cites the Phase 4 tests as the evidence).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/episodic_retention.py` | Unit + integration against a real `session.sqlite` fixture | `uv run pytest tests/db/test_episodic_retention.py` | Eligibility, protection precedence, relation protection, fail-closed, batch bounds pass; post-run consistency counts are zero |
| `scripts/db/episodic_retention.py` | Module size gate | `uv run python tools/check_module_size.py` | New module under 24576 B; `scripts/db/maintenance.py` unchanged at its recorded size |
| `scripts/db/episodic_retention.py`, `scripts/db/__init__.py` | Import-layer contract | `uv run lint-imports` | 9 contracts kept, 0 broken; no `db` import of `agent` |
| `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py` | Contract parity between startup build and `/reload` | `uv run pytest tests/agent/services/test_config_reload_parity.py tests/agent/services/test_config_reload.py tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py` | Same accept/reject results and field-level text; pinned field sets updated |
| `scripts/agent/services/maintenance_jobs.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py` | Registry and offload contract | `uv run pytest tests/agent/services/test_maintenance_jobs.py tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py tests/agent/commands/test_command_registry_consistency.py` | Profile declared, job recorded, cooperative cancellation honored at the next progress callback |
| `config/agent.toml`, `tests/tools/test_legacy_memory_surface_inventory.py` | Fence test (must pass unchanged) | `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py` | `memory_retention_days` still assigned; new keys accepted as known keys |
| `tests/db/test_episodic_retention.py` | Test-taxonomy gate | `uv run python tools/check_test_taxonomy.py` | New module classified contract with an ADR citation |
| `docs/*` rows | Docs consistency and content policy | `uv run python tools/check_docs_content_policy.py` and `uv run python tools/check_docs_consistency.py --domain agent` and `--domain db` | No numeric values in docs; registered command appears in the command index and chapter doc |
| `registry/manifests/agent_api.yaml`, `registry/manifests/invariant_coverage.yaml` | Generated-block drift | `uv run python tools/generate_reference_table.py --check` | Manifests match the generated blocks |
| whole change | Full validation sequence | `uv run pytest -n logical` then `uv run pre-commit run --all-files` and `uv run python .github/run_cited_adr_tests.py` | Baseline 17543 passed, 4 skipped; the only current failure is the template-leftover check on this Plan and clears when the Plan is filled; coverage gate met by the new tests |

## Risks
- **Risk**: a wrong precedence or period deletes canonical Episodic events irreversibly, and ADR-008 Decision Detail 27 blocks destructive implementation until the decisions are recorded → **Mitigation**: Phase 1 records the decisions in the Approval Record; the predicate is fail-closed by construction (a row matching no approved triple is preserved), and the contract tests assert preservation of unresolved, protected, related and unmapped events before any delete case.
- **Risk**: `scripts/db/maintenance.py` has only 918 B of headroom against the module size gate → **Mitigation**: the engine is a new module; `cmd_session.py` (22296 B) keeps 2280 B, and the dispatch stays a single branch.
- **Risk**: `episodic_relations` `ON DELETE CASCADE` would remove relation rows silently → **Mitigation**: relation protection prevents reaching the cascade; the tests assert that related events are preserved rather than deleted.
- **Risk**: the Vector store is optional (`sqlite-vec` loaded only when enabled), so a delete path that assumes it exists can fail a run → **Mitigation**: the Vector row is removed only when the store is enabled, and a Vector failure never invalidates canonical rows (INV-21).
- **Risk**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md:32` currently states that no command gives users a way to delete Episodic Memory, which the new subcommand contradicts → **Mitigation**: reword it as a maintenance run rather than a user-facing CRUD contract, consistent with INV-21.
- **Risk**: the run record is not persisted, so a history of runs is not observable across restarts; this is a deviation from the Issue's proposed state row → **Mitigation**: the job record and the typed result carry the per-run record, and the deviation is recorded in Design and reported to the owner.
- **Risk**: `.testmondata` is live (20 MB, 2026-12-02), so a test-selection run can skip affected tests → **Mitigation**: run the affected tests without `-p testmon`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: decision record and configuration contract | In Progress | — | — | The numeric defaults are owner-approved; UNK-001 (recurrence step) is recorded, not blocking |
| 2 | Phase 2: eligibility and delete engine | In Progress | — | — | Must not start before the Phase 1 Approval Record entry exists (ADR-008 DD-27) |
| 3 | Phase 3: run record, service method and command entry point | In Progress | — | — |  |
| 4 | Phase 4: tests | In Progress | — | — |  |
| 5 | Phase 5: generated blocks, docs, governance, deployment verification | In Progress | — | — | INV-21 coverage recorded only after the Phase 4 test lands |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | No blocker recorded; UNK-001 is a non-blocking configuration-value unknown | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261203-102752_01_docs_10_adr_adr_02_05_008_db-six-sqlite-store-separation.md.md | 1 | Procedure | Pending | — | — |
| implementations/20261203-102752_02_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261203-102752_03_scripts_agent_config_section_builders.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261203-102752_04_scripts_agent_services_config_validators.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261203-102752_05_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261203-102752_06_config_agent.toml.md | 1,5 | Procedure | Pending | — | — |
| implementations/20261203-102752_07_scripts_db_episodic_retention.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261203-102752_08_scripts_db___init__.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261203-102752_09_scripts_agent_services_models.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_10_scripts_agent_services_db_maintenance_service.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_11_scripts_agent_services_maintenance_jobs.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_12_scripts_agent_commands_enums.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_13_scripts_agent_commands_command_defs_list.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_14_scripts_agent_commands_db_session_ops.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_15_scripts_agent_commands_cmd_session.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261203-102752_16_tests_agent_test_config_dataclasses.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_17_tests_agent_test_config_builders.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_19_tests_agent_services_test_config_reload.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_20_tests_agent_services_test_config_reload_parity.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_21_tests_db_test_episodic_retention.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_22_tests_agent_services_test_maintenance_jobs.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_23_tests_agent_commands_test_agent_cmd_session.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261203-102752_24_registry_manifests_agent_api.yaml.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_25_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_26_docs_10_adr_adr_01_index.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_27_registry_manifests_invariant_coverage.yaml.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_28_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_29_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_30_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_31_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_32_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 5 | Procedure | Pending | — | — |
| implementations/20261203-102752_33_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 5 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/done/20261127-085933_amem005_episodic-retention-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-235450
- **Evidence revision**: `3d5a230b04b669b4b63bf2e2d7602bc922e91dae`
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`, `scripts/db/episodic_retention.py`, `scripts/db/__init__.py`, `scripts/agent/services/models.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/services/maintenance_jobs.py`, `scripts/agent/commands/enums.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/_config_test_defaults.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/db/test_episodic_retention.py`, `tests/agent/services/test_maintenance_jobs.py`, `tests/agent/commands/test_agent_cmd_session.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (33 rows; see `Implementation Target Files`)

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | 1 | AC-09 | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11`, `tests/agent/test_safety_tier_single_source.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (Configuration) | `scripts/agent/config_dataclasses.py` | 1 | AC-01 | `tests/agent/test_config_dataclasses.py`, `tests/agent/_config_test_defaults.py` | Explicit in issue |
| REQ-001 | Required Changes (Configuration) | `scripts/agent/config_section_builders.py` | 1 | AC-01 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-002 | Required Changes (Configuration); `scripts/agent/services/config_validators.py:276-280` | `scripts/agent/services/config_validators.py` | 1 | AC-01 | `tests/agent/services/test_typed_validators.py`, `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-002 | Required Changes (Configuration); `scripts/agent/services/config_validators.py:276-280` | `scripts/agent/services/config_field_registry.py` | 1 | AC-01 | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-001 | Required Changes (Configuration) | `config/agent.toml` | 1, 5 | AC-01, AC-08 | `tests/tools/test_legacy_memory_surface_inventory.py`, `tests/agent/test_config_builders.py` | Needs confirmation |
| REQ-013 | Constraints; `tests/tools/test_legacy_memory_surface_inventory.py:55-59` | `config/agent.toml` | 1, 5 | AC-01, AC-08 | `tests/tools/test_legacy_memory_surface_inventory.py`, `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Background (ADR-008 DD-23); Acceptance Criteria | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-004 | Adversarial Verification (2026-12-02) precedence defect; owner ruling 2026-12-02 | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-005 | Adversarial Verification (2026-12-02) undefined threshold effect; owner ruling 2026-12-02 | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-006 | Required Changes (Retention); owner ruling 2026-12-02; `scripts/agent/memory/write_ops.py:296-311` | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-007 | Adversarial Verification (2026-12-02) cascade risk; `scripts/db/schema_sql.py:168-171` | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |
| REQ-008 | Adversarial Verification (2026-12-02); Testing Expectations | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-009 | Required Changes (Retention); Adversarial Verification (2026-12-02) | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-010 | Required Changes (Configuration); Acceptance Criteria | `scripts/db/episodic_retention.py` | 2 | AC-02, AC-03, AC-04, AC-05 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-009 | Required Changes (Retention); Adversarial Verification (2026-12-02) | `scripts/db/__init__.py` | 2 | AC-04 | `tests/db/test_db_public_api.py` | Explicit in issue |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `scripts/agent/services/models.py` | 3 | AC-06 | `tests/agent/services/test_maintenance_jobs.py` | Derived from confirmed evidence |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `scripts/agent/services/db_maintenance_service.py` | 3 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/services/db_maintenance_service.py` | 3 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/services/maintenance_jobs.py` | 3 | AC-07 | `tests/agent/services/test_maintenance_jobs.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/commands/enums.py` | 3 | AC-07 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/commands/command_defs_list.py` | 3 | AC-07 | `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/commands/db_session_ops.py` | 3 | AC-07 | `tests/agent/commands/test_command_blocking_offload.py` | Derived from confirmed evidence |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `scripts/agent/commands/cmd_session.py` | 3 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `scripts/agent/commands/cmd_session.py` | 3 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (Configuration) | `tests/agent/test_config_dataclasses.py` | 4 | AC-01 | `tests/agent/test_config_dataclasses.py` | Needs confirmation |
| REQ-001 | Required Changes (Configuration) | `tests/agent/test_config_builders.py` | 4 | AC-01 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-001 | Required Changes (Configuration) | `tests/agent/_config_test_defaults.py` | 4 | AC-01 | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py` | Needs confirmation |
| REQ-002 | Required Changes (Configuration); `scripts/agent/services/config_validators.py:276-280` | `tests/agent/services/test_config_reload.py` | 4 | AC-01 | `tests/agent/services/test_config_reload.py` | Explicit in issue |
| REQ-002 | Required Changes (Configuration); `scripts/agent/services/config_validators.py:276-280` | `tests/agent/services/test_config_reload_parity.py` | 4 | AC-01 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-003 | Background (ADR-008 DD-23); Acceptance Criteria | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-004 | Adversarial Verification (2026-12-02) precedence defect; owner ruling 2026-12-02 | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-005 | Adversarial Verification (2026-12-02) undefined threshold effect; owner ruling 2026-12-02 | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-006 | Required Changes (Retention); owner ruling 2026-12-02; `scripts/agent/memory/write_ops.py:296-311` | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-007 | Adversarial Verification (2026-12-02) cascade risk; `scripts/db/schema_sql.py:168-171` | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |
| REQ-008 | Adversarial Verification (2026-12-02); Testing Expectations | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-009 | Required Changes (Retention); Adversarial Verification (2026-12-02) | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-010 | Required Changes (Configuration); Acceptance Criteria | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Explicit in issue |
| REQ-015 | Unresolved Questions; Adversarial Verification (2026-12-02); owner ruling 2026-12-02 | `tests/db/test_episodic_retention.py` | 4 | AC-02, AC-03, AC-04, AC-05, AC-10 | `tests/db/test_episodic_retention.py` | Needs confirmation |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `tests/agent/services/test_maintenance_jobs.py` | 4 | AC-07 | `tests/agent/services/test_maintenance_jobs.py` | Derived from confirmed evidence |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `tests/agent/commands/test_agent_cmd_session.py` | 4 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `tests/agent/commands/test_agent_cmd_session.py` | 4 | AC-06, AC-07 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `registry/manifests/agent_api.yaml` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `registry/manifests/agent_api.yaml` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-011 | Required Changes (Retention); owner ruling 2026-12-02 (no persisted state row) | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `docs/10_adr/adr_01_index.md` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `registry/manifests/invariant_coverage.yaml` | 5 | AC-09 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-014 | Constraints; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:285` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-09 | `tests/tools/test_check_needs_confirmation_inventory.py` | Confirmed by repository evidence |
| REQ-015 | Unresolved Questions; Adversarial Verification (2026-12-02); owner ruling 2026-12-02 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-09 | `tests/tools/test_check_needs_confirmation_inventory.py` | Needs confirmation |
| REQ-003 | Background (ADR-008 DD-23); Acceptance Criteria | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 5 | AC-02, AC-09, AC-10 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-004 | Adversarial Verification (2026-12-02) precedence defect; owner ruling 2026-12-02 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 5 | AC-02, AC-09, AC-10 | `tests/agent/memory/test_memory_docs_examples.py` | Needs confirmation |
| REQ-008 | Adversarial Verification (2026-12-02); Testing Expectations | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 5 | AC-02, AC-09, AC-10 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-015 | Unresolved Questions; Adversarial Verification (2026-12-02); owner ruling 2026-12-02 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 5 | AC-02, AC-09, AC-10 | `tests/agent/memory/test_memory_docs_examples.py` | Needs confirmation |
| REQ-001 | Required Changes (Configuration) | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 5 | AC-01, AC-08 | `uv run python tools/check_docs_consistency.py --domain agent` | Explicit in issue |
| REQ-013 | Constraints; `tests/tools/test_legacy_memory_surface_inventory.py:55-59` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 5 | AC-01, AC-08 | `uv run python tools/check_docs_consistency.py --domain agent` | Confirmed by repository evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 5 | AC-07 | `uv run python tools/check_docs_consistency.py --domain agent` | Derived from confirmed evidence |
| REQ-012 | Adversarial Verification (2026-12-02) lifecycle boundary risk; owner ruling 2026-12-02 | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 5 | AC-07 | `uv run python tools/check_docs_consistency.py --domain agent` | Derived from confirmed evidence |
| REQ-009 | Required Changes (Retention); Adversarial Verification (2026-12-02) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-04, AC-08 | `uv run python tools/check_docs_consistency.py --domain db` | Explicit in issue |
| REQ-013 | Constraints; `tests/tools/test_legacy_memory_surface_inventory.py:55-59` | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-04, AC-08 | `uv run python tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-102752 -->

# align the audit store capacity vocabulary with the shared capacity vocabulary

## Priority
Medium

## Summary
Replace the audit store's own capacity states, threshold key names, and units with the vocabulary that `scripts/shared/capacity_metrics.py` owns, so that every store reports the same severity levels and configures its capacity thresholds the same way. The owner chose this option on 2026-12-09; it closes Blockers A and B of the capacity-and-health Plan (AUDITOPS-002) and unblocks that Plan's verification and hand-off phase.

## Background
Evidence (Confirmed by repository reads, 2026-12-09):
- The AUDITOPS-002 Plan implemented its own capacity model in `scripts/audit_store/capacity.py`: states `healthy`, `degraded`, `critical`; measures `store_size`, `wal_size`, `free_disk`; free space as a percentage (`free_disk_warning_percent`, `free_disk_critical_percent`); size thresholds in MB; recovery from `critical` on a single normal sample. The seven configuration keys are in `config/audit_writer.toml` and `scripts/audit_store/writer_config.py`.
- `scripts/shared/capacity_metrics.py` owns the closed severity vocabulary (`CapacityLevel`: `ok`, `warning`, `critical`), one canonical unit per metric carried in the key suffix (`*_mb`, `*_seconds`, `*_days`), the rule that a filesystem percentage is not a metric, `classify()`, `normalize()`, `check_pair_direction()`, and `RevalidationTracker` (leaving `critical` needs two consecutive normal samples plus one integrity confirmation). EventBus follows it (`config/eventbus.toml` keys such as `retention_free_disk_warning_mb` and `retention_wal_size_critical_mb`), as do the DB layer, the Agent, and the MDQ health check.
- The AUDITOPS-002 Plan recorded the divergence as Blocker A (Phase 1, rows 1, 3, 4) and Blocker B (Phase 1, row 3: the seven key names are the procedure's choice, not an owner decision). On 2026-12-07 the owner had the batch implement the frozen Plan as written, so both stayed open and `docs/41_db/db_10_audit_store.md` states the divergence as an open owner decision. On 2026-12-09 the owner decided to adopt the shared vocabulary (option 1 of Blocker A).
- Layer contract (`.importlinter`, `audit-store-is-leaf`): `audit_store` may import `shared` and must not import `agent`, `mcp_servers`, `rag`, or `db`. `CapacityThresholds` lives in `scripts/db/config.py`, so `audit_store` cannot import it; the shared primitives are importable.
- The audit state also reaches `scripts/mcp_servers/health_response.py` (`capacity.STATE_DEGRADED` is read at line 98), which maps the audit capacity state to a capability state. The `critical` to `unavailable` mapping for the audit field was resolved on 2026-12-09 (monitoring document) and is not part of this Issue.
- The Audit Writer is deployed but not running, and `/opt/llm/db/audit.sqlite` does not exist, so no deployed store or running process depends on the current names.

## Problem
- Two capacity vocabularies coexist. An operator reads `degraded` for the audit store and `warning` for every other store, sees a free-space percentage for the audit store and megabyte values elsewhere, and finds that leaving `critical` takes one sample for the audit store and two samples plus an integrity confirmation elsewhere.
- Shared validators and registries that key on the shared vocabulary (for example `check_pair_direction` and the Agent field registry) do not cover the audit keys, so the audit thresholds get a private validation path.
- The divergence is recorded as an open owner decision in `docs/41_db/db_10_audit_store.md`, and the AUDITOPS-002 Plan cannot close its verification phase while Blockers A and B stay open.

## Reason for Change
- The owner decided on 2026-12-09 to adopt the shared vocabulary. The rename is cheapest now: the Writer has not been started in production, no `audit.sqlite` exists, and the AUDITSQL-006 cutover will deploy the audit configuration soon. After a store exists, a state or key rename needs compatibility handling.

## Implementation Intent
- Reuse the shared leaf module only: level vocabulary, unit rules, direction rule, `classify()`, and `RevalidationTracker`. Do not import from `db`.
- Map the audit measures onto the shared metrics (database size, WAL size, free disk) with their canonical unit and severity direction; free disk is a megabyte low-water gate. Rename the seven configuration keys to the shared convention and replace the percentage keys with megabyte keys.
- Replace the three audit states with the shared levels in the Writer, the socket client, the health mapping, and the documents.
- Preserve the existing behavior contract: at `critical` a new intent record is refused with the typed capacity code and a refusal changes no file; a measure that cannot be read never classifies as healthy; the capacity state is reported to the caller and to the health mapping.
- Keep the frame size, event contract, and retention, backup, query, and export behavior unchanged.

## Target Files or Areas
Likely (the exact set is re-verified when the Plan is written):
- `scripts/audit_store/capacity.py`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/socket_writer.py`, `scripts/audit_store/client.py`
- `scripts/mcp_servers/health_response.py` (reads the audit capacity state)
- `config/audit_writer.toml`
- Tests: `tests/audit_store/test_capacity.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`, `tests/audit_store/test_socket_writer.py`, `tests/integration/test_audit_capacity_roundtrip.py`, `tests/mcp_servers/test_health_response.py`
- Documents: `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

## Required Changes
- Replace `healthy`, `degraded`, and `critical` with the shared `CapacityLevel` values (`ok`, `warning`, `critical`) in the capacity module, the Writer, the socket client, and the health mapping.
- Classify each measure with the shared `classify()`, `normalize()`, and direction rule instead of the audit module's own `_level`, `_RANK`, and direction table.
- Rename the configuration keys to the shared convention (database size, WAL size, and free disk in megabytes, each with a warning and a critical key, plus the sampling interval in seconds), validate each pair with `check_pair_direction`, and replace `free_disk_warning_percent` and `free_disk_critical_percent` with megabyte keys; choose the default values (see Unresolved Questions).
- Reject the old key names by name with a message that says they were removed, the same way the AUDITSQL-006 cutover rejects removed keys, so a configuration that still carries them fails at load instead of being ignored.
- Apply the shared revalidation rule to the Writer's capacity state, subject to the owner confirmation in Unresolved Questions.
- Update `config/audit_writer.toml`, the affected tests, and the documents; remove the "open owner decision" statement from `docs/41_db/db_10_audit_store.md` and state the aligned vocabulary as current behavior.
- Record in the AUDITOPS-002 Plan's Blocker Log that Blockers A and B are resolved by this Issue (the Plan is archived; the record is the Plan's own execution log).

## Constraints
- `audit_store` MUST NOT import `agent`, `mcp_servers`, `rag`, or `db` (`.importlinter`, `audit-store-is-leaf`); `lint-imports` MUST keep passing.
- The fail-closed behavior at `critical` and the "refusal changes no file" rule are preserved.
- The Writer loads its own configuration file with a closed key set, so a renamed key is a breaking configuration change: the deployed `/opt/llm/config/audit_writer.toml` (deployed 2026-12-09, carrying the old keys) is replaced by `deploy/deploy.sh` before the Writer starts, and the Writer has not been started, so no running process is affected. Deploying is the user's decision.
- Documents are written in English, in current-specification wording only; generated blocks and reference tables are regenerated, never edited by hand.
- Production deletion or any recursive deletion needs explicit user confirmation (`AGENTS.md` Policy); none is expected.

## Acceptance Criteria
- No `healthy`, `degraded`, `STATE_HEALTHY`, `STATE_DEGRADED`, or `free_disk_*_percent` remains in `scripts/audit_store/`, `scripts/mcp_servers/health_response.py`, or `config/audit_writer.toml`.
- The audit capacity state values reported over the socket and read by the health mapping are the shared `CapacityLevel` values.
- Each audit measure is classified through the shared `classify()` with the canonical unit and direction of its shared metric; the threshold pairs are validated through `check_pair_direction`.
- A Writer configuration that carries an old key name fails to load with an error that names the key and says it was removed.
- At `critical`, a new intent record is still refused with the typed capacity code and no file changes; an unreadable measure still never classifies as `ok`.
- `lint-imports` passes with no new import from `db` into `audit_store`.
- `docs/41_db/db_10_audit_store.md` no longer states the vocabulary divergence as an open decision, and the three documents describe the aligned vocabulary.
- The AUDITOPS-002 Plan's Blocker Log records Blockers A and B as resolved.

## Testing Expectations
- Update and extend the unit tests of the capacity module, the Writer configuration (new keys, removed-key rejection, pair-direction validation), the Writer server (state transitions, the refusal at `critical`, recovery per the revalidation rule), and the socket client.
- Update the capacity round-trip integration test and the health-response tests for the new level values.
- Run the type check, `lint-imports`, bandit, the full suite with the coverage gate (`rules/toolchain.md`), `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py` for the `db`, `mcp`, and `agent` domains, and `uv run python tools/run_validation_gates.py`.
- Report the known flaky `tests/audit_store/test_maintenance_backup.py` case (fails in parallel runs, passes alone) separately; it is not part of this Issue.

## Documentation Impact
- Documents MUST be updated: the audit store document (capacity classification, thresholds ownership, the removal of the open divergence), the health reasons document (audit capacity state values), and the monitoring document (audit availability wording). Document the intent and boundaries (shared vocabulary, fail-closed rule, revalidation rule), not the key values or line numbers.

## Out of Scope
- The `critical` to `unavailable` mapping of the audit availability field (resolved 2026-12-09).
- Changes to `scripts/shared/capacity_metrics.py` (reuse only; a gap found there is a separate Issue).
- The AUDITSQL-006 legacy-audit cutover, retention, backup, restore, query, and export behavior, the event contract, IPC framing, and the maintenance socket.
- Capacity policy of the other stores, and starting or deploying the Writer.
- The flaky backup test.

## Dependencies
- Depends on, done in code: `plans/done/20261207-112511_auditops002_audit-capacity-health.md` (the capacity model and its Writer integration exist; this Issue replaces its vocabulary and closes its Blockers A and B; its Phase 4 hand-off stays Pending until this Issue and the deployment are done).
- Related, no target-file overlap: `plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md` mentions `config/audit_writer.toml` only as a reference. Order suggestion: this Issue lands before the first start of the Writer in production, because a deployed configuration with the old keys would fail to load after the rename.
- The retention-and-integrity, backup-restore-query, and Writer-process Issues are done and are not changed here.

## Unresolved Questions
- 不明 (owner decision): the free-disk threshold values in megabytes. The current values are percentages (20 and 5), and the shared convention excludes a percentage; EventBus uses 512 and 128 MB. The disk size of the production host is not known from the repository.
- 不明 (owner confirmation): whether to adopt the shared `RevalidationTracker` (two consecutive normal samples plus one integrity confirmation). Option 1 named `CapacityLevel`, `classify()`, `CapacityThresholds`, and the `*_mb` keys; it did not name revalidation. Assumption in this Issue: adopt it, because Blocker A records that the shared module owns the revalidation rule.
- 不明 (design): `CapacityThresholds` is in `scripts/db/config.py` and `audit_store` must not import `db`. Assumption in this Issue: use the shared primitives only and keep a small audit-local thresholds holder; if a shared thresholds type is wanted, it is a separate change in `shared`.
- 不明 (behavior): the shared `classify()` returns no level for a missing value, while the audit module classifies an unreadable measure as `critical`. The conservative rule (an unreadable measure is never `ok`) must be kept; the exact mapping needs confirmation when the Plan is written.
- 不明 (compatibility): whether the state strings appear in persisted data (store metadata, maintenance operation records) or in operator command output. Only the socket reply and the health mapping were found in this investigation; the rest was not checked.
- 不明: the exact set of tests and documents; the lists above come from text searches and are re-verified when the Plan is written.

## AI Implementation Instruction
- Do not import `db` from `audit_store`; reuse `shared.capacity_metrics` only.
- Keep the fail-closed behavior and the typed capacity code unchanged; do not weaken the "refusal changes no file" rule.
- Change only the files the Plan freezes; do not edit `scripts/shared/capacity_metrics.py`, the frame limits, or the event contract.
- Reject the removed key names explicitly; never accept both the old and the new names.
- Stop and report any open question above that blocks a decision instead of choosing a threshold value or the revalidation rule on your own.
- Write documents in English, current-specification wording only; regenerate generated references.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-134122
- **Related target files**: `scripts/audit_store/capacity.py`, `scripts/audit_store/writer_config.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/socket_writer.py`, `scripts/audit_store/client.py`, `scripts/mcp_servers/health_response.py`, `config/audit_writer.toml`, `tests/audit_store/test_capacity.py`, `tests/audit_store/test_writer_config.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_writer_main.py`, `tests/audit_store/test_socket_writer.py`, `tests/integration/test_audit_capacity_roundtrip.py`, `tests/mcp_servers/test_health_response.py`, `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

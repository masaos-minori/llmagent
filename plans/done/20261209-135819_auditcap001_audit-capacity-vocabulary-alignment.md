## Goal
- Make the Audit Writer's capacity policy use the vocabulary that `scripts/shared/capacity_metrics.py` owns: the severity levels `ok`, `warning`, and `critical`, the severity-direction rule, `classify()`, one canonical unit per measure (free disk in MB instead of a percentage), and the revalidation rule for leaving `critical`, while keeping the fail-closed behavior at `critical` and the layer contract that `audit_store` imports `shared` only.

## Priority
Medium

## Scope
- **In-Scope**: replace the audit capacity states with `CapacityLevel` in the capacity module, the Writer server, the socket client, and the health mapping; classify through the shared direction rule and `classify()` with an audit-local step for an unreadable measure; replace the free-disk percentage with a megabyte reading, threshold, and configuration key pair (defaults 4096 MB and 1024 MB), validate each pair, and reject the old percentage keys by name with a removal message; hold the published state in a `RevalidationTracker` (two consecutive normal samples plus an integrity input that stays true while the Writer serves); rename the reading key in the `status` reply; update the shipped configuration, the affected tests, the stand-in Writer, and three documents; hand the deployment to `skills/deploy/SKILL.md`.
- **Out-of-Scope**: the `critical` to `unavailable` rule of `audit_availability_state()` (resolved on 2026-12-09; the rule is kept); `scripts/shared/capacity_metrics.py` (reuse only); `scripts/audit_store/client.py`, `scripts/audit_store/writer_main.py`, and `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` (checked in Step 3: none names a capacity state, and the audit statement in the monitoring document stays true); feeding the result of a maintenance verification into the integrity input of the revalidation rule; moving the thresholds type into `shared`; the legacy-audit cutover, retention, backup, restore, query, and export behavior, the event contract, IPC framing, and the maintenance socket; capacity policy of the other stores; starting or deploying the Writer; the flaky backup test recorded in the Issue.
- **Dependencies**: This Plan closes Blockers A and B of the capacity-and-health Plan (AUDITOPS-002), whose code is delivered; the Blocker Log entries were written on 2026-12-09 and its Phase 4 verification and hand-off was completed on 2026-12-09 against the current code, and the deployment stays the user's decision. It has no target-file overlap with the legacy-audit cutover Plan (AUDITSQL-006), and either may land first; both should land before the Writer is first started, because a deployed configuration that carries the old keys fails to load. One open Shell Plan, shellmcp005, has generated and unexecuted procedures that edit files this Plan also changes (`scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/conftest.py`, and the MCP health reasons document). The Shell audit-writer-events Plan (shellmcp003) was implemented on 2026-12-09 (commit `e58bf05df`) and edited the audit store document and `tests/audit_store/test_writer_server.py`; those edits are already in the files and the lines this Plan cites were re-checked after the landing. By the owner decision of 2026-12-09, overlaps are resolved by merging each shared file individually when the procedures run, so this Plan has no ordering dependency on those Plans (see UNK-01).

## Background
- The capacity-and-health Plan (AUDITOPS-002) implemented a Writer-owned capacity model that diverges from the shared vocabulary. Its Blocker Log held two open items: Blocker A (states `healthy`, `degraded`, `critical`, a free-space percentage, a single-sample recovery, against the shared `ok`, `warning`, `critical`, the megabyte unit, and the two-sample revalidation rule) and Blocker B (the key names were the procedure's choice). On 2026-12-09 the owner chose to adopt the shared vocabulary and approved the recommended answers to the five open questions of the source Issue; both blockers are recorded as resolved with a pointer to the Issue.
- Evidence (Confirmed by repository reads, 2026-12-09, checked in Step 3): `scripts/audit_store/capacity.py` defines `STATE_HEALTHY`, `STATE_DEGRADED`, `STATE_CRITICAL` (lines 25 to 27), its own `HIGH_WATER`, `LOW_WATER`, and `SEVERITY_DIRECTION` (lines 38 to 43), `_RANK` (line 51), `Thresholds` with `free_disk_warning_percent` and `free_disk_critical_percent` (lines 56 to 79), `Reading.free_disk_percent` (line 87), `_level` (line 168), `classify` (line 191), `_free_percent` (line 218), and `sample` (line 229). The 12 files that read the state constants carry 58 references.
- Evidence (Confirmed, corrects the Issue): only two of the seven capacity keys change. `store_size_*_mb`, `wal_size_*_mb`, and `sampling_interval_seconds` already carry the unit suffix the shared vocabulary uses (`scripts/shared/capacity_metrics.py:43` to `:45` states the suffix convention); the percentage keys `free_disk_warning_percent` and `free_disk_critical_percent` are the only ones that diverge (`scripts/audit_store/writer_config.py:64`, `:65`, `:98`, `:99`).
- Evidence (Confirmed, corrects the Issue): the state values are not the only operator-visible vocabulary. The `status` reply carries `readings.free_disk_percent` (`scripts/audit_store/writer_server.py:343` serializes the whole `Reading`), and `scripts/audit_store/writer_main.py` `--status` prints that reply as JSON. The Issue's statement that no operator command output carries the divergent names is wrong for this probe; the Writer is not running in production, so no running consumer exists.
- Evidence (Confirmed, corrects the Issue): `scripts/audit_store/client.py` and `scripts/audit_store/writer_main.py` contain no state name; the client forwards `capacity_state() -> str | None` and the probe prints the reply unchanged, so neither is a target. `docs/41_db/db_08_active_databases.md:92` also names the three states and the divergence and is a target the Issue omitted. `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` states only that the audit field reports `critical` as `unavailable`, which stays true. The `healthy` wording in `docs/41_db/db_10_audit_store.md` at lines 155, 169, 172, and 368 describes the store's start-state classification, a different vocabulary, and is not changed.
- Evidence (Confirmed): the shared `classify()` returns no level for a missing value (`scripts/shared/capacity_metrics.py:136`), while the audit `_level` returns `critical` (`scripts/audit_store/capacity.py:168`); the shared `check_pair_direction` accepts an equal pair, while the Writer loader refuses one (`scripts/audit_store/writer_config.py:138`). The `.importlinter` contract `audit-store-is-leaf` forbids imports from `db`, where `CapacityThresholds` lives.
- The Writer is deployed but not running, and `/opt/llm/db/audit.sqlite` does not exist, so no deployed store or process depends on the current names; the deployed `/opt/llm/config/audit_writer.toml` carries the old percentage keys.

## Problem
- The audit store reports `healthy` and `degraded` where every other store reports `ok` and `warning`, configures free space as a percentage where the shared vocabulary excludes a percentage metric, and recovers from `critical` on one sample where the shared rule needs two samples plus an integrity confirmation. The shared validators and the monitoring vocabulary therefore cannot describe the audit store, and `docs/41_db/db_10_audit_store.md` states the divergence as an open owner decision.
- The AUDITOPS-002 verification and hand-off phase was completed on 2026-12-09 against the code as written, with the divergence recorded as resolved by this Plan; the deployment of the Writer would freeze the old key names into a production configuration if this Plan has not landed.

## Reason for Change
- The owner decided on 2026-12-09 to adopt the shared vocabulary. The rename is cheapest before the Writer is first started: no store file, no running process, and no persisted data carries the old names, so no compatibility handling is needed.

## Implementation Intent
- Reuse the shared leaf module only: the level vocabulary, the direction rule, `classify()`, and `RevalidationTracker`. Keep the audit-specific parts audit-local: the unreadable-measure rule, the worst-of aggregation across measures, and the thresholds holder.
- Map the three audit measures onto the shared metrics (database size, WAL size, free disk) with their canonical unit and direction; free disk becomes a megabyte low-water gate.
- Publish the state through one tracker so recovery from `critical` follows the shared rule; keep the fail-closed behavior, the typed capacity code, and the rule that a completion record is always appended.
- Reject the removed percentage keys by name with a message that says they were removed and names the replacement, so a stale configuration fails at load.

## Requirements
- `REQ-001`: The capacity module uses the shared `CapacityLevel`, the shared direction constants, and the shared `classify()` for each measure; the `STATE_*` constants, the local direction table, the local rank-and-level function, and the local state strings are removed.
- `REQ-002`: Free disk is read, configured, and classified in megabytes: the reading is `free_disk_mb`, the thresholds and keys are `free_disk_warning_mb` and `free_disk_critical_mb` with defaults 4096 MB and 1024 MB; each pair is validated through the shared `check_pair_direction` and still refused when equal; `free_disk_warning_percent` and `free_disk_critical_percent` are rejected by name with a message that says they were removed and names the replacement key.
- `REQ-003`: An unreadable measure classifies as `critical` in an audit-local step before the shared `classify()`; the worst contributing measure decides the level; the Writer publishes its state through a `RevalidationTracker`, so leaving `critical` needs two consecutive normal samples, with the integrity input true while the Writer serves.
- `REQ-004`: The `status` reply carries `capacity_state` as one of `ok`, `warning`, `critical`, or no value, and `readings.free_disk_mb` in place of `readings.free_disk_percent`; the intent gate, the socket client, and `audit_availability_state()` compare against `CapacityLevel`; the audit availability mapping keeps its meaning (`ok` to `ok`, `warning` to `degraded`, `critical` to `unavailable`, no state to `ok`).
- `REQ-005`: `audit_store` imports from `shared` only; no import from `agent`, `mcp_servers`, `rag`, or `db` is added, and `lint-imports` keeps passing.
- `REQ-006`: The tests that pin the old states, keys, defaults, and reading key are updated, and new cases cover the unreadable measure, the two-sample recovery, the removed-key rejection, and the equal-pair refusal; the stand-in Writer in `tests/conftest.py` reports the new levels.
- `REQ-007`: The audit store document, the Active Databases document, and the MCP health reasons document state the aligned vocabulary as current behavior; the open-divergence statement is removed.
- `REQ-008`: The deployment hand-off to `skills/deploy/SKILL.md` states its prerequisites (the change is committed and pushed; the deployed configuration is replaced before the Writer starts, because the old keys are rejected) and its verification.
- `REQ-009`: Existing behavior is preserved: a new intent record is refused with the typed capacity code at `critical` and no file changes, a completion record is still appended, a saturated queue keeps its own code, and the frame limits, the event contract, and the maintenance socket are unchanged.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/capacity.py` | Replace the state constants, the local direction table, `_RANK`, and `_level` with the shared levels, direction, and `classify()`; rename the free-disk reading and threshold to MB; keep the unreadable-measure rule and the worst-of aggregation local | The capacity module owns the divergent vocabulary | REQ-001, REQ-002, REQ-003, AC-1, AC-2, AC-3 | `scripts/audit_store/capacity.py:25` to `:27` (states), `:38` to `:43` (direction), `:51` (rank), `:56` to `:79` (thresholds), `:87` (reading), `:168` (`_level`), `:191` (`classify`), `:218` (`_free_percent`), `:253` (`sample`); the module is 8778 B and does not grow past the 32768 B gate (checked in Step 3) | `tests/audit_store/test_capacity.py` | Verified |
| `tests/audit_store/test_capacity.py` | Move the boundary table to `CapacityLevel` and MB; add the unreadable-measure case and the worst-of case | The tests pin the old states and the percentage reading | REQ-006, AC-3, AC-6 | `tests/audit_store/test_capacity.py:17` to `:23` (thresholds), `:28` (healthy reading), `:53` to `:64` (boundary table), `:92` to `:105`, `:169` (checked in Step 3) | itself | Verified |
| `scripts/audit_store/writer_config.py` | Replace the percentage defaults, key-set entries, field, validator, and loader lines with MB equivalents; add the removed-key rejection as a helper; call the shared `check_pair_direction` in the pair check while keeping the equal-pair refusal | The loader owns the capacity keys and rejects unknown keys | REQ-002, REQ-005, AC-2, AC-5 | `scripts/audit_store/writer_config.py:34` and `:35` (defaults), `:64` and `:65` (key set), `:98` and `:99` (fields), `:124` (`_percent`), `:138` (`_check_pair`), `:161` (`load_writer_config`, complexity C 12), `:184` to `:192`, `:208`, `:251` and `:252`; unknown keys are refused at `:173` to `:175` (checked in Step 3) | `tests/audit_store/test_writer_config.py` | Verified |
| `config/audit_writer.toml` | Replace the two percentage keys and their comments with the megabyte keys and defaults | The shipped configuration must load under the new key set | REQ-002, AC-2, AC-8 | `config/audit_writer.toml:35` to `:39` (the percentage comments and keys); the same lines are in `/opt/llm/config/audit_writer.toml`; `deploy/deploy.sh:171` already copies this file (checked in Step 3) | `tests/audit_store/test_writer_config.py` | Verified |
| `tests/audit_store/test_writer_config.py` | Replace the percentage defaults, invalid values, and swapped-pair cases with the MB keys; add the removed-key and equal-pair cases | The tests pin the old keys and ranges | REQ-002, REQ-006, AC-2, AC-6 | `tests/audit_store/test_writer_config.py:42`, `:43`, `:68`, `:71`, `:101` to `:104`, `:111`, `:127`, `:128` (checked in Step 3) | itself | Verified |
| `scripts/audit_store/writer_server.py` | Build the thresholds with the MB keys; hold a `RevalidationTracker`; publish the tracked level; compare the intent gate with `CapacityLevel.CRITICAL`; publish the state as its string value | The server owns the sampling task, the published state, and the intent gate | REQ-003, REQ-004, AC-3, AC-4 | `scripts/audit_store/writer_server.py:118` to `:127` (`thresholds_from_config`), `:184` (`_state`), `:252` to `:265` (`_sample`, classify at `:264`), `:343` (`status_snapshot`), `:470` (intent gate); the module is 25026 B and gains a few lines (checked in Step 3) | `tests/audit_store/test_writer_server.py` | Verified |
| `scripts/audit_store/socket_writer.py` | Compare the cached state with `CapacityLevel.CRITICAL` | The client-side gate reads the state name | REQ-004, AC-4 | `scripts/audit_store/socket_writer.py:24` (import), `:144` (`accepts_new_operations`) (checked in Step 3) | `tests/audit_store/test_socket_writer.py` | Verified |
| `tests/audit_store/test_writer_server.py` | Move the states and thresholds to the new vocabulary and MB; update the readings key set; add the two-sample recovery case | The tests pin the old states, thresholds, and reading key | REQ-003, REQ-004, REQ-006, AC-3, AC-4 | `tests/audit_store/test_writer_server.py:417` to `:433` (thresholds), `:468`, `:480` to `:488` (state and readings), `:574`, `:602` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_socket_writer.py` | Move the state constants to `CapacityLevel` | The tests build replies with the old constants | REQ-004, REQ-006, AC-4 | `tests/audit_store/test_socket_writer.py:246`, `:251`, `:267` to `:288` (checked in Step 3) | itself | Verified |
| `tests/conftest.py` | Compare the stand-in Writer state with `CapacityLevel.CRITICAL`; shared with the shellmcp005 procedures | The shared stand-in decides `accepts_new_operations` by the old constant | REQ-004, REQ-006, AC-4 | `tests/conftest.py:571` (import), `:573` (comparison) (checked in Step 3) | `tests/audit_store/test_client.py` | Verified |
| `tests/audit_store/test_client.py` | Move the state constants to `CapacityLevel` | The tests set and read the stand-in state with the old constants | REQ-006, AC-4 | `tests/audit_store/test_client.py:71`, `:72`, `:75`, `:76`, `:82` (checked in Step 3) | itself | Verified |
| `tests/audit_store/test_writer_main.py` | Update the fixture reply (`capacity_state`, `readings`) to the new names | The fixture mirrors the renamed fields | REQ-006, AC-4 | `tests/audit_store/test_writer_main.py:306` to `:316` (checked in Step 3) | itself | Verified |
| `scripts/mcp_servers/health_response.py` | Map the audit state through `CapacityLevel`; drop the `audit_store.capacity` import if unused; shared with the shellmcp005 procedures | `audit_availability_state()` reads the old constants | REQ-004, REQ-005, AC-4 | `scripts/mcp_servers/health_response.py:26` (import), `:98` to `:100` (the only uses of `capacity.`); `CapacityLevel` is already imported at `:28` (checked in Step 3) | `tests/mcp_servers/test_health_response.py` | Verified |
| `tests/mcp_servers/test_health_response.py` | Set the stand-in state with `CapacityLevel`; shared with the shellmcp005 procedures | The tests set the state with the old constants | REQ-004, REQ-006, AC-4 | `tests/mcp_servers/test_health_response.py:18`, `:336`, `:345`, `:364` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Set the stand-in state with `CapacityLevel`; shared with the shellmcp005 procedures | The dispatch tests refuse side effects at the old constant | REQ-004, REQ-006, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py:14`, `:1927`, `:1950` (checked in Step 3) | itself | Verified |
| `tests/integration/test_audit_capacity_roundtrip.py` | Write the MB keys into the generated Writer configuration; assert the new levels and `readings.free_disk_mb` | The round trip pins the percentage keys, the reading key, and the old states | REQ-002, REQ-004, REQ-006, AC-2, AC-4 | `tests/integration/test_audit_capacity_roundtrip.py:115`, `:116` (keys), `:201`, `:221` to `:243` (state and readings), `:246` to `:336` (checked in Step 3) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Rewrite the capacity policy section to the aligned vocabulary, MB gates, the revalidation rule, and the `status` reading; remove the open-divergence statement | The document states the divergence as an open owner decision | REQ-007, AC-7 | `docs/41_db/db_10_audit_store.md:183` to `:216` (capacity policy, re-checked after commit `e58bf05df`); the `healthy` wording at `:155`, `:169`, `:172`, `:368` is the start-state vocabulary and stays (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain db` | Verified |
| `docs/41_db/db_08_active_databases.md` | Replace the sentence that names the three states and the divergence | The row points at the divergence | REQ-007, AC-7 | `docs/41_db/db_08_active_databases.md:92` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain db` | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Name the audit store's levels in the `audit_availability` rule; shared with the shellmcp005 procedures | The rule says the store is `healthy` | REQ-007, AC-7 | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:266` to `:270` (checked in Step 3) | `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/capacity_metrics.py` | Owns `CapacityLevel`, `classify()`, `check_pair_direction()`, `direction_for()`, the metric names and units, and `RevalidationTracker`; reused, never edited | REQ-001, REQ-003 |
| `scripts/audit_store/client.py` | Forwards `capacity_state()`, which returns a string or no value; contains no state name, so it needs no change | REQ-004 |
| `scripts/audit_store/writer_main.py` | `--status` prints the `status` reply as JSON; no state name, so it needs no change | REQ-004 |
| `scripts/audit_store/ipc_protocol.py` | Owns `ok_reply` and the reply error codes the intent gate returns | REQ-009 |
| `scripts/audit_store/integrity.py` | `verify_recent` runs at startup only; the reason the integrity input stays true while serving | REQ-003 |
| `scripts/mcp_servers/dispatch.py` | Consumes `accepts_new_operations`; unchanged | REQ-009 |
| `.importlinter` | Contract `audit-store-is-leaf` forbids imports from `db`, `agent`, `mcp_servers`, `rag` | REQ-005 |
| `config/eventbus.toml` | Precedent for megabyte free-disk keys (lines 62 to 75) | REQ-002 |
| `deploy/deploy.sh` | Line 171 copies `config/audit_writer.toml` to `/opt/llm/config` before any service starts | REQ-008 |
| `deploy/setup_services.sh` | Starts the Audit Writer after `deploy.sh`; the start the hand-off verifies | REQ-008 |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | States the audit `critical` to `unavailable` exception and the shared revalidation rule; stays true | REQ-007 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n '(capacity|mod)\.STATE_(HEALTHY|DEGRADED|CRITICAL)|^STATE_(HEALTHY|DEGRADED|CRITICAL)' scripts tests` finds nothing; `scripts/audit_store/capacity.py` imports `CapacityLevel`, the direction constants, and `classify` from `shared.capacity_metrics` and defines no state strings, direction table, or level function of its own.
- `AC-2` (`REQ-002`): The loader defaults are 4096 for `free_disk_warning_mb` and 1024 for `free_disk_critical_mb`; a configuration carrying `free_disk_warning_percent` or `free_disk_critical_percent` raises `WriterConfigError` whose message names the key, says it was removed, and names the replacement; a swapped or equal pair is refused and the message names the pair; the key set holds no percentage name; `config/audit_writer.toml` loads.
- `AC-3` (`REQ-003`): An unreadable measure classifies as `critical`; after a `critical` sample one normal sample leaves the state `critical`, two consecutive normal samples return it to the level they classify to, and a non-normal sample in between resets the count; the worst measure decides the level.
- `AC-4` (`REQ-004`): The `status` reply carries `capacity_state` as `ok`, `warning`, `critical`, or no value, and a readings object with `free_disk_mb` and without `free_disk_percent`; `accepts_new_operations()` is false at `critical`; `audit_availability_state()` returns `ok`, `degraded`, `unavailable`, and `ok` for no state, for `ok`, `warning`, `critical`, and no state.
- `AC-5` (`REQ-005`): `PYTHONPATH=scripts uv run lint-imports` passes; no new import from `db`, `agent`, `mcp_servers`, or `rag` appears in `scripts/audit_store/`.
- `AC-6` (`REQ-006`): Every updated test passes; the new unreadable-measure, two-sample recovery, removed-key, and equal-pair cases pass; the full validation sequence of `rules/toolchain.md` passes, with the known flaky case reported separately.
- `AC-7` (`REQ-007`): `docs/41_db/db_10_audit_store.md` no longer states the vocabulary divergence as open and describes the aligned levels, the MB gates, and the revalidation rule without key values; `docs/41_db/db_08_active_databases.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` name the aligned levels; `uv run python tools/check_docs_consistency.py` passes for the `db` and `mcp` domains and `uv run python tools/run_validation_gates.py` passes.
- `AC-8` (`REQ-008`): The hand-off names its prerequisites and its verification; after the user deploys, `rg -n 'free_disk_(warning|critical)_percent' /opt/llm/config` finds nothing and the Writer starts and answers `--status` with the new names.
- `AC-9` (`REQ-009`): At `critical` a new intent record is refused with the typed capacity code and the file does not change, a completion record is still appended, and a saturated queue keeps its own code (the existing tests still pass); `git diff --stat` lists none of `scripts/shared/capacity_metrics.py`, `scripts/audit_store/client.py`, `scripts/audit_store/writer_main.py`, `scripts/audit_store/ipc_protocol.py`, or `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`.

## Tests
- `REQ-001`, `REQ-003`: unit cases in `tests/audit_store/test_capacity.py` for each boundary in `CapacityLevel` and MB, the unreadable measure, and the worst-of aggregation.
- `REQ-002`: loader cases in `tests/audit_store/test_writer_config.py` for the new defaults, invalid values, swapped and equal pairs, and the removed-key rejection with its message.
- `REQ-003`, `REQ-004`: server cases in `tests/audit_store/test_writer_server.py` for the published level, the two-sample recovery, the intent gate at `critical`, and the `readings` key set; client cases in `tests/audit_store/test_socket_writer.py` and `tests/audit_store/test_client.py`; health cases in `tests/mcp_servers/test_health_response.py` and `tests/mcp_servers/test_mcp_dispatch.py`.
- `REQ-004`, `REQ-009`: the capacity round trip in `tests/integration/test_audit_capacity_roundtrip.py` (marker `integration`) covers the real socket, the JSON encoding of the level, and the refusal at `critical`.
- `REQ-005`: `PYTHONPATH=scripts uv run lint-imports`.
- `REQ-007`: the documentation checkers named in the Validation plan.
- `REQ-006`: targeted runs per phase, then the full suite with `-n logical -m "not repo_scan"` and the coverage gate (`rules/toolchain.md` sections 6 and 7).

## Documentation Impact
- `docs/*.md` MUST be updated for `REQ-007`: the audit store document, the Active Databases document, and the MCP health reasons document (see `docs/00_index.md` "Document References by Task" for the DB and MCP scopes), written in English in current-specification wording, naming intent and boundaries (shared vocabulary, fail-closed rule, revalidation rule) and not key values or line numbers. The monitoring document needs no change.

## Assumptions
- Only the two free-disk keys are renamed: `store_size_*_mb`, `wal_size_*_mb`, and `sampling_interval_seconds` already follow the unit-suffix convention, and renaming `store_size_*` to the shared metric name `db_size` would change keys the Issue does not require changed. This narrows the Issue's wording ("rename the seven keys") on repository evidence. If the owner wants the `db_size` prefix, rows 1 to 6, 8, 16, and 17 gain a rename and no other row changes.
- The shared `check_pair_direction` accepts an equal pair, while the Writer loader refuses one and its tests pin the refusal of a swapped pair. The loader calls the shared check for the direction and keeps the equal-pair refusal, so no accepted configuration changes except the removed keys.
- The integrity input of the revalidation rule is true while the Writer serves, because a chain that fails the startup verification refuses to start and the sampling thread holds no store connection; the call to `RevalidationTracker.record` is the single place a later verification result would be fed (a follow-up outside this Plan).
- `_sample` runs one call at a time (once in `start()` before the sampler task exists, then in the sampler loop through `asyncio.to_thread`), so the tracker, which is not thread-safe, is never entered concurrently.
- The `status` reply publishes the level as its string value, so the encoding does not depend on how the encoder treats an enum; a `StrEnum` compares equal to the plain string the client reads from JSON, so the client comparison with `CapacityLevel.CRITICAL` holds.
- The tracker's first record sets the level directly: a Writer whose first sample is `critical` stays `critical` until two consecutive normal samples, which is the intended conservative start.
- The open Shell Plan shellmcp005 and this Plan overlap on rows 10, 13, 14, 15, and 19, and the implemented Shell audit-writer-events Plan (shellmcp003, commit `e58bf05df`) edited rows 8 and 17 before this Plan's procedures run (the cited lines were re-checked and still hold). The shellmcp005 overlap is not an ordering dependency and not a conflict: those procedures edit Shell and posture behavior and not the audit capacity text, and the owner decided on 2026-12-09 to merge each shared file individually when the procedures run, whichever lands first. The overlap checker reads only `plans/`, so it did not list the archived Plans; the shared rows are listed here instead. The legacy-audit cutover Plan shares no target file with this Plan.
- Constraints carried from the Issue: documents are English and current-specification only; generated blocks are regenerated, never edited by hand; `audit_store` does not import `db`; this Plan deletes no data and no directory tree, and any recursive deletion that turns out to be needed requires explicit user confirmation first (`AGENTS.md` Policy).
- The Blocker Log entries of the AUDITOPS-002 Plan were written on 2026-12-09 with a pointer to the source Issue; no row of this Plan changes that archived Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Execution order of this Plan relative to the open Shell Plans that share files with it: shellmcp005 (rows 10, 13, 14, 15, 19), whose procedures are generated and not executed; shellmcp003 (rows 8 and 17) landed in commit `e58bf05df` and its edits were re-checked. Resolved on 2026-12-09 (see Resolution Path) | No evidence is missing: the shared files are listed above, and which Plan's procedures run first is not known | Resolved (owner decision of 2026-12-09): there is no ordering dependency. Each shared file is merged individually when the procedures run, in whichever order they land; the procedure that runs second reads the file as it then stands and amends its row as fallout (`rules/workflow-lifecycle.md` Plan Amendment Approval Classes). No `Depends on` bullet is recorded, so `tools/compute_plan_dependency_order.py` reports no edge to those Plans | False |
| UNK-02 | Whether the free-disk values 4096 MB and 1024 MB suit the production host: they were derived from the audit store's own size gates and checked against the host observed on 2026-12-09 (256947 MB in total, 208475 MB free), and the production host is not known from the repository | The production disk size and its other writers | The values are configuration, not code: confirm before the deployment hand-off (Phase 6) and edit `config/audit_writer.toml` if the host differs | False |
| UNK-03 | Whether a maintenance verification result should refuse new intents by feeding the integrity input of the revalidation rule | The owner's wish; no verification result reaches the sampler today | Out of scope; if wanted, file a follow-up Issue that feeds the single `RevalidationTracker.record` call | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/capacity.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_capacity.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_config.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `config/audit_writer.toml` | Modify | Medium | 4 | High (100% single author) | existing cp line at deploy/deploy.sh:171; no change needed |
| `tests/audit_store/test_writer_config.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/writer_server.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/audit_store/socket_writer.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_socket_writer.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/conftest.py` | Modify | Medium | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_client.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_writer_main.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/health_response.py` | Modify | Medium | 5 | High (90% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_audit_capacity_roundtrip.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 20 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (more than three files, a changed wire reply and configuration contract). The architecture, dependency, historical, and operational analyses were run once each (Step 3). The persisted-schema check does not apply: no DDL, schema version, or migration changes, and the capacity state is not stored.

**Architecture and dependencies.** `scripts/audit_store/` and `scripts/shared/` are separate layers; `.importlinter` allows `audit_store` to import `shared` and forbids `agent`, `mcp_servers`, `rag`, and `db`. The capacity module reuses `shared.capacity_metrics` (`CapacityLevel`, the direction constants, `direction_for`, `classify`, `check_pair_direction`, `RevalidationTracker`, and the metric names), so no new import edge leaves the allowed layer; `CapacityThresholds` lives in `scripts/db/config.py` and is not importable. `scripts/mcp_servers/health_response.py` already imports `CapacityLevel` and `audit_store.capacity`; after the change it needs only the first. Blast radius measured per `rules/toolchain.md`: the old state constants appear in 12 files with 58 references and the free-disk percentage names in 10 files (scripts, tests, docs, and config together). Both exceed the rule of thumb and are recorded in Risks; the work is one release unit of four phases.

**Historical analysis (30 days).** The churn and bus factor of each target are in Affected areas.

**Operational dependency.** The Audit Writer is not running and `/opt/llm/db/audit.sqlite` does not exist (read-only checks on 2026-12-09), so no process holds a lock on the store and no persisted value carries the old names. The deployed `/opt/llm/config/audit_writer.toml` carries the old percentage keys and is replaced by `deploy/deploy.sh` before the Writer is started.

**Decisions.**
- **D1 — vocabulary.** The capacity module imports the shared level, direction, and `classify()` and keeps three audit-local parts: the measure-to-metric map (`store_size` to the database-size metric, `wal_size`, `free_disk`), the unreadable-measure step, and the worst-of aggregation with a local rank over `CapacityLevel`. Alternative considered: a shared worst-of helper — rejected, because the shared module has none and the Issue forbids changing it.
- **D2 — unreadable measure.** A missing reading classifies as `critical` before the shared `classify()` is called, because the shared function returns no level for a missing value and the monitoring side reads no level as `ok`. Alternative considered: accept the shared behavior — rejected, because an unreadable measure would then read as healthy, which the existing fail-closed rule forbids.
- **D3 — free disk in MB.** The reading becomes `free_disk_mb` (`shutil.disk_usage(...).free` divided by `BYTES_PER_MB`), the thresholds and keys become `free_disk_warning_mb` and `free_disk_critical_mb`, validated as positive integers like the other megabyte keys; defaults 4096 and 1024 per the owner decision. The `status` reply key follows the field name.
- **D4 — key set and removed keys.** `_KEYS` drops the two percentage names and gains the two megabyte names; a helper in `scripts/audit_store/writer_config.py` raises `WriterConfigError` for a removed name with a message that names the key, says it was removed, and names its replacement, and runs before the unknown-key check; the helper keeps `load_writer_config` (complexity C 12) from gaining branches. Alternative considered: reuse the shared removed-key helper planned for the legacy-audit cutover — rejected, because it does not exist yet and raises another error type than the Writer's `WriterConfigError`; the two can be unified later.
- **D5 — pair validation.** `_check_pair` calls the shared `check_pair_direction` for the metric and still refuses an equal pair, so the Writer's stricter rule and the message that names the pair (pinned by the existing tests) are preserved.
- **D6 — revalidation.** `AuditWriterServer` holds one `RevalidationTracker`; `_sample` records the classified level under one store key with the integrity input true and publishes the returned level. Alternative considered: feed the integrity input from `integrity.verify_recent` — rejected for this Plan: the sampling thread holds no store connection, so it needs a new worker request (UNK-03 and Assumptions).
- **D7 — published value.** `status_snapshot()` publishes the level as its string value or no value; the socket client keeps `capacity_state()` typed as a string or no value, and `accepts_new_operations()` compares with `CapacityLevel.CRITICAL`.
- **D8 — health mapping.** `audit_availability_state()` maps `CapacityLevel.WARNING` to `degraded` and `CapacityLevel.CRITICAL` to `unavailable`; the shared level-to-capability function in the same module maps `critical` to `degraded` for other servers and is not reused, because the audit field gates side-effecting calls.
- **D9 — documents.** `docs/41_db/db_10_audit_store.md` keeps its capacity policy section and states the aligned vocabulary, the gates' unit, and the revalidation rule without key names or values (`skills/DESIGN.md` Docs content policy); the `healthy` wording of the start-state classification is a different vocabulary and stays.

**Consumer scan (`tools/scan_change_consumers.py`, seeds `STATE_CRITICAL`, `STATE_DEGRADED`, `free_disk_percent`, `free_disk_warning_percent`; testmon stale).**
- `STATE_CRITICAL` scripts (8): target rows 1, 6, 7, 13. Tests (32): target rows 2, 8, 9, 10, 11, 14, 15, 16. `STATE_DEGRADED` scripts (5): rows 1, 13; tests (12): rows 2, 9, 11, 14. The 8 `patch-or-import` candidates import the `capacity` module for these constants: the same test rows.
- `free_disk_percent` scripts (3): row 1. Tests (15): rows 2, 8, 12, 16.
- `free_disk_warning_percent` scripts (8): rows 1, 3, 6. Tests (11): rows 2, 5, 8, 16. Docs (1): row 17. The percentage names also appear in `config/audit_writer.toml`: row 4.
- Not affected: `scripts/audit_store/client.py` (no state name), `scripts/audit_store/writer_main.py` (prints the reply unchanged), `scripts/mcp_servers/dispatch.py` (reads `accepts_new_operations` only), `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` (states only the `critical` to `unavailable` rule). The scan is text search and cannot see a mock or dynamic name; `tests/conftest.py:573` and `tests/audit_store/test_writer_main.py:306` were found by a separate search.

**Predictable fallout check.**
- Module size: `scripts/audit_store/writer_server.py` (25026 B) gains a few lines, `scripts/audit_store/capacity.py` (8778 B) shrinks, `scripts/audit_store/writer_config.py` (11711 B) stays near its size: all under the 32768 B gate, no split row.
- Skill size: no covered instruction file changes.
- Pinned counts: the readings key set is pinned by `tests/audit_store/test_writer_server.py:485` and `tests/integration/test_audit_capacity_roundtrip.py:227` (target rows 8 and 16); no other test pins the count of keys or states.
- Tool inventory: no `tools/*.py` is added or removed.
- Generated blocks: no generated reference reads the audit capacity keys; `uv run python tools/generate_reference_table.py --check` runs in Phase 5 to confirm.

## Implementation steps
Each step cites rows of `Implementation Target Files` in row order; every path is written in backticks.

1. **Phase 1: Capacity model**
   - [ ] Replace the states, direction table, rank, and level function with the shared vocabulary; rename the free-disk reading and threshold to MB (REQ-001, REQ-002, REQ-003; row 1 `scripts/audit_store/capacity.py`)
   - [ ] Move the boundary table to `CapacityLevel` and MB and add the unreadable-measure and worst-of cases (REQ-006; row 2 `tests/audit_store/test_capacity.py`)
2. **Phase 2: Configuration**
   - [ ] Replace the percentage defaults, key set, field, validator, and loader lines; add the removed-key helper; call the shared pair check (REQ-002, REQ-005; row 3 `scripts/audit_store/writer_config.py`)
   - [ ] Replace the percentage keys and comments with the megabyte keys (REQ-002; row 4 `config/audit_writer.toml`)
   - [ ] Replace the percentage cases with the MB cases and add the removed-key and equal-pair cases (REQ-002, REQ-006; row 5 `tests/audit_store/test_writer_config.py`)
3. **Phase 3: Writer server and socket client**
   - [ ] Build the MB thresholds, hold the `RevalidationTracker`, publish the tracked level, and compare the intent gate with `CapacityLevel.CRITICAL` (REQ-003, REQ-004; row 6 `scripts/audit_store/writer_server.py`)
   - [ ] Compare the cached state with `CapacityLevel.CRITICAL` (REQ-004; row 7 `scripts/audit_store/socket_writer.py`)
   - [ ] Update the server tests and add the two-sample recovery case (REQ-003, REQ-004, REQ-006; row 8 `tests/audit_store/test_writer_server.py`)
   - [ ] Update the socket client tests (REQ-004, REQ-006; row 9 `tests/audit_store/test_socket_writer.py`)
   - [ ] Update the shared stand-in Writer, merging the file individually with the open Shell Plans' procedures (REQ-004, REQ-006; row 10 `tests/conftest.py`)
   - [ ] Update the client tests (REQ-006; row 11 `tests/audit_store/test_client.py`)
   - [ ] Update the probe fixture (REQ-006; row 12 `tests/audit_store/test_writer_main.py`)
4. **Phase 4: Health mapping and end-to-end tests**
   - [ ] Map the audit state through `CapacityLevel` and drop the unused import, merging the file individually with the open Shell Plans' procedures (REQ-004, REQ-005; row 13 `scripts/mcp_servers/health_response.py`)
   - [ ] Update the health tests (REQ-004, REQ-006; row 14 `tests/mcp_servers/test_health_response.py`)
   - [ ] Update the dispatch tests (REQ-004, REQ-006; row 15 `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Update the round trip: MB keys in the generated configuration, the new levels, and `readings.free_disk_mb` (REQ-002, REQ-004, REQ-006; row 16 `tests/integration/test_audit_capacity_roundtrip.py`)
5. **Phase 5: Documentation**
   - [ ] Rewrite the capacity policy section and remove the open divergence (REQ-007; row 17 `docs/41_db/db_10_audit_store.md`)
   - [ ] Replace the sentence that names the three states and the divergence (REQ-007; row 18 `docs/41_db/db_08_active_databases.md`)
   - [ ] Name the aligned levels in the `audit_availability` rule (REQ-007; row 19 `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`)
   - [ ] Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_consistency.py --domain db` and `--domain mcp` (REQ-007)
6. **Phase 6: Deployment and verification (hand-off)**
   - [ ] Hand off to `skills/deploy/SKILL.md`. Prerequisites: the change is committed and pushed first; deploying is the user's decision (it has an approval gate); UNK-02 is resolved; `deploy/deploy.sh` replaces the deployed `/opt/llm/config/audit_writer.toml` before `deploy/setup_services.sh` starts the Writer (REQ-008; no file row)
   - [ ] After the user deploys, verify that `rg -n 'free_disk_(warning|critical)_percent' /opt/llm/config` finds nothing, that the Writer starts, and that `--status` reports `capacity_state` and `readings.free_disk_mb` (REQ-008, AC-8)
   - [ ] Confirm that `git diff --stat` lists none of the files named in AC-9 (REQ-009, AC-9)

### Release units
**Unit**: capacity-vocabulary | **Phases**: 1, 2, 3, 4 | **Reason**: removing the `STATE_*` constants and renaming the thresholds and reading fields in the capacity module breaks the Writer server, the socket client, the health mapping, the stand-in Writer, and their tests until all four phases land, so the four cannot be validated alone

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Rows 1 and 2 | Unit | `uv run pytest tests/audit_store/test_capacity.py -v` | Boundary, unreadable, and worst-of cases pass (valid at the end of the release unit) |
| Rows 3 to 5 | Unit | `uv run pytest tests/audit_store/test_writer_config.py -v` | New defaults, removed-key, and pair cases pass (valid at the end of the release unit) |
| Rows 6 to 12 | Unit | `uv run pytest tests/audit_store -n logical -q` | The Writer, client, and probe tests pass; the known flaky backup case is rerun alone |
| Rows 13 to 16 | Unit, integration | `uv run pytest tests/mcp_servers/test_health_response.py tests/mcp_servers/test_mcp_dispatch.py tests/integration/test_audit_capacity_roundtrip.py -v` | The health mapping and the real-socket round trip pass |
| All Python rows | Static | `uv run ruff format scripts/ && uv run ruff check scripts/ && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && PYTHONPATH=scripts uv run lint-imports && uv run bandit -r scripts/ -c pyproject.toml -ll` | Clean; no new bandit finding; 10 contracts kept |
| Whole change | Suite and coverage | `uv run pytest -n logical -m "not repo_scan"`, then the section 7 `diff-cover` sequence of `rules/toolchain.md` | Pass; changed-line coverage at or above 90% |
| Rows 17 to 19 | Checkers | `uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_consistency.py --domain db`; `uv run python tools/check_docs_consistency.py --domain mcp`; `uv run python tools/run_validation_gates.py` | Pass |
| Before and after search | Search | `rg -n '(capacity\|mod)\.STATE_(HEALTHY\|DEGRADED\|CRITICAL)\|free_disk_(warning_\|critical_)?percent' scripts tests docs config` | No match |

Validation baseline (Step 5, recorded before any change): `radon cc -n C` on the five Python targets lists `load_writer_config` (C, 12) in `scripts/audit_store/writer_config.py`, `AuditWriterServer._execute` (C, 14) and `AuditWriterServer._append` (C, 11) in `scripts/audit_store/writer_server.py`, and `make_health_response` (C, 11) in `scripts/mcp_servers/health_response.py`; the Plan does not raise any of them (D4 keeps `load_writer_config` at its level). `vulture scripts/ --min-confidence 80` lists no item in the targets. `bandit -r scripts/ -c pyproject.toml` reports 0 high-severity and 4 medium-severity findings at baseline, all pre-existing. The working tree equals `master` at baseline, so `diff-cover` has no changed lines to report; the 90% threshold of `rules/toolchain.md` section 7 applies to the change this Plan makes.

## Risks
- **Risk**: The renamed keys make the deployed `/opt/llm/config/audit_writer.toml` (it carries the percentage keys) fail to load, so the Writer would refuse to start → **Mitigation**: the loader message names the removed key and its replacement; `deploy/deploy.sh:171` replaces the file before `deploy/setup_services.sh` starts the Writer; Phase 6 verifies the deployed file; the Writer has never been started, so no running process is affected.
- **Risk**: Blast radius of the vocabulary change is 12 files and 58 references for the state constants and 10 files for the percentage names (measured, `rules/toolchain.md` Impact-radius check), so a missed consumer fails late → **Mitigation**: the four code phases form one release unit validated together, and the before-and-after search covers `scripts`, `tests`, `docs`, and `config`.
- **Risk**: Leaving `critical` now takes two samples (20 seconds at the default interval), so a new intent record stays refused slightly longer after the cause clears → **Mitigation**: the owner approved the shared rule; only an intent record is refused, a completion record is still appended, and the tests pin both the delay and the reset.
- **Risk**: An unreadable measure reads as `ok` if the audit-local step is skipped, because the shared `classify()` returns no level for a missing value → **Mitigation**: D2 places the step before the shared call and AC-3 pins it with a test.
- **Risk**: The `status` reply and the `--status` probe change a value set and one key (`readings.free_disk_percent` to `readings.free_disk_mb`), which a script that parses the probe would not expect → **Mitigation**: no persisted data, document, or code consumer was found (text search), the Writer is not running, and the change is stated in the audit store document.
- **Risk**: A string read from JSON must still compare equal to the level in the socket client and the health mapping → **Mitigation**: `StrEnum` members compare equal to their string value, and the real-socket round trip covers the encoding.
- **Risk**: The tracker is not thread-safe and the sampler runs on executor threads → **Mitigation**: `_sample` is entered one call at a time (Assumptions) and a test drives consecutive samples.
- **Risk**: Rows 10, 13, 14, 15, 17, and 19 are shared with the open Shell Plans, so a textual conflict is possible whichever Plan lands first → **Mitigation**: no ordering is imposed (UNK-01); each shared file is merged individually when the procedures run, and the later procedure reads the file as it then stands and amends its row as fallout.
- **Risk**: High-churn targets (`docs/41_db/db_08_active_databases.md` 20 commits, `tests/mcp_servers/test_mcp_dispatch.py` 14, `tests/conftest.py` 8, in 30 days) conflict with parallel sessions → **Mitigation**: change only the named lines, commit per phase, and re-read each file before editing.
- **Risk**: The 4096 MB and 1024 MB defaults may not suit the production host → **Mitigation**: UNK-02; the values are configuration and are checked before Phase 6.
- **Risk**: The known flaky `tests/audit_store/test_maintenance_backup.py` case fails in parallel runs and can fake a red full suite → **Mitigation**: rerun it alone before treating the suite as red and report it as pre-existing and unrelated.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Capacity model | Completed | — | 20261209-153057 | rows 1, 2; release unit capacity-vocabulary |
| 2 | Configuration | Completed | — | 20261209-153057 | rows 3 to 5; release unit capacity-vocabulary |
| 3 | Writer server and socket client | Completed | — | 20261209-153057 | rows 6 to 12; merge row 10 individually with the open Shell Plans (UNK-01); release unit capacity-vocabulary |
| 4 | Health mapping and end-to-end tests | Completed | — | 20261209-153057 | rows 13 to 16; merge rows 13, 14, 15 individually with the open Shell Plans (UNK-01); release unit capacity-vocabulary |
| 5 | Documentation | Completed | — | 20261209-153057 | rows 17 to 19; merge row 19 individually with the open Shell Plan (UNK-01); row 17 re-checked after shellmcp003 landed |
| 6 | Deployment and verification (hand-off) | Pending | — | — | no file row; UNK-02; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-144659_01_scripts_audit_store_capacity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-144659_03_scripts_audit_store_writer_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-144659_04_config_audit_writer.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-144659_05_tests_audit_store_test_writer_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-144659_06_scripts_audit_store_writer_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-144659_07_scripts_audit_store_socket_writer.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-144659_10_tests_conftest.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-144659_12_tests_audit_store_test_writer_main.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-144659_13_scripts_mcp_servers_health_response.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-144659_15_tests_mcp_servers_test_mcp_dispatch.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-144659_16_tests_integration_test_audit_capacity_roundtrip.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-144659_17_docs_41_db_db_10_audit_store.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-144659_18_docs_41_db_db_08_active_databases.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-144659_19_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-135819
- **Evidence revision**: cee63be1249d3bfb6b5c8d80a631fb0e05ef83d6
- **Related target files**: `scripts/audit_store/capacity.py`, `tests/audit_store/test_capacity.py`, `scripts/audit_store/writer_config.py`, `config/audit_writer.toml`, `tests/audit_store/test_writer_config.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/socket_writer.py`, `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_socket_writer.py`, `tests/conftest.py`, `tests/audit_store/test_client.py`, `tests/audit_store/test_writer_main.py`, `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/integration/test_audit_capacity_roundtrip.py`, `docs/41_db/db_10_audit_store.md`, `docs/41_db/db_08_active_databases.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (replace the states, classify through the shared functions); Implementation Intent | `scripts/audit_store/capacity.py` | 1 | AC-1, AC-2, AC-3 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-002 | Required Changes (keys, defaults, removed-key rejection); Unresolved Questions (free-disk values); corrected in Step 3 (only two keys change) | `scripts/audit_store/capacity.py` | 1 | AC-1, AC-2, AC-3 | `tests/audit_store/test_capacity.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (revalidation, unreadable measure); Unresolved Questions (owner decisions of 2026-12-09) | `scripts/audit_store/capacity.py` | 1 | AC-1, AC-2, AC-3 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_capacity.py` | 1 | AC-3, AC-6 | `uv run pytest tests/audit_store/test_capacity.py -v` | Explicit in issue |
| REQ-002 | Required Changes (keys, defaults, removed-key rejection); Unresolved Questions (free-disk values); corrected in Step 3 (only two keys change) | `scripts/audit_store/writer_config.py` | 2 | AC-2, AC-5 | `tests/audit_store/test_writer_config.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (audit-store-is-leaf); Background (layer contract) | `scripts/audit_store/writer_config.py` | 2 | AC-2, AC-5 | `tests/audit_store/test_writer_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (keys, defaults, removed-key rejection); Unresolved Questions (free-disk values); corrected in Step 3 (only two keys change) | `config/audit_writer.toml` | 2 | AC-2, AC-8 | `tests/audit_store/test_writer_config.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes (keys, defaults, removed-key rejection); Unresolved Questions (free-disk values); corrected in Step 3 (only two keys change) | `tests/audit_store/test_writer_config.py` | 2 | AC-2, AC-6 | `uv run pytest tests/audit_store/test_writer_config.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_writer_config.py` | 2 | AC-2, AC-6 | `uv run pytest tests/audit_store/test_writer_config.py -v` | Explicit in issue |
| REQ-003 | Required Changes (revalidation, unreadable measure); Unresolved Questions (owner decisions of 2026-12-09) | `scripts/audit_store/writer_server.py` | 3 | AC-3, AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `scripts/audit_store/writer_server.py` | 3 | AC-3, AC-4 | `tests/audit_store/test_writer_server.py` | Derived from confirmed evidence |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `scripts/audit_store/socket_writer.py` | 3 | AC-4 | `tests/audit_store/test_socket_writer.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (revalidation, unreadable measure); Unresolved Questions (owner decisions of 2026-12-09) | `tests/audit_store/test_writer_server.py` | 3 | AC-3, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -v` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/audit_store/test_writer_server.py` | 3 | AC-3, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_writer_server.py` | 3 | AC-3, AC-4 | `uv run pytest tests/audit_store/test_writer_server.py -v` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/audit_store/test_socket_writer.py` | 3 | AC-4 | `uv run pytest tests/audit_store/test_socket_writer.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_socket_writer.py` | 3 | AC-4 | `uv run pytest tests/audit_store/test_socket_writer.py -v` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/conftest.py` | 3 | AC-4 | `tests/audit_store/test_client.py` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/conftest.py` | 3 | AC-4 | `tests/audit_store/test_client.py` | Explicit in issue |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_client.py` | 3 | AC-4 | `uv run pytest tests/audit_store/test_client.py -v` | Explicit in issue |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/audit_store/test_writer_main.py` | 3 | AC-4 | `uv run pytest tests/audit_store/test_writer_main.py -v` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `scripts/mcp_servers/health_response.py` | 4 | AC-4 | `tests/mcp_servers/test_health_response.py` | Derived from confirmed evidence |
| REQ-005 | Constraints (audit-store-is-leaf); Background (layer contract) | `scripts/mcp_servers/health_response.py` | 4 | AC-4 | `tests/mcp_servers/test_health_response.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/mcp_servers/test_health_response.py` | 4 | AC-4 | `uv run pytest tests/mcp_servers/test_health_response.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/mcp_servers/test_health_response.py` | 4 | AC-4 | `uv run pytest tests/mcp_servers/test_health_response.py -v` | Explicit in issue |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/mcp_servers/test_mcp_dispatch.py` | 4 | AC-4 | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/mcp_servers/test_mcp_dispatch.py` | 4 | AC-4 | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -v` | Explicit in issue |
| REQ-002 | Required Changes (keys, defaults, removed-key rejection); Unresolved Questions (free-disk values); corrected in Step 3 (only two keys change) | `tests/integration/test_audit_capacity_roundtrip.py` | 4 | AC-2, AC-4 | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -v` | Derived from confirmed evidence |
| REQ-004 | Acceptance Criteria (socket values, health mapping); corrected in Step 3 (the readings key is wire and probe output) | `tests/integration/test_audit_capacity_roundtrip.py` | 4 | AC-2, AC-4 | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -v` | Derived from confirmed evidence |
| REQ-006 | Testing Expectations; Target Files or Areas (tests) | `tests/integration/test_audit_capacity_roundtrip.py` | 4 | AC-2, AC-4 | `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -v` | Explicit in issue |
| REQ-007 | Documentation Impact; corrected in Step 3 (the Active Databases document is a target, the monitoring document is not) | `docs/41_db/db_10_audit_store.md` | 5 | AC-7 | `uv run python tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; corrected in Step 3 (the Active Databases document is a target, the monitoring document is not) | `docs/41_db/db_08_active_databases.md` | 5 | AC-7 | `uv run python tools/check_docs_consistency.py --domain db` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; corrected in Step 3 (the Active Databases document is a target, the monitoring document is not) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 5 | AC-7 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-144659 -->

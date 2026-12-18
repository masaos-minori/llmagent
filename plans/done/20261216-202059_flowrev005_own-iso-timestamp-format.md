## Goal
- Give the `YYYY-MM-DDTHH:MM:SSZ` workflow timestamp format one owner, `shared.json_utils.format_iso_utc(value)` (aware datetime to Z string), make `now_iso()` call it, and repoint the four agent-package sites that hand-write the literal, with every produced string byte-identical.

## Priority
Medium

## Scope
- **In-Scope**: Adding `format_iso_utc()` to `scripts/shared/json_utils.py` (naive datetimes rejected) and routing `now_iso()` through it; replacing the literal in `lease_expires_from()` (`scripts/agent/workflow/attempt_ops.py`), `purge_finished_workflow_events()` (`scripts/agent/workflow/state_store.py`), the session summary `timestamp` (`scripts/agent/session_persister.py`, one line) and the diagnostics retention cutoff (`scripts/agent/diagnostic_store.py`, one statement); round-trip, equality, naive-rejection and exact-string tests in `tests/shared/test_json_utils.py`.
- **Out-of-Scope**: The two `scripts/rag/ingestion/` literals and the private `now_iso` in `scripts/eventbus/json_utils.py`; comparing parsed datetimes instead of strings in the retention cutoff; changing any stored timestamp format or the DDL defaults in `scripts/db/schema_sql.py`; consolidating `now_iso_raw()` and its callers; editing the existing tests that the Issue lists as unmodified (they are reference files).
- **Dependencies**: This item must be implemented before the flowrev002 item (merge the attempt and lease operations), which has no plan yet at the time of writing and is therefore named by id only, so that the relocated `lease_expires_from()` already uses the shared helper. It is independent of the sessrev009 item (recheck stale lazy imports) and the other session items: the `session_persister.py` line edited here is outside their target ranges. No ordering dependency on an already-created Plan exists, so there is no `Depends on` bullet.

## Background
- `scripts/shared/json_utils.py:45-51` `now_iso()` returns `datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")` and documents that it "centralizes the format so it cannot drift"; `now_iso_raw()` (54-60) does the same for `isoformat()`; `parse_iso_utc()` (line 64) is the parser. No helper formats a datetime the caller already holds. The module imports `UTC, datetime` already and is 5839 B.
- `scripts/agent/workflow/attempt_ops.py:31-38` `lease_expires_from(started_at, lease_duration_sec)` returns `expires.strftime("%Y-%m-%dT%H:%M:%SZ")` after `parse_iso_utc(started_at) + timedelta(...)`; its only production caller is `scripts/agent/workflow/idempotency_ops.py:70`. The module imports `timedelta` and `now_iso as _now`, `parse_iso_utc` from `shared.json_utils`.
- `scripts/agent/workflow/state_store.py:378-380` `purge_finished_workflow_events()` builds `cutoff` as `(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC)).strftime(` with the literal on its own continuation line (379). `datetime`, `UTC` and `timedelta` are also used at line 413 (`_classify_running_attempts`), so those imports stay.
- `scripts/agent/session_persister.py:410` (the first draft said 321): `"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())`. `time` is still used at line 97 (`time.monotonic()`), so the `time` import stays; `datetime`/`UTC` are not imported there today.
- `scripts/agent/diagnostic_store.py:105-108` computes `cutoff = (datetime.now(UTC) - timedelta(days=retention_days)).strftime(` with the literal on line 107; `UTC, datetime, timedelta` are imported at line 12 and `dumps` from `shared.json_utils` at line 19.
- `rg -nF '%Y-%m-%dT%H:%M:%SZ' scripts/agent scripts/shared` at planning time lists exactly: `scripts/agent/diagnostic_store.py:107`, `scripts/agent/workflow/attempt_ops.py:38`, `scripts/agent/workflow/state_store.py:379`, `scripts/agent/session_persister.py:410`, and the two `scripts/shared/json_utils.py` hits (the `now_iso` docstring at line 48 and its body at line 51). The `scripts/rag/ingestion/` and `scripts/eventbus/json_utils.py` sites sit outside this scope.
- Corrected understanding (Step 2, verified against current source): the Issue's Acceptance Criteria expect `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent` to return no match; that holds only after all four agent-package sites are repointed (it does not constrain `scripts/shared`). The Issue's Testing Expectations claim that changing the helper to `isoformat()` makes both the lease tests and the retention test fail is not supported: `tests/agent/workflow/test_stale_recovery_lease.py` never calls `lease_expires_from()` (it seeds `lease_expires_at` itself), and the retention tests in `tests/agent/workflow/test_state_store.py` (the class around lines 440-472) seed rows 10 and 40 days away from the cutoff, so a differently shaped cutoff would still compare correctly at day granularity. The test that does pin the shape is `tests/agent/workflow/test_workflow_state_store.py:222-238`, which parses the stamped `lease_expires_at` (it asserts the duration, not the string shape), so the exact-string pin has to be the new `tests/shared/test_json_utils.py` test. The Plan therefore pins the format in `test_json_utils.py` and treats the mutation check as applying to that test.
- Existing tests carry their own copies of the literal (`tests/agent/workflow/test_state_store.py:37,42`, `tests/agent/test_diagnostic_store.py` retention tests); they are not targets, and the Acceptance Criterion on `rg` is scoped to `scripts/agent`.
- `scripts/db/schema_sql.py` fixes the same format in DDL (`strftime('%Y-%m-%dT%H:%M:%SZ','now')`), which must stay as is. `docs/41_db/db_02_architecture_and_schema-schema-reference.md:62` and `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` describe the stored `Z` form and do not name a format owner. No doc under `docs/40_shared/` mentions `json_utils` or `now_iso` (`rg -l "json_utils|now_iso" docs` lists only the eventbus reference, the DB schema reference and the workflow-engine doc).
- `.importlinter` reports 10 kept, 0 broken at planning time; `shared-is-leaf` forbids `shared` importing `agent`, `rag`, `db` or `mcp_servers`, and `agent -> shared` is allowed.

## Problem
- `now_iso()` centralizes the format only for the "now" case. Every site that offsets a computed datetime, a lease deadline or a retention cutoff, re-spells the literal, and `session_persister.py` spells it a third way (`time.strftime` with `time.gmtime`). Two of the sites (retention cutoffs in `state_store.py` and `diagnostic_store.py`) are compared lexicographically against stored strings without a parse step, so a drift in shape would silently mis-compare against stored rows.

## Reason for Change
- The workflow package is where the format is load-bearing (lease expiry, retention cutoff), and the flowrev002 item is about to move `lease_expires_from()` between modules. Fixing format ownership first means the relocation carries the corrected helper instead of another copy.

## Implementation Intent
- Add `format_iso_utc(value: datetime) -> str` to `scripts/shared/json_utils.py`, producing `value` as `YYYY-MM-DDTHH:MM:SSZ`; `now_iso()` becomes `format_iso_utc(datetime.now(UTC))`. Repoint the four agent sites to it. Keep every produced string byte-identical, keep `schema_sql.py` and the rag and eventbus sites untouched, and write the round-trip test before the refactor.

## Requirements
- `REQ-001`: `scripts/shared/json_utils.py` provides `format_iso_utc(value: datetime) -> str` that returns the `YYYY-MM-DDTHH:MM:SSZ` string of an aware datetime (converted to UTC when it carries another offset), raises `ValueError` for a naive datetime, and imports nothing from `agent`, `rag`, `db` or `mcp_servers`; `now_iso()` returns `format_iso_utc(datetime.now(UTC))` and its output is unchanged.
- `REQ-002`: `tests/shared/test_json_utils.py` pins the helper: an exact-string test, the round trip `format_iso_utc(parse_iso_utc(x)) == x` for a stored timestamp and `parse_iso_utc(format_iso_utc(dt)) == dt` for aware UTC datetimes (second precision), equality of `now_iso()` and `format_iso_utc()` at a frozen instant, truncation of fractional seconds, a non-UTC aware input, and rejection of a naive datetime.
- `REQ-003`: `lease_expires_from()` in `scripts/agent/workflow/attempt_ops.py` returns `format_iso_utc(expires)`; its signature, docstring contract and output are unchanged.
- `REQ-004`: `purge_finished_workflow_events()` in `scripts/agent/workflow/state_store.py` computes its cutoff with `format_iso_utc(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC))`; the deleted rows and the logged cutoff are unchanged.
- `REQ-005`: `scripts/agent/session_persister.py` writes the summary `timestamp` through `format_iso_utc(datetime.now(UTC))` instead of `time.strftime(..., time.gmtime())` (line 410 only); the value keeps the same string shape.
- `REQ-006`: `scripts/agent/diagnostic_store.py` computes its retention cutoff in `_purge_old_diagnostics()` through `format_iso_utc(...)` (lines 105-108 only), with the same cutoff string as before.
- `REQ-007`: No other behavior changes: `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent` has no match, the lease and retention tests pass unmodified, and the module-size, import-contract, mypy and ruff checks stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/shared/test_json_utils.py` | Add a `TestFormatIsoUtc` class (written first) with the exact-string, round-trip, `now_iso` equality, truncation, non-UTC, and naive-rejection tests; import `format_iso_utc` next to the existing `now_iso` import | The Issue requires the round-trip test to be written before the refactor so the contract is pinned rather than described; no existing test pins the shape of a formatted computed datetime | REQ-002, AC-2, AC-6 | The file imports `now_iso`, `now_iso_raw`, `parse_iso_utc` from `shared.json_utils` (lines 15-24) and `freeze_time`; `TestNowIso` (line 383 onward) asserts the format only for the "now" case (checked in Step 3) | itself | Verified |
| `scripts/shared/json_utils.py` | Add `format_iso_utc()` with a docstring, a naive-datetime `ValueError`, and `astimezone(UTC)` conversion; make `now_iso()` call it and update its docstring; add nothing that imports a non-stdlib layer | `now_iso()` is the only formatter and cannot format a held datetime, which is why four sites re-spell the literal | REQ-001, REQ-007, AC-1, AC-2, AC-5 | `now_iso()` lines 45-51, `parse_iso_utc()` line 64, imports `UTC, datetime` already present at line 11; 5839 B, far under the 32768 B gate (checked in Step 3) | `tests/shared/test_json_utils.py` | Verified |
| `scripts/agent/workflow/attempt_ops.py` | In `lease_expires_from()` return `format_iso_utc(expires)`; import `format_iso_utc` from `shared.json_utils` alongside the existing imports | The lease deadline is derived by hand-copying the literal that `parse_iso_utc` parses | REQ-003, AC-3, AC-5 | `scripts/agent/workflow/attempt_ops.py:31-38`; sole production caller `scripts/agent/workflow/idempotency_ops.py:70` (checked in Step 3) | `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/workflow/state_store.py` | In `purge_finished_workflow_events()` compute `cutoff = format_iso_utc(datetime.now(UTC) - timedelta(seconds=_EVENT_RETENTION_SEC))`; add `format_iso_utc` to the existing `shared.json_utils` import; keep the `datetime`, `UTC`, `timedelta` imports used at line 413 | The retention comparison is lexicographic against `tasks.updated_at`, so its correctness depends on matching the written shape | REQ-004, AC-4, AC-5 | `scripts/agent/workflow/state_store.py:378-380`; imports at lines 11, 15-16 (checked in Step 3) | `tests/agent/workflow/test_state_store.py` | Verified |
| `scripts/agent/session_persister.py` | At line 410 write `format_iso_utc(datetime.now(UTC))` in place of `time.strftime(..., time.gmtime())`; add the `datetime`/`UTC` import and the `format_iso_utc` import; keep `import time` (used at line 97) | The third spelling of the same instant (`time` instead of `datetime`) is the drift `now_iso()` was written to prevent | REQ-005, AC-5 | `scripts/agent/session_persister.py:410`; `time.monotonic()` at line 97 keeps `import time` alive; no `datetime` import today (checked in Step 3) | `tests/agent/test_session_persister.py` | Verified |
| `scripts/agent/diagnostic_store.py` | In `_purge_old_diagnostics()` build `cutoff` with `format_iso_utc(datetime.now(UTC) - timedelta(days=retention_days))`; add `format_iso_utc` to the existing `shared.json_utils` import (`dumps`) | The retention cutoff is the same offset-a-datetime shape the Issue's follow-up verification found, with the literal on its own continuation line | REQ-006, AC-5 | `scripts/agent/diagnostic_store.py:105-108`; imports at lines 12 and 19 (checked in Step 3) | `tests/agent/test_diagnostic_store.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/workflow/test_stale_recovery_lease.py` | Must pass unmodified (Acceptance Criterion on lease behavior); it seeds `lease_expires_at` itself and does not call `lease_expires_from()` | REQ-003, REQ-007 |
| `tests/agent/workflow/test_state_store.py` | Retention tests (around lines 440-472) must pass unmodified; its `_iso()` helper at lines 34-42 holds a private copy of the literal | REQ-004, REQ-007 |
| `tests/agent/workflow/test_workflow_state_store.py` | `test_begin_stage_if_new_valid_positive_lease_computes_expiry` (lines 222-238) asserts the stamped lease is exactly `duration` after `started_at`, the closest existing check of `lease_expires_from()` | REQ-003 |
| `scripts/agent/workflow/idempotency_ops.py` | Sole production caller of `lease_expires_from()` (line 70); confirms the signature must not change | REQ-003 |
| `tests/agent/test_session_persister.py` | `TestPersistSessionDiagnosticsRoundTrip` (around line 299) checks that the summary keys, including `timestamp`, survive the round trip | REQ-005 |
| `tests/agent/test_diagnostic_store.py` | `TestPurgeOldDiagnostics` (around line 385) seeds a 40-day-old row and a 400-day-old row against the cutoff | REQ-006 |
| `.importlinter` | `shared-is-leaf` forbids `shared` importing `agent`, `rag`, `db` or `mcp_servers`; `agent -> shared` is allowed | REQ-001, REQ-007 |
| `scripts/eventbus/json_utils.py` | Holds the private `now_iso` that is explicitly out of scope; read only to confirm it stays untouched | REQ-007 |

## Acceptance Criteria
- `AC-1` (REQ-001): `format_iso_utc()` returns `YYYY-MM-DDTHH:MM:SSZ` for an aware datetime, raises `ValueError` for a naive one, and `scripts/shared/json_utils.py` imports no `agent`, `rag`, `db` or `mcp_servers` module (`PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken).
- `AC-2` (REQ-001, REQ-002): `now_iso()` and `format_iso_utc(datetime.now(UTC))` produce identical strings at a frozen instant, and a test asserts `format_iso_utc(parse_iso_utc(x)) == x` for a stored timestamp and `parse_iso_utc(format_iso_utc(dt)) == dt` for aware UTC datetimes.
- `AC-3` (REQ-003): `lease_expires_from("2026-10-20T10:22:49Z", 300)` still returns `"2026-10-20T10:27:49Z"`, and `tests/agent/workflow/test_stale_recovery_lease.py` passes unmodified.
- `AC-4` (REQ-004): the retention tests in `tests/agent/workflow/test_state_store.py` pass unmodified and delete the same rows; the logged cutoff keeps the Z shape.
- `AC-5` (REQ-003, REQ-004, REQ-005, REQ-006, REQ-007): `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent` returns no match (the single-line pattern in the Issue's first draft could not see the continuation-line literals), and `uv run python tools/check_module_size.py` and `PYTHONPATH=scripts uv run lint-imports` stay green.
- `AC-6` (REQ-002): mutation check: changing the helper's body to `value.isoformat()` makes the new exact-string test fail; restore it afterward.

## Tests
- REQ-002: add `TestFormatIsoUtc` to `tests/shared/test_json_utils.py`: exact string for a fixed aware UTC datetime; `format_iso_utc(parse_iso_utc("2026-10-20T10:22:49Z")) == "2026-10-20T10:22:49Z"`; `parse_iso_utc(format_iso_utc(dt)) == dt` for an aware UTC datetime with zero microseconds; `now_iso() == format_iso_utc(datetime.now(UTC))` under `freeze_time`; microseconds dropped, not rounded; a `+09:00` aware datetime converted to the UTC instant; a naive datetime raises `ValueError`. Write these first, while the helper does not exist (they fail on the missing name), then add the helper.
- REQ-003, REQ-004, REQ-005, REQ-006: existing tests act as the regression net (`test_stale_recovery_lease.py`, `test_workflow_state_store.py`, `test_state_store.py`, `test_session_persister.py`, `test_diagnostic_store.py`); none is edited. The byte-identical output is established by the exact-string test plus `rg` evidence that each site only swaps the formatting call.
- Run order from the Issue: `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_state_store.py` and `uv run pytest tests/shared/test_json_utils.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`; then `uv run mypy scripts/shared scripts/agent/workflow scripts/agent/session_persister.py scripts/agent/diagnostic_store.py` and `uv run ruff check` on the same paths.
- REQ-007: run `uv run python tools/run_validation_gates.py` after `git add -N` of any new file.

## Documentation Impact
N/A: `docs/40_shared/` does not list the `shared/json_utils` helper set (`rg -l "json_utils|now_iso" docs` finds no file there), and `docs/41_db/db_02_architecture_and_schema-schema-reference.md` and `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` describe the `Z` form as the stored form without naming a format owner (REQ-001). Re-check with `rg -n "now_iso|lease_expires_from" docs` at implementation time; add `format_iso_utc()` only if a doc under `docs/40_shared/` lists `now_iso()` by then.

## Assumptions
- A-1: Owner decisions: the Issue records none. Defaults from its Implementation Intent apply: one formatter `format_iso_utc(value: datetime) -> str`, `now_iso()` routed through it, four agent sites repointed, the rag and eventbus sites untouched. Falsifiable: an owner statement that EventBus must import the shared helper would add a row for `scripts/eventbus/json_utils.py` (a later Issue, not this Plan).
- A-2: The helper rejects naive datetimes with `ValueError` (the Issue says "raise") and converts any other aware datetime to UTC with `astimezone(UTC)` before formatting, so a `+09:00` input is never printed as if it were UTC. Falsifiable: the Issue's wording "aware datetime" could instead mean "aware UTC only"; that would reject non-UTC offsets instead and only change the one non-UTC test in REQ-002.
- A-3: Unresolved Question 2 (whether the `session_persister.py` `timestamp` spelling is required by its reader) is resolved by output equality: `datetime.now(UTC).strftime(...)` and `time.strftime(..., time.gmtime())` both truncate to whole seconds and print the same string for the same instant, so no reader sees a change. Falsifiable: a reader that depends on `time.gmtime()` itself (for example a test that patches `time.gmtime` for the summary) would show up in `tests/agent/test_session_persister.py`; `rg -n "gmtime" tests scripts` at implementation time confirms none does before the change.
- A-4: Path B. Six target rows (more than 3) and a new public symbol in `scripts/shared/json_utils.py`. Falsifiable: a reduction to three rows or fewer, with no new public name, would make it Path A.
- A-5: The Issue's mutation claim that the lease and retention tests fail under an `isoformat()` helper is not relied on (see Background): those tests do not pin the string shape, so AC-6 applies to the new exact-string test only. Falsifiable: running the mutation at implementation time and finding that an existing lease or retention test also fails would only add evidence.
- A-6: Overlap judgment (Step 8b): see the finalize report at the end of this cycle; the sibling Plans created earlier in this batch (flowrev015, flowrev016, flowrev009, flowrev007, flowrev011) list none of the six files of this Plan (checked by reading their target tables), so no overlap is expected. Falsifiable: a later Frozen Plan listing `scripts/agent/workflow/attempt_ops.py` (the flowrev002 item will) is judged by sequencing: this Plan goes first.
- A-7: The `now_iso()` change must not alter the many callers that patch or freeze it: `freeze_time` operates on `datetime.now`, which `format_iso_utc(datetime.now(UTC))` still calls. Falsifiable: a test that patches `shared.json_utils.datetime` itself would break; `rg -n "json_utils.datetime" tests` at implementation time confirms none does.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `scripts/eventbus/json_utils.py` duplicating `now_iso()` is deliberate isolation or drift (Issue Unresolved Question 1) | No doc states whether EventBus is meant to be self-contained; `.importlinter` allows `eventbus -> shared` | Out of scope here (Issue Constraints); the eventbus domain batch decides, so this Plan changes no row for it | False |
| UNK-02 | Whether the `timestamp` spelling in `session_persister.py` is required by its artifact reader (Issue Unresolved Question 2) | Value-format compatibility was not verified by the Issue; `tools/check_contract_drift.py` maps writer keys to reader key sets only | Resolved by default A-3 (identical output string); confirm with `rg -n "gmtime" tests scripts` and `uv run python tools/check_contract_drift.py` at implementation time | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/shared/test_json_utils.py` | Modify | Low: tests only | 0 | High (80% single author) | None (tests are not deployed) |
| `scripts/shared/json_utils.py` | Modify | Medium: one added function and `now_iso()` is imported widely; output is unchanged | 0 | High (85% single author) | Deploys to `/opt/llm/scripts/shared/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `scripts/agent/workflow/attempt_ops.py` | Modify | Low: one return expression; one production caller | 0 | High (100% single author) | Deploys to `/opt/llm/scripts/agent/workflow/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `scripts/agent/workflow/state_store.py` | Modify | Low: one expression in a startup-only purge | 6 | High (98% single author) | Deploys to `/opt/llm/scripts/agent/workflow/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `scripts/agent/session_persister.py` | Modify | Low: one dictionary value on the session summary | 7 | High (100% single author) | Deploys to `/opt/llm/scripts/agent/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |
| `scripts/agent/diagnostic_store.py` | Modify | Low: one expression in the retention purge | 3 | High (95% single author) | Deploys to `/opt/llm/scripts/agent/`; the agent service picks it up on restart (hand-off to `skills/deploy/SKILL.md`) |

## Design
- Alternatives: (1) add `format_iso_utc()` and route every site through it (chosen; it is the Issue's Implementation Intent); (2) leave the literals and add a shared constant for the format (rejected, it still lets each site spell the `strftime` call and does not repair the `time.gmtime` variant); (3) make the retention cutoffs compare parsed datetimes (a different change, listed out of scope). The helper keeps second precision, so `parse_iso_utc(format_iso_utc(dt)) == dt` holds for datetimes with no microseconds, which is the contract the lease and retention sites need.
- Phase order keeps each phase green: the test row comes first, the helper second (additive; `now_iso()` is rerouted in the same row, with output unchanged), then each agent site is repointed one file at a time. No phase breaks another, so no release unit is needed.
- Consumer scan (`tools/scan_change_consumers.py --seed now_iso` and `--seed lease_expires_from`): the change adds a function and keeps `now_iso()` and `lease_expires_from()` signatures and outputs, so existing consumers (the `_now` aliases in `attempt_ops.py` and `state_store.py`, `scripts/agent/workflow/idempotency_ops.py`) are `not affected: signature and output unchanged`; the four literal sites are target rows; the test copies of the literal in `tests/agent/workflow/test_state_store.py` and `tests/agent/test_diagnostic_store.py` are `not affected: they build seed data and are outside the scripts/agent rg criterion`.
- Predictable fallout check: module size not affected (`scripts/shared/json_utils.py` 5839 B, `scripts/agent/workflow/state_store.py` 19095 B, `scripts/agent/session_persister.py` 18873 B, `scripts/agent/diagnostic_store.py` 11932 B, `scripts/agent/workflow/attempt_ops.py` 2081 B, all under the 32768 B gate); skill size, pinned counts, tool inventory and generated blocks not affected (no skill, tool or manifest edit); the `format_iso_utc` name is new public surface in `shared.json_utils`, which `tools/generate_reference_table.py --check` must be run against at implementation time in case a manifest lists the module's functions.
- Architecture: `shared` stays a leaf; `agent -> shared` is the existing allowed direction, and each of the four agent modules already imports from `shared.json_utils` except `session_persister.py`, which gains one import in the same direction.
- Validation baseline (Step 5, Path B, Python targets under `scripts/`): `radon cc` reports grade A for `lease_expires_from` (complexity 1) and the touched `attempt_ops.py` functions; `vulture --min-confidence 80` over the five source files reports one 100%-confidence item, an unused variable `msg` at `scripts/agent/session_persister.py:62` (pre-existing, untouched); `bandit` over the five files reports no issues. diff-cover baseline (`rules/toolchain.md` section 7): the changed production lines (one new function and four expression swaps) are covered by the new tests plus the existing lease, retention, persister and diagnostics tests; the 90% threshold on changed lines applies.

## Implementation steps
1. **Phase 1: Pin the format contract in tests**
   - [ ] Write `TestFormatIsoUtc` in `tests/shared/test_json_utils.py` before any refactor and run it to see it fail on the missing helper (REQ-002, AC-2, AC-6).
2. **Phase 2: Shared helper**
   - [ ] Add `format_iso_utc()` to `scripts/shared/json_utils.py` and route `now_iso()` through it; run `uv run pytest tests/shared/test_json_utils.py` and the `isoformat()` mutation check (REQ-001, AC-1, AC-2, AC-6).
3. **Phase 3: Workflow package sites**
   - [ ] Repoint `lease_expires_from()` in `scripts/agent/workflow/attempt_ops.py` (REQ-003, AC-3).
   - [ ] Repoint the retention cutoff in `scripts/agent/workflow/state_store.py` (REQ-004, AC-4).
   - [ ] Run `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_state_store.py` and `uv run pytest tests/agent/workflow` (REQ-003, REQ-004, AC-3, AC-4).
4. **Phase 4: Persistence and diagnostics sites**
   - [ ] Repoint the summary `timestamp` in `scripts/agent/session_persister.py` (REQ-005, AC-5).
   - [ ] Repoint the retention cutoff in `scripts/agent/diagnostic_store.py` (REQ-006, AC-5).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/agent`, `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy` and `uv run ruff check` on the touched `scripts/` paths, `uv run python tools/generate_reference_table.py --check`, and `uv run python tools/run_validation_gates.py` (REQ-007, AC-5; covers `scripts/shared/json_utils.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/session_persister.py`, `scripts/agent/diagnostic_store.py`).
   - [ ] Deployment: `scripts/` changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). No `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/shared/test_json_utils.py` and `scripts/shared/json_utils.py` | Unit: helper contract, round trip, equality with `now_iso()`, naive rejection | `uv run pytest tests/shared/test_json_utils.py`, `uv run mypy scripts/shared`, `uv run ruff check scripts/shared` | Pass; the `isoformat()` mutation fails the exact-string test |
| `scripts/agent/workflow/attempt_ops.py` | Unit: existing lease tests unmodified | `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_state_store.py` | Pass unmodified |
| `scripts/agent/workflow/state_store.py` | Unit: existing retention tests unmodified | `uv run pytest tests/agent/workflow/test_state_store.py`, `uv run pytest tests/agent/workflow`, `uv run mypy scripts/agent/workflow` | Pass unmodified; same rows deleted |
| `scripts/agent/session_persister.py` and `scripts/agent/diagnostic_store.py` | Unit: existing persister and diagnostics tests | `uv run pytest tests/agent/test_session_persister.py tests/agent/test_diagnostic_store.py`, `uv run pytest tests/agent` | Pass unmodified |
| Whole change | Text search, size and import gates | `rg -F '%Y-%m-%dT%H:%M:%SZ' scripts/agent`; `uv run python tools/check_module_size.py`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/run_validation_gates.py` | No match; gates pass; 10 kept, 0 broken |

## Risks
- **Risk**: A site's output changes by one character (for example a missing `Z` or a rounded second), mis-comparing a retention cutoff against stored rows → **Mitigation**: the exact-string test in `tests/shared/test_json_utils.py` pins the shape; each repointed site swaps only the formatting call; the existing retention and lease tests run unmodified.
- **Risk**: The mutation check cannot be seen failing in the lease or retention tests (the Issue assumed it would) → **Mitigation**: AC-6 is stated against the new exact-string test, which does fail under `isoformat()`; the Background records why the existing tests do not (assumption A-5).
- **Risk**: `astimezone(UTC)` or the naive check changes `now_iso()` for a caller that freezes time with a naive clock → **Mitigation**: `datetime.now(UTC)` is always aware, and `freeze_time` patches the clock source, not the awareness; the existing `TestNowIso` class runs unmodified (assumption A-7).
- **Risk**: Adding the `datetime` import to `scripts/agent/session_persister.py` collides with the sessrev009 stale lazy import item or other session items on the same import block → **Mitigation**: those items edit other ranges (Issue Dependencies); `rg` for the import block immediately before editing and re-locate by symbol, not line number.
- **Risk**: The flowrev002 item moves `lease_expires_from()` before this one lands and reintroduces the literal → **Mitigation**: this Plan is sequenced before it (Scope Dependencies); `tools/finalize_plan.py --stage post-freeze` reports target overlaps once the flowrev002 Plan is frozen.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the format-pinning tests first (`tests/shared/test_json_utils.py`) | Completed | 20261218-122432 | 20261218-122432 | Tests written first, red at collection, green after the helper. |
| 2 | Add `format_iso_utc()` and route `now_iso()` through it (`scripts/shared/json_utils.py`) | Completed | 20261218-122432 | 20261218-122432 | Helper added, now_iso() routed; AC-6 mutation check observed failing then restored. |
| 3 | Repoint the lease deadline and the event retention cutoff (`scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py`) | Completed | 20261218-122432 | 20261218-122432 | Both workflow sites repointed; tests pass unmodified. |
| 4 | Repoint the summary timestamp and the diagnostics retention cutoff (`scripts/agent/session_persister.py`, `scripts/agent/diagnostic_store.py`) | Completed | 20261218-122432 | 20261218-122432 | Session summary timestamp and diagnostics cutoff repointed. |
| 5 | Verify (pytest order, rg, size and import gates, mypy, ruff, reference check) and hand off deployment of the changed `scripts/` files | In Progress | 20261218-122432 | — | Verification complete: rg clean under scripts/agent, module size, lint-imports 10 kept/0 broken, mypy, ruff, reference-table check and the full validation gates all pass. Deployment hand-off is an approval gate and is not executed; awaiting owner decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191618_02_scripts_shared_json_utils.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261217-191618_03_scripts_agent_workflow_attempt_ops.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261217-191618_04_scripts_agent_workflow_state_store.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261217-191618_05_scripts_agent_session_persister.py.md | 4,5 | Procedure | Completed | — | — |
| implementations/20261217-191618_06_scripts_agent_diagnostic_store.py.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135105_flowrev005_own-iso-timestamp-format.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-202059
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `tests/shared/test_json_utils.py`, `scripts/shared/json_utils.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/session_persister.py`, `scripts/agent/diagnostic_store.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes (round-trip test) and Testing Expectations (test first) | `tests/shared/test_json_utils.py` | 1 | AC-2, AC-6 | `tests/shared/test_json_utils.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent (`format_iso_utc`, `now_iso` routed) and Constraints (reject naive, shared-is-leaf) | `scripts/shared/json_utils.py` | 2, 5 | AC-1, AC-2 | `tests/shared/test_json_utils.py` | Explicit in issue |
| REQ-003 | Issue Background (`attempt_ops.py:31-38`) and Required Changes | `scripts/agent/workflow/attempt_ops.py` | 3, 5 | AC-3, AC-5 | `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-004 | Issue Background (`state_store.py:378-380`) and Required Changes | `scripts/agent/workflow/state_store.py` | 3, 5 | AC-4, AC-5 | `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-005 | Issue Background (`session_persister.py:410`, corrected from 321) and Required Changes | `scripts/agent/session_persister.py` | 4, 5 | AC-5 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-006 | Issue Background (`diagnostic_store.py:105-108`) and Required Changes | `scripts/agent/diagnostic_store.py` | 4, 5 | AC-5 | `tests/agent/test_diagnostic_store.py` | Confirmed by repository evidence |
| REQ-007 | Issue Acceptance Criteria (`rg`, size and import gates) and Constraints (output unchanged) | `scripts/shared/json_utils.py` | 2, 5 | AC-1, AC-2, AC-5 | `tests/shared/test_json_utils.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191618 -->

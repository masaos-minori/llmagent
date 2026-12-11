# Strict EventBus configuration validation

## Goal
- Reject malformed EventBus configuration without coercion — `bool` in numeric fields, NaN/Infinity in numeric settings, and malformed nested consumer authorization mappings — at both the TOML load path and direct `EventBusConfig` construction, while preserving every currently valid setting, environment token references, cross-field constraints, and deny-all behavior.

## Priority
High

## Scope
- **In-Scope**: add strict numeric type and finiteness validation to `scripts/eventbus/config.py` (loader type loop plus `EventBusConfig.__post_init__`), add parameterized negative and positive tests plus the missing consumer-authorization negative tests in `tests/eventbus/test_eventbus_config.py`, and state the new startup guarantees on the configuration page.
- **Out-of-Scope**: retention, DLQ, and authorization-policy changes; new configuration keys; changes to the TOML schema of shipped configs; admin-endpoint TTL validation (already endpoint-side).
- **Dependencies**: No upstream dependency; independent of evbc001 and evbc002. Blocks the EventBus documentation reconciliation issue (evbc005) only for configuration-page wording, so evbc005 must be planned after this Plan lands.

## Background
- The loader validates each known key with `isinstance(value, expected_type)` against `_CONFIG_KEY_TYPES` (`scripts/eventbus/config.py:308-345`, loop at `:394-399`). A Python `bool` is an `int` subtype, so `max_retry = true` passes the `int` check; the `EventBusConfig(...)` construction then applies `int(...)`/`float(...)` conversions (`:421-455`) that coerce `True` to `1` before `__post_init__` runs, and `max_retry=1` passes the range check (`:122-123`) — the invalid value is accepted as a seemingly valid one (confirmed this cycle).
- `rg` over `scripts/eventbus/config.py` finds no `isfinite` check; the Issue's claim is confirmed. NaN passes every existing range comparison because `nan < 1`, `nan <= 0`, and similar are all False, and Infinity passes `> 0` / `>= 1.0` checks. Affected keys are the float-typed ones (`sse_heartbeat_interval`, `sse_idle_timeout`, `publish_rate`, `authz_sweep_interval_seconds`, `retention_interval_seconds`, `retention_purge_lag_warning_seconds`, `retention_purge_lag_critical_seconds`); TOML parses `nan`/`inf` as floats. A float NaN supplied by direct dataclass construction also slips past the `>= 1`-style int-field checks for the same reason.
- Nested `consumer_authorization` validation already exists in `__post_init__` (`:186-198`: key must be `str`, value must be `list`, elements must be `str`). `tests/eventbus/test_eventbus_config.py` contains only positive mapping tests (`:697`, `:714`); no negative shape test exists. The review's "needs explicit negative tests" claim is confirmed as a test gap, not a validation-code gap (Issue Unresolved Question resolved).
- Test-safety scan: `rg` over `tests/` and `scripts/` finds no direct `EventBusConfig(...)` construction that passes `True`/`False` to a numeric field and no `nan`/`inf` literal in any EventBus test or in `config/eventbus.toml` — the stricter rules break no existing valid construction.
- `docs/24_eventbus/eventbus_07_configuration-and-operations.md:52` defers the full validation-rule enumeration to the configuration definition and lists only selected operational constraints; the new numeric-type and finiteness guarantees are not stated there.

## Problem
Invalid numeric input (a boolean, NaN, or Infinity) is currently accepted through the loader or through direct construction and then influences runtime policy (retry counts, heartbeat/idle timing, publish rate, sweep interval, retention thresholds) instead of failing at startup; malformed nested authorization mappings have no regression tests pinning their rejection.

## Reason for Change
Startup must reject invalid settings before they influence runtime policy. The gap is a fail-open validation hole in a security-relevant startup gate and is independent of the other EventBus issues.

## Implementation Intent
Validate actual types and finiteness before any conversion: reject `bool` for every int- or float-typed key at both the loader type loop (before the `int(...)`/`float(...)` wrapping can coerce it) and in `EventBusConfig.__post_init__` (which direct construction bypasses the loader past), reject non-finite numbers for every numeric field in `__post_init__` before range checks run, and keep the existing nested-mapping rejection as-is while adding the missing negative tests. All errors stay field-specific and value-safe (type names or numeric reprs only, never token material).

## Requirements
- `REQ-001`: In `scripts/eventbus/config.py`, reject `bool` supplied to any int- or float-typed configuration key in both paths: the loader type loop raises before conversion with the existing message shape (`eventbus config key '<key>' has type bool, expected int.`), and `__post_init__` rejects `bool` for every numeric field on direct construction with a field-specific message.
- `REQ-002`: In `scripts/eventbus/config.py`, reject NaN and Infinity for every numeric field in `__post_init__` using `math.isfinite`, before the existing range and cross-field checks, with a field-specific message (`<field> must be finite, got nan`). The loader path then also fails for TOML `nan`/`inf` values.
- `REQ-003`: Keep the existing nested `consumer_authorization` rejection in `__post_init__` (`:186-198`) unchanged in behavior and pin it with negative tests through both paths: TOML values that are a string, an integer, a table, or a list containing a non-string element, and direct construction with a non-string key (reachable only directly, since TOML keys are strings).
- `REQ-004`: Add parameterized negative tests and positive tests to `tests/eventbus/test_eventbus_config.py`: every negative case names its field in the error; positive cases keep boundary-valid values (`port=1024`/`65535`, `sse_heartbeat_interval=1.0`), environment token references, cross-field constraints, and an empty `consumer_authorization` mapping resolving to deny-all (existing tests at `:697`, `:714` unchanged).
- `REQ-005`: State the new guarantees in one concise operational bullet in `docs/24_eventbus/eventbus_07_configuration-and-operations.md`: startup rejects `bool` in numeric settings, NaN or Infinity in any numeric setting, and malformed `consumer_authorization` shapes, naming the offending field; valid configurations and environment token references are unaffected.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Strict validation implementation | Add the bool guard to the loader type loop (`:394-399`) and the bool + `math.isfinite` guards to `__post_init__` (`:119+`) ahead of range checks | REQ-001, REQ-002 / AC-1, AC-2 | Type loop at lines 394-399 with `isinstance` only; `int(...)`/`float(...)` wrapping at lines 421-455; no `isfinite` anywhere (checked in Step 2) | `tests/eventbus/test_eventbus_config.py` | Verified |
| `tests/eventbus/test_eventbus_config.py` | Regression tests | Add parameterized negative tests (bool, nan, inf, malformed mappings, direct construction) and positive boundary/token/deny-all tests | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1..AC-4 | No bool/NaN/Inf negative test exists (`rg` over the file); mapping tests at lines 697 and 714 are positive-only (checked in Step 2) | self | Verified |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Documentation of guarantees | Add one operational bullet on startup strict numeric and mapping validation | REQ-005 / AC-5 | Line 52 defers validation enumeration; new guarantees not stated (checked in Step 2) | `tools/check_docs_consistency.py --domain eventbus` | Verified |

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
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/app.py` | Startup call sites prove `load_config()` failure aborts service start (AC-1 "before service startup") | REQ-001, REQ-002 |
| `tests/eventbus/eventbus_helpers.py` | Shared fixture helpers the new tests reuse for TOML fixtures and direct constructions | REQ-004 |
| `tests/eventbus/test_admin_topics_authorization.py` | Endpoint-side TTL/authorization coverage that must stay untouched and must not be duplicated by config-side tests | REQ-003, REQ-004 |
| `config/eventbus.toml` | The shipped valid configuration the finiteness/type rules must keep loading unchanged | REQ-004 |
| `docs/10_adr/adr_02_06_006_eventbus-broker-topology-and-scaling.md` | Approved loopback-only host constraint and startup validation context the wording must not contradict | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): Every `bool`, NaN, or Infinity supplied to a numeric key — TOML path or direct construction — fails with a field-specific `ValueError` before any service startup, and no coerced value ever reaches an `EventBusConfig` instance.
- `AC-2` (REQ-003): Every malformed `consumer_authorization` shape tested (string value, integer value, table value, non-string element, non-string key by direct construction) fails with its existing field-specific message.
- `AC-3` (REQ-004): All previously valid configurations still load: boundary-valid numerics, `"${ENV:VAR}"` token references, cross-field constraint pairs, and the empty-mapping deny-all rule; the existing test file's passing tests are not weakened.
- `AC-4` (REQ-001, REQ-002, REQ-003): No error message contains token material or any configured secret value; messages carry key names, type names, and numeric reprs only.
- `AC-5` (REQ-005): The configuration page states the guarantees and matches the implementation.

## Tests
- `tests/eventbus/test_eventbus_config.py` (parameterized, loader path): TOML fixtures setting `max_retry = true`, `subscriber_count = false`, `publish_rate = nan`, `sse_heartbeat_interval = inf`, `authz_sweep_interval_seconds = nan`, `retention_interval_seconds = inf`, `retention_purge_lag_critical_seconds = nan` — each asserts `pytest.raises(ValueError, match="<key>")` with `type bool, expected int` or `must be finite` wording.
- `tests/eventbus/test_eventbus_config.py` (parameterized, direct construction): `EventBusConfig(port=True, ...)`, `max_retry=False`, `publish_rate=float("nan")`, `sse_idle_timeout=float("inf")`, `replay_batch_size=float("nan")` (int field fed a NaN directly) — each asserts the field-named `ValueError`.
- `tests/eventbus/test_eventbus_config.py` (mappings): TOML `consumer_authorization = { "svc-a" = "orders/*" }`, `{ "svc-a" = 7 }`, `{ "svc-a" = { nested = ["x"] } }`, `{ "svc-a" = ["ok", 3] }`, and direct construction `{1: ["orders/*"]}` — assert the existing `:186-198` messages; plus a positive test that `consumer_authorization = {}` loads and resolves to deny-all through the existing generation path.
- `tests/eventbus/test_eventbus_config.py` (positives): boundary values (`port=1024`, `port=65535`, `sse_heartbeat_interval=1.0`, `max_retry=1`) load; an `"${ENV:TEST_TOKEN}"` reference still resolves.
- Suite gates: `uv run pytest tests/eventbus -q`; `uv run mypy scripts/eventbus/config.py tests/eventbus/test_eventbus_config.py`; `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) including `tools/check_docs_consistency.py --domain eventbus`.

## Documentation Impact
The `docs/00_index.md` "Document References by Task" mapping for EventBus configuration work points to the eventbus documentation domain row, whose named page `docs/24_eventbus/eventbus_07_configuration-and-operations.md` is already in the frozen table; REQ-005 adds one bullet there. No ADR text changes (the strictness closes a validation hole without touching any approved decision), and no exported symbol changes, so the generated reference and manifest are untouched.

## Assumptions
- Rejecting `bool` for numeric fields is the intended reading of "without coercion": `retention_enabled` (a genuine bool field) keeps accepting only `True`/`False`, and numeric fields never accept them. The Issue's Required Changes state this directly, so no owner approval is pending.
- Placing the finiteness check in `__post_init__` (not only the loader) is required by the Issue's "including defaults and direct dataclass construction" inventory item; `int()`/`float()` wrapping of already-validated values stays as-is to keep the diff minimal.
- The consumer-authorization validation code needs no change; only tests are missing (resolved Unresolved Question).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the new guarantees enumerated more fully on the configuration page (e.g. per-key table) rather than one concise bullet | Maintainer preference | The Issue's Documentation Impact says "Document only the validation guarantees ... if they are not already stated"; a single bullet is the recommended minimum and is easy to extend | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/config.py` | Modify | Medium | 3 | High (97% single author) | rsync (deployed startup gate; invalid deployed values would newly fail restart) |
| `tests/eventbus/test_eventbus_config.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- **Two-layer strictness**: (1) loader type loop — extend the loop body at `:394-399` so that when `expected_type` is `int` or `float` and `isinstance(value, bool)`, it raises with the existing `has type bool, expected int/float` message. This must happen before the `EventBusConfig(...)` construction, because its `int(...)`/`float(...)` wrapping (`:421-455`) would otherwise coerce `True` to `1` invisibly. (2) `__post_init__` — before any range check, reject `bool` for every numeric field (dataclass fields are untyped at call time on direct construction) and apply `math.isfinite` to every numeric field value. Field-name tuples (`_INT_NUMERIC_FIELDS`, `_FLOAT_NUMERIC_FIELDS`) drive both guards; messages follow the existing `<field> must ...` style.
- **Ordering**: finiteness and bool guards run first in `__post_init__` so a NaN value reports "must be finite" instead of silently passing a `< 1`-style comparison; range and cross-field checks keep their current text and order after the guards.
- **Mapping validation**: no code change — `:186-198` already rejects non-string keys, non-list values, and non-string elements; the negative tests pin those three messages, and the direct-construction non-string-key case is added because TOML cannot express it.
- **No secret exposure**: all new messages name the field and show either the type name (loader) or the numeric repr (`nan`, `inf`, `True`); token fields keep their existing value-free messages, satisfying the "no secret value in an error message" constraint.
- **Predictable fallout**: no exported symbol changes, so `registry/manifests/eventbus_api.yaml` and the generated reference stay untouched. `config.py` is currently 19430 B against the 32768 B module-size gate (13338 B headroom); the guards add roughly 25-40 lines. Vulture/radon: two new short helpers stay well under existing thresholds; bandit unaffected.
- **Operational inspection**: the guards run only at load/construct time. The repository `config/eventbus.toml` and the deployed `/opt/llm/config/eventbus.toml` contain no bool-in-numeric or NaN/Inf values (checked this cycle), so the deployed service's next restart loads unchanged; no service action is required beyond the normal deploy hand-off.
- **Validation baseline**: this cycle's recorded baseline (full suite 19106 passed / 1 skipped; diff-cover clean) applies; this Plan adds guards and tests only, and the earlier test-safety scan confirms no existing construction becomes invalid.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Strict numeric validation in the config module**
   - [ ] Add the bool guard to the loader type loop in `scripts/eventbus/config.py` so `bool` for an int- or float-typed key raises the existing-shaped field-specific error before any conversion (REQ-001)
   - [ ] Add the bool-rejection and `math.isfinite` guards to `EventBusConfig.__post_init__` in `scripts/eventbus/config.py`, ahead of all range and cross-field checks (REQ-001, REQ-002)
2. **Phase 2: Negative and positive regression tests**
   - [ ] Add the parameterized loader-path and direct-construction negative tests (bool, nan, inf) and the positive boundary/token tests to `tests/eventbus/test_eventbus_config.py` (REQ-001, REQ-002, REQ-004)
   - [ ] Add the malformed-mapping negative tests and the empty-mapping deny-all positive test to `tests/eventbus/test_eventbus_config.py` (REQ-003, REQ-004)
3. **Phase 3: Documentation of guarantees**
   - [ ] Add the one-bullet operational guarantee to `docs/24_eventbus/eventbus_07_configuration-and-operations.md` (REQ-005)
4. **Phase 4: Verification and close-out**
   - [ ] Run `uv run pytest tests/eventbus -q`, `uv run mypy scripts/eventbus/config.py tests/eventbus/test_eventbus_config.py`, `git add -N` new files, and `uv run python tools/run_validation_gates.py` including `tools/check_docs_consistency.py --domain eventbus` (all Requirements)
   - [ ] Deploy hand-off: `scripts/eventbus/config.py` is rsynced by `scripts/deploy.sh`; deployed configs load unchanged (verified this cycle). Deploy stays a user decision (`skills/deploy/SKILL.md` approval gate)

### Release units
N/A: every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/config.py` | Unit (loader fixtures + direct construction) | `uv run pytest tests/eventbus/test_eventbus_config.py -q` | Every bool/nan/inf/malformed case raises its field-specific `ValueError`; valid configs load |
| `scripts/eventbus/config.py` | Static typing and lint | `uv run mypy scripts/eventbus/config.py tests/eventbus/test_eventbus_config.py`; `uv run ruff check scripts/eventbus/config.py` | Exit 0 |
| `tests/eventbus/test_eventbus_config.py` | Regression across the EventBus suite | `uv run pytest tests/eventbus -q` | No existing test changes behavior; new tests pass |
| whole diff | Coverage and gates | `uv run python tools/run_validation_gates.py --full` | diff-cover >= 90 %; all gates exit 0 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Documentation consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; bullet present |

## Risks
- **Risk**: a stricter startup gate newly fails a deployment whose config was previously tolerated (e.g. a hand-edited deployed TOML with a bool in a numeric field) → **Mitigation**: both repository and deployed TOMLs were scanned this cycle and contain no such values; the error names the offending field, making any future occurrence self-diagnosing on restart.
- **Risk**: direct `EventBusConfig(...)` constructions in other test files break if any supplied a bool/NaN → **Mitigation**: the repository-wide scan found none; the full `tests/eventbus` run in Phase 4 verifies before merge.
- **Risk**: placing the bool guard only in `__post_init__` would miss loader coercion through `int(...)`/`float(...)` wrapping → **Mitigation**: the design mandates the loader-loop guard first, and Phase 2 pins both paths with separate tests.
- **Risk**: finiteness guards before range checks change existing error wording for borderline values → **Mitigation**: guards fire only for non-finite values, which no existing passing test supplies; existing messages for in-range violations are untouched.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Strict numeric validation in the config module | Completed | — | 20261211-113156 |  |
| 2 | Phase 2: Negative and positive regression tests | Completed | — | 20261211-113156 |  |
| 3 | Phase 3: Documentation of guarantees | Completed | — | 20261211-113156 |  |
| 4 | Phase 4: Verification and close-out | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-092313_01_scripts_eventbus_config.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261211-092313_02_tests_eventbus_test_eventbus_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-092313_03_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-110030_evbc003_config-strict-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-080816
- **Evidence revision**: e0993f03d6b0dd8488dc510afa5ba502f96147c3
- **Related target files**: scripts/eventbus/config.py, tests/eventbus/test_eventbus_config.py, docs/24_eventbus/eventbus_07_configuration-and-operations.md

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes ("Reject `bool` for numeric fields"); `scripts/eventbus/config.py:394-399` isinstance-only loop | `scripts/eventbus/config.py` | 1 | AC-1, AC-4 | Loader bool tests in `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes ("reject NaN and Infinity"); no `isfinite` in the file | `scripts/eventbus/config.py` | 1 | AC-1, AC-4 | nan/inf loader and direct-construction tests in `tests/eventbus/test_eventbus_config.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes and Unresolved Question; validation present at `scripts/eventbus/config.py:186-198`, positive-only tests at `tests/eventbus/test_eventbus_config.py:697,714` | `tests/eventbus/test_eventbus_config.py` | 2 | AC-2 | New malformed-mapping negative tests in `tests/eventbus/test_eventbus_config.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes ("parameterized invalid-input tests plus positive tests") and Constraints | `tests/eventbus/test_eventbus_config.py` | 2 | AC-3 | Positive boundary/token/deny-all tests in `tests/eventbus/test_eventbus_config.py` | Explicit in issue |
| REQ-005 | Documentation Impact ("document ... on the configuration page if ... not already stated"); gap at `docs/24_eventbus/eventbus_07_configuration-and-operations.md:52` | `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | 3 | AC-5 | `tools/check_docs_consistency.py --domain eventbus` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-092313 -->

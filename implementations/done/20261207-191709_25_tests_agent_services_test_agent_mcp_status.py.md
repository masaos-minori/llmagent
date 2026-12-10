## Goal
Assert that the status display carries the derivation's codes and counts for each prerequisite state and emits no path or username value (REQ-006, REQ-008, AC-5, AC-7).

## Scope
**Release unit**: readiness derivation

The display is the reader most likely to expose an operational value, so the assertion target is what a displayed row contains: a code from the closed vocabulary, a count, and no configured path, user name, or binary location.

## Assumptions
- Citation correction: the plan's evidence states this module pins `health_reason` and `parse_failure_reason` values. At the current revision the module unpacks the display tuple and discards the reason as `_reason` (`tests/agent/services/test_agent_mcp_status.py`, `:134`), so no reason value is asserted today; the cases this row adds are the first pin for those values.
- Adversarial verification against the current source, recorded 2026-12-10: plan row 11 has landed; `_display_reason()` reads the aggregate derivation through `readiness_from_report()` with no declared required capability and reports the first code in name order. The new cases read the displayed `health_reason` through `probe_all()` with a fake client, so the pin asserts the display's own path, not the helper directly. The no-path/no-username control places path-shaped and user-shaped values in the raw `reason` display field — the composition risk this case guards — and asserts the rendered row fields contain neither; the raw `body` dict is excluded from the scan because the row transports it unchanged, and `details` entries are excluded because `summarize_details()` echoes its `data` value into the rendered `details_summary`, so a path value placed there would be a rendered value by contract.
- Shape decision recorded 2026-12-10 (AC-7): within this module the display side of the disabled-tool agreement is `static_visibility`, which is `False` by default for a disabled config; the gate's exclusion decision itself is pinned by plan row 26, so this case asserts the display half and names the agreement, not the gate rule.
- Finding recorded 2026-12-10: `derive_readiness()` treats the body's `counts` as per-prerequisite input only and computes `prerequisites_proven` itself, so the counts case asserts the input numbers reach the row unchanged and the proven count is the derivation's, not a body input key. The disabled config is built with `startup_mode=NONE` because `is_disabled` is a property, not a constructor argument.
- Finding recorded 2026-12-10: mypy reports three pre-existing errors on unchanged lines of this module (the `_FakeClient` argument-type pins at lines 116 and 147, and the `PendingMcpRecord` `change` literal at line 476); the added lines are mypy-clean, so these findings are out of this row's scope.
- Adversarial verification against the current source, recorded 2026-12-10: the plan's evidence describes the display composing `health_reason` from body fields; at the current revision `plan row 11` has landed, so `health_reason` is the first code of `readiness_from_report()` for the parsed body and the raw `reason`/`message` value stays only in the interpretation tuple, unused by the displayed row. The new cases assert this landed shape; no source change is made by this row.
- `tests/agent` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision for the Agent health, discovery, and status modules: 248 passed; the new cases add to that count.
- The lifecycle and operator-action fields are not codes, so their existing values are asserted unchanged; only the reason value changes.

## Design decisions
- Assert membership in the closed vocabulary rather than a literal display string, so the pin does not become a second definition of a code (AC-5).
- Assert the absence of a path or a user name by placing path-shaped and user-shaped values in the input and asserting the displayed row does not contain them, which is the assertion that would fail if the display composed a reason from a configured value.
- Counts are asserted as numbers, so the display cannot turn a count into a narrative value (AC-8).

## Alternatives considered
- Keep `health_reason` as a composed string and add a code beside it: rejected, because AC-5 requires the emitted value to be a member of the closed vocabulary, and a composed string is not a member.
- Assert only the membership rule: rejected, because AC-7 requires the disabled-tool display to agree with the gate, which needs an assertion over the displayed row.

## Implementation
### Target file
`tests/agent/services/test_agent_mcp_status.py`
### Procedure
1. Add the case that the displayed reason is a member of `SECURITY_REASON_CODES` for each prerequisite state, read from `derive_readiness()` (new, plan row 2) (AC-5).
2. Add the case that counts appear as numbers in the display rows built at `scripts/agent/services/mcp_status.py:169-214` (AC-5, AC-8).
3. Add the no-path/no-username case: path-shaped and user-shaped values in the parsed report do not appear in any displayed row (AC-5).
4. Add the case that a disabled tool is not LLM-visible by default, asserting the display agrees with the gate (AC-7).
5. Keep the lifecycle-state and operator-action pins passing unchanged.
6. Name `REQ-006` and `REQ-008` in each new case.

### Method
New cases in an existing module; the discarded-value unpacking at lines 103 and 134 becomes an asserted value for the cases that need it; no marker, no baseline entry.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 11; the plan lists its assertions here rather than as a companion.

## Compatibility considerations
- Depends on plan rows 1, 2, and 11 landing in plan order; the display cannot report a code the derivation does not produce.
- `scripts/agent/tool_audit.py` and the audit detail-key rule are not touched, so the audit pins are unaffected.
- Cross-reader agreement is asserted by plan row 28 in the same unit.

## Security considerations
- The no-path/no-username case is the control that keeps an operational value out of a displayed row (AC-5); it is the test that fails if a configured path or user name reaches the display.

## Rollback considerations
N/A: remove the added cases; the existing pins are unchanged.

## Validation plan
- `uv run ruff check tests/agent/services/test_agent_mcp_status.py`, `uv run mypy tests/agent/services/test_agent_mcp_status.py`.
- `uv run pytest tests/agent/services/test_agent_mcp_status.py -q` (plan Validation plan).
- Agent-side set: `uv run pytest tests/agent/test_mcp_health_posture.py tests/agent/test_http_lifecycle_health_check.py tests/agent/services/test_agent_mcp_status.py tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` against the 248-passed baseline (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- The display reports the derivation's codes and counts for each state and contains no path or user name (AC-5, AC-7).
- The display agrees with `/health`, `/v1/tools`, and dispatch for each state (AC-8).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The disabled-tool exclusion rule, which `scripts/mcp_servers/server.py:538-575` implements (plan Reference Files).
- The per-state recovery documentation (plan row 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1, 2, and 11. No source change: plan row 11 landed at the current revision; the row asserts the landed display shape through probe_all() with a fake client. Cases: per-state code membership (parametrized 3), counts as numbers, no-path/no-username control on the rendered fields, disabled-tool static_visibility default. Counts shape corrected per finding: prerequisites_proven is the derivation computation, not a body input key; disabled config built via startup_mode=NONE because is_disabled is a property. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 11; the reason values are pinned here for the first time. Test row for plan row 11: 31 collected cases (25 before the row), 4 test functions added; first pin of the reason values. Lifecycle-state and operator-action pins pass unchanged; each new case names REQ-006 or REQ-008. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; the Agent-side set runs together. . Targeted run: 31 passed; Agent-side set 148 passed earlier run shape pending re-run with this row. ruff format/check pass, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). mypy: added lines clean; three pre-existing errors on unchanged lines (116, 147, 476) reported as findings, out of row scope. Definitive Agent-side set run with this row: 260 passed (248 baseline + procedure 23 +4, procedure 24 +2, this row +6). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Codes are enumerated by plan row 31; recovery per state by plan row 32. N/A: no documentation row matched the scope of this procedure; codes are enumerated by plan row 31 and recovery per state by plan row 32. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Citation drift recorded: the plan states this module pins `health_reason` and `parse_failure_reason` values, but at the current revision the module discards the reason as `_reason` at lines 103 and 134, so no value is pinned before this row. Reported, not resolved by changing the plan. | Yes | 20261207 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-006, REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/agent/services/test_agent_mcp_status.py`

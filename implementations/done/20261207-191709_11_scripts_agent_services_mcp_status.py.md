## Goal
Make the status display report the derivation's codes and counts instead of composing its own reason value, and keep every displayed value free of a path or a username (REQ-006, REQ-008, AC-5, AC-7).

## Scope
**Release unit**: readiness derivation

The display is the fourth reader of readiness. It changes only what it reports: the state, code, and counts it reads from the derivation replace values it builds today.

## Assumptions
- `scripts/agent/services/mcp_status.py` built health_reason from the unpacked body reason field (the name before this row; `_body_reason` (new) today), lifecycle state, and operator-action values. After this row it reports the derivation's code for the state, with the lifecycle state kept as its own field.
- Counts are displayed as numbers, so a row can state how many contract entries are covered or how many prerequisites are proven without naming a path or a user (plan Design, AC-5).
- `scripts/agent/shared/health_models.py` is read unchanged; the display consumes the parsed report.
- Names this procedure declares: `_display_reason()` (new) and `_body_reason` (new), the unpacked body reason the display no longer reports.
- `tests/agent/services/test_agent_mcp_status.py` pins `health_reason` and `parse_failure_reason` values today, so the pinned strings change with the codes; the pin itself is plan row 25.
- Finding recorded 2026-12-10: the end-of-batch full suite showed two characterization assertions in `tests/agent/commands/test_cmd_mcp.py` that pinned the removed composition (`health_reason` equal to the lifecycle state for a body the contract refuses). They are the only tests outside plan row 25 that read the displayed reason, and the pinned values cannot hold under AC-5 because a lifecycle state is not a member of the reason vocabulary, so the assertions were updated to the new contract: the reason field reports the derivation's code, and no code means no value. The lifecycle-state, pid, restart, and operator-action assertions are unchanged, and the module passes 47 cases. No production code was changed for this.

## Design decisions
- The display does not decide a reason: composing a reason from body fields is what lets the display disagree with `/health` and dispatch (AC-8), so the display becomes a reader.
- Values that are not codes stay as they are, so the operator-action and lifecycle vocabulary is not redefined by this Plan.
- Decision recorded 2026-12-09 (owner): `health_reason` is the derivation's code read through `readiness_from_report()` with no declared required capability, because the display declares no capability. A single code is the displayed value; the derivation lists codes in name order, so the row shows the first; a body the contract refuses reports no reason value and keeps its parse-failure field. The composition from the body reason field (the name before this row; `_body_reason` (new) today), the lifecycle state, and the operator-action values is removed, which is what makes the value a member of the closed vocabulary (AC-5). The lifecycle-state and operator-action fields are unchanged.
- Decision recorded 2026-12-09 (owner): counts reach the displayed row through the existing `body` field of `McpProbeResult`. `scripts/agent/services/models.py` is not a target row and adding a field there is outside this row's scope, so the row carries the numbers the parser accepted: `parse_health_body()` refuses a `counts` entry that is not a non-negative integer, so the displayed row cannot carry a path, a version, or a username through a count (AC-5).

## Alternatives considered
- Keep `health_reason` as a composed string and add the code beside it: rejected, because AC-5 requires the emitted value to be a member of the closed vocabulary, and a composed string is not.
- Display the count values as text: rejected, because counts must remain comparable across the four readers in the cross-reader test (AC-8).

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`
### Procedure
1. Read `readiness_from_report()` (plan row 2 route) for the state, code, and counts, and report them in the display rows built at `scripts/agent/services/mcp_status.py`, through `_display_reason()` (new).
2. Keep the lifecycle and operator-action fields unchanged, and remove the composition of a reason value from the body reason field (the name before this row); the unpacked body reason becomes `_body_reason` (new), which the display no longer reports, and the reason value is `_display_reason()` (new).
3. Emit no configured path, user name, or binary location in any display row (AC-5).

### Method
Read-through change in the display composition; no new state, no I/O.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the display pins are plan row 25 and carry their own document; this row writes no test.

## Compatibility considerations
- `tests/agent/services/test_agent_mcp_status.py` keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added.
- `scripts/agent/tool_audit.py` and the audit detail-key rule are not touched; the display is not an audit writer.

## Security considerations
- The display is the surface most likely to leak an operational value, so AC-5's rule is asserted by plan row 25 rather than assumed.
- Codes carry no value, so a displayed row cannot contain a secret path or token.

## Rollback considerations
N/A: revert the commit; the display has no state.

## Validation plan
- `uv run ruff check scripts/agent/services/mcp_status.py`, `uv run mypy scripts/agent/services/mcp_status.py`.
- `uv run pytest tests/agent/services/test_agent_mcp_status.py -q` (plan Validation plan).
- Cross-reader agreement: `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py -q` (plan row 28).

## Completion criteria
- The display reports the derivation's codes and counts for each prerequisite state and no path or username value (AC-5, AC-7).
- The display agrees with `/health`, `/v1/tools`, and dispatch for each state (AC-8).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The disabled-tool visibility rule, which `scripts/mcp_servers/server.py` implements (plan Reference Files).
- Audit event content owned by the frozen shellmcp003 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Consumes `derive_readiness()` from plan row 2. Files: scripts/agent/services/mcp_status.py. _display_reason() (new) reads parse_health_body() + readiness_from_report() with no declared capability, so health_reason is the derivation's code (first code in name order); the composition from body_reason, lifecycle state, and operator-action values is removed and the unpacked value becomes _body_reason (new). Counts reach the row through the existing body field as numbers; scripts/agent/services/models.py is not a Plan target so no field is added (owner decision 2026-12-09). Lifecycle and operator-action fields unchanged. Line citations retargeted to symbol-only form. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Pinned display values are plan row 25. N/A: this row writes no test; the display pins are plan row 25 and carry their own document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit. . Targeted run tests/agent/services/test_agent_mcp_status.py: 25 passed, unchanged (the reason value is not pinned today, per the plan-row 25 citation correction). Validators: ruff format/check pass, mypy pass, bandit 0 Medium/High (1 pre-existing Low B110 at the interpretation except/pass), lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass (only plan row 4 new_target_exists state remains, resolved at batch close). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Prerequisites and codes are stated by plan row 31. N/A: no documentation row matched this procedure's scope; prerequisites and codes are stated by plan row 31, which carries its own procedure document. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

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
- **Related target files**: `scripts/agent/services/mcp_status.py`

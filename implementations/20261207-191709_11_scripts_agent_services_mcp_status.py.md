## Goal
Make the status display report the derivation's codes and counts instead of composing its own reason value, and keep every displayed value free of a path or a username (REQ-006, REQ-008, AC-5, AC-7).

## Scope
**Release unit**: readiness derivation

The display is the fourth reader of readiness. It changes only what it reports: the state, code, and counts it reads from the derivation replace values it builds today.

## Assumptions
- `scripts/agent/services/mcp_status.py:169-214` builds `health_reason` from `body_reason`, lifecycle state, and operator-action values. After this row it reports the derivation's code for the state, with the lifecycle state kept as its own field.
- Counts are displayed as numbers, so a row can state how many contract entries are covered or how many prerequisites are proven without naming a path or a user (plan Design, AC-5).
- `scripts/agent/shared/health_models.py` is read unchanged; the display consumes the parsed report.
- `tests/agent/services/test_agent_mcp_status.py` pins `health_reason` and `parse_failure_reason` values today, so the pinned strings change with the codes; the pin itself is plan row 25.

## Design decisions
- The display does not decide a reason: composing a reason from body fields is what lets the display disagree with `/health` and dispatch (AC-8), so the display becomes a reader.
- Values that are not codes stay as they are, so the operator-action and lifecycle vocabulary is not redefined by this Plan.

## Alternatives considered
- Keep `health_reason` as a composed string and add the code beside it: rejected, because AC-5 requires the emitted value to be a member of the closed vocabulary, and a composed string is not.
- Display the count values as text: rejected, because counts must remain comparable across the four readers in the cross-reader test (AC-8).

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`
### Procedure
1. Read `derive_readiness()` (plan row 2) for the state, code, and counts, and report them in the display rows built at `scripts/agent/services/mcp_status.py:169-214`.
2. Keep the lifecycle and operator-action fields unchanged, and remove the composition of a reason value from `body_reason`.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Consumes `derive_readiness()` from plan row 2. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Pinned display values are plan row 25. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Prerequisites and codes are stated by plan row 31. |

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

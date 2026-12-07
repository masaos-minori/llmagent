## Goal
Assert that the LLM-visibility gate agrees with the shared derivation for each prerequisite state, while the default exclusion of a disabled tool keeps the behavior `scripts/mcp_servers/server.py` implements today (REQ-008, AC-7, AC-8).

## Scope
**Release unit**: readiness derivation

The gate is the decision point for tool visibility. The cases assert agreement between the gate and the derivation for each state; the exclusion rule is asserted unchanged.

## Assumptions
- `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` pins the required-capability gate behavior; its existing cases (for example `test_a_server_with_a_non_green_gate_contributes_no_tool`, line 136, and `test_availability_and_posture_exclusions_stay_in_separate_reports`, line 231) keep passing unchanged.
- `tests/agent` is a taxonomy-classified area and this module has a baseline entry (`tools/test_taxonomy_baseline.txt`), so no `pytestmark` is added; adding one would fire `baseline-entry-classified`.
- Baseline at the current revision for the Agent health, discovery, and status modules: 248 passed; the agreement cases add to that count.
- `config/tool_catalog.toml` is read, not changed: `server.shell` required capability `shell.execution` is what the health report must prove (plan Reference Files).
- Fail-closed behavior is preserved: an unreadable catalog blocks, so the agreement cases assert a blocking result, not a permissive one.

## Design decisions
- Assert the same state through two paths — the gate's decision and the derivation's result for the same input — because AC-8 is about agreement, not about a single decision path.
- Keep the disabled-tool exclusion assertion as a separate case from the readiness agreement cases, because a disabled tool is not a readiness state and the two must not be conflated (AC-7).

## Alternatives considered
- Assert agreement through the display: rejected, because the display is another reader (plan row 25) and its pins are that row's target.
- Assert a degraded optional capability as unavailable: rejected, because that is a different state from an unavailable server and would change gate semantics the plan does not own.

## Implementation
### Target file
`tests/agent/services/test_mcp_tool_discovery_posture_gate.py`
### Procedure
1. Add the case that `unavailable_keys` (`scripts/agent/services/mcp_tool_discovery.py:138-171`) is built from `derive_readiness()` (new, plan row 2) for each prerequisite state (AC-8).
2. Add the case that the required-capability check at lines 305-345 reports the derivation's state for `server.shell` / `shell.execution`, keeping the fail-closed behavior for an unreadable catalog (AC-8).
3. Add the case that `/v1/tools` does not return a disabled tool by default, asserted through the display gate (AC-7).
4. Add the case that a code from the closed vocabulary reaches the gate finding and no path or user name appears in it (AC-5).
5. Keep the existing gate pins passing unchanged, including the separate-report case.
6. Name `REQ-008` in each new case.

### Method
New agreement cases in an existing module; no gate semantics change, no marker, no baseline entry.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 12; `tests/agent/services/test_mcp_tool_discovery.py` is not a target row, so it must keep passing unchanged.

## Compatibility considerations
- Depends on plan rows 2, 11, and 12 landing in plan order; the gate cannot agree with a derivation that does not exist yet.
- `scripts/mcp_servers/server.py:538-575` is read unchanged, so the exclusion assertion must hold with the current implementation.
- The dispatch gate is the fourth reader and is asserted by plan row 27 in the same unit.

## Security considerations
- Fail-closed behavior is asserted, not relaxed: a catalog that cannot be read still blocks, and a prerequisite that cannot be proven still excludes the tool (AC-7, AC-8).

## Rollback considerations
N/A: remove the added cases; the existing gate pins are unchanged.

## Validation plan
- `uv run ruff check tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `uv run mypy tests/agent/services/test_mcp_tool_discovery_posture_gate.py`.
- `uv run pytest tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` (plan Validation plan).
- Agent-side set against the 248-passed baseline (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- The gate agrees with the derivation for each prerequisite state (AC-8).
- A disabled tool is not LLM-visible by default (AC-7).
- No path or user name appears in a gate finding (AC-5).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- `build_tools_response()` in `scripts/mcp_servers/server.py`, read unchanged.
- The per-state recovery documentation (plan row 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 2 and 12. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test row for plan row 12. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; the Agent-side set runs together. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Disabled reasons are documented by plan row 33. |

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
- **Requirement ID**: REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`

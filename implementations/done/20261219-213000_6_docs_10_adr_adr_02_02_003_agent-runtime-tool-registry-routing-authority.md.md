## Goal
Add one bullet to the Implementation Notes stating the contract owner, what discovery does with malformed entries, and the retained legacy path.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: one bullet in `## Implementation Notes` (line 421 onward at plan time), after the second bullet and before the line `See Implementation References`. Out of scope: Decision, Invariants, Failure Policy, and the `## Approval` section (`tools/check_adr_preservation.py` rejects any change there).

## Assumptions
- Decisions (recommended defaults, resolved in the Plan): reject a non-string capability element, reject an entry without `config_dependent`, keep the D-6 `ready` fallback with a catalog guard test. An owner reversal is a Plan amendment before this procedure runs.
- Measured in the Plan's trial run: with the rejection applied, 45 tests fail, all in `tests/agent/services/test_mcp_tool_discovery.py` (including the pinned tolerance `test_absent_config_dependent_is_not_rejected_and_keeps_the_default`), `test_mcp_tool_discovery_posture_gate.py`, and `test_runtime_tool_routing_integration.py`, because their entries omit `config_dependent`; the fixture edits are part of this Plan's rows.
- Execution order of the procedures: 1, 2, 7, 8 (tests and fixtures), then 3, 4 (code), then 5, 6 (documents). A fixture edit is harmless before the code change.

## Design decisions
- The bullet states intent and consequence and cites the two source files in the existing `(Explicit in code — ...)` form, without a field inventory.
- Only `## Implementation Notes` changes, so the preservation checker reports no ERROR.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
Insert the bullet and run the three ADR checkers.

### Method
Exact-text insertion before `See Implementation References for the file/symbol list.`

### Details
Insert: `- Tool discovery rejects a malformed producer entry with a finding instead of defaulting it: an entry without `config_dependent`, or with a non-string capability, is dropped, and the finding is FATAL for a required server. The readiness path keeps the legacy `ready` fallback for a server that declares no required capability, so an unreadable catalog fails open there while tool discovery stays the fail-closed point; the shipped catalog declares the capability for every server (Explicit in code — `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/shared/tool_catalog.py`).`

## Compatibility considerations
N/A: test and fixture changes only.

## Security considerations
N/A: no trust boundary change beyond rejecting a malformed producer entry.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py` (no `## Approval` or Decision change), and `tools/check_adr_authority.py` report no ERROR.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- The bullet exists once in Implementation Notes; the checkers report no ERROR.

## Out of Scope
- Any other line of the file, including the Approval section.
- Code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the Implementation Notes bullet | Completed | 20261219-215312 | 20261219-215312 | Edited in the 2026-12-19 batch run; red-then-green: the two new tests failed before procedure 3 and pass after it. |
| 2 | Run the three ADR checkers and the validation gates | Completed | 20261219-215312 | 20261219-215312 | full suite 20181 passed 1 skipped (pytest -n logical --cov); diff-cover 100% (mcp_tool_discovery_fetch.py); run_validation_gates.py Pass |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/done/20261219-092849_adrclean003_capability-element-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212447_adrclean003_capability-element-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-213000
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

## Goal

State the complete gate contract in the gate paragraph of
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (REQ-002, AC-1): private-name resolution at
startup, the fail-closed refusal for a module that defines no gate, and the wrapper's three
supplied values (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` is modified by this document; the gate
  paragraph containing the wrapper-convention sentence (line 71) is extended.

## Assumptions

- The existing wrapper-convention sentence at line 71 stays; the addition covers what it does not
  state: that the base class resolves the private name from the server module at startup and that a
  module without a gate is refused before any socket is created.
- The wording must match the behavior pinned by the row-11 test (`RuntimeError`, message naming
  `defines no _enforce_posture_gate`) and the pre-socket ordering recorded in the Plan Background
  (`run_http()` calls the gate before the `try` block that creates the socket).

## Design decisions

- Add one sentence pair at the end of the existing gate paragraph (after the wrapper-convention
  sentence): the contract statement and the fail-closed outcome. The redaction rule sentence at
  line 72 in the same paragraph stays.
- The paragraph is the documented form required by AC-1; no other doc names a different contract
  form (Plan Documentation Impact), so no cross-doc edit is needed.

## Alternatives considered

- Move the wrapper-convention content into a separate "gate contract" subsection: rejected —
  Documentation Impact asks only to extend the existing paragraph, and a new heading would break the
  index mapping for this section.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Procedure
1. After the existing wrapper-convention sentence at line 71, add: `MCPServer._enforce_startup_posture_gate()`
   resolves the private name `_enforce_posture_gate` from the server module named in `app_module` at
   startup; a module in the `mcp_servers.` namespace that defines no gate is refused fail-closed
   before any socket is created, and each wrapper supplies only its posture, logger, and label.

### Method

- Prose addition inside an existing paragraph; existing sentences unchanged.

### Details

- Use the class and method names exactly as they appear in the source (`MCPServer`,
  `_enforce_startup_posture_gate`, `_enforce_posture_gate`, `app_module`) so the documentation
  checkers resolve them against `scripts/mcp_servers/server.py`.

## Compatibility considerations

- No existing statement is reworded, so no other doc or ADR citation is affected (Plan
  Documentation Impact: no ADR names a different contract form).

## Security considerations

N/A: the addition documents an existing fail-closed behavior; it does not change it.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Docs checker: `uv run python tools/run_validation_gates.py` (documentation quality and `scripts/`
  path/identifier reference checks; the named identifiers resolve against `scripts/mcp_servers/server.py`).
- Confirm the doc wording matches the outcome pinned by the row-11 test after it lands.

## Completion criteria

- The paragraph states all three contract elements (resolution, fail-closed refusal, supplied
  values) consistently with the source and the row-11 test; the docs checker passes.

## Out of Scope

- Rows 1-11.
- The `__main__`/runpy single-instance registration behavior (Plan Out-of-Scope; unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the contract sentence pair as described in Implementation > Procedure/Method/Details | Completed | — | — | Canonical block applied through tools/apply_gate_docstring_convergence.py (call line untouched, label read from the call); re-run reports NO-OP (idempotent). End-of-batch run: filtered full suite 20206 passed/1 skipped; diff-cover 100% (20 lines, 0 missing); gates pass (check_docstrings Pass, ruff format/check Pass, check_tool_descriptions_sync Pass). |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | — | — | Run after rows 1-11 land Targeted group: 50 passed (test_posture_gate_characterization.py + shell/test_shell_health_posture.py). |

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
- **Requirement ID**: `REQ-002` (complete gate contract stated in the startup doc), AC-1
- **Source issue**: issues/20261219-215126_mcpstartrev002_gate-getattr-contract.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-003309_mcpstartrev002_gate-getattr-contract.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-081430
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

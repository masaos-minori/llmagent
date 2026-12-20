## Goal

Converge the `_enforce_posture_gate` wrapper docstring in `scripts/mcp_servers/shell/shell_server.py`
to the canonical two-part form (REQ-001, AC-2). No executable line changes.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/shell/shell_server.py` is modified by this document; the docstring at the
  wrapper (function at line 450) is the only change.

## Assumptions

- Canonical text is fixed by the Plan's Assumptions and recorded in the row-1 document.
- This file is part of the ten wrappers by the Plan's Background correction (the Issue named six);
  its docstring is the closest to canonical today (no exclusion clause), so the change is first-line
  wording alignment plus the added responsibility sentence.

## Design decisions

- Canonical docstring, with label `shell-mcp`:

  ```python
  """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
  `shared.security.startup_flow.enforce_posture_gate`.

  This wrapper supplies only its posture, logger, and label "shell-mcp".
  """
  ```

- The existing second part is replaced by the responsibility sentence rather than kept, so all ten
  wrappers are textually identical apart from the label.

## Alternatives considered

- Leave this wrapper unchanged because it already has no dropped clause: rejected — AC-2 requires
  all ten to converge to the same two-part form, and the current second part restates the shared
  helper's redaction rule.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`

### Procedure
1. Replace the wrapper docstring (function at line 450) with the canonical two-part text above.
2. Keep the signature and the single call line
   `enforce_posture_gate(_security_posture, logger, "shell-mcp")` unchanged.

### Method
Docstring replacement only; the body already matches the canonical shape.

### Details

- No server-specific clause is present today; the change is the first-line wording and the
  responsibility sentence.

## Compatibility considerations

- No test pins docstring text (Plan T-02); the label pin passes through the unchanged call.
- `tests/mcp_servers/shell/test_shell_health_posture.py` calls
  `shell_server._enforce_posture_gate()` and is unaffected (Plan T-03).

## Security considerations

N/A: fail-closed behavior is structurally untouched (REQ-004).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Static baseline (plan-recorded, no complexity change): `uv run radon cc
  scripts/mcp_servers/server.py scripts/shared/security/startup_flow.py -s`.
- Tests: `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py
  tests/mcp_servers/shell/test_shell_health_posture.py` (row 11 plus T-03).
- Gates: `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The wrapper docstring is the canonical two-part form with label `shell-mcp`; the characterization
  pins and the shell health posture gate calls pass unchanged.

## Out of Scope

- The `getattr` lookup in `scripts/mcp_servers/server.py` (unchanged).
- Rows 1-9, 11, 12.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the wrapper docstring as described in Implementation > Procedure/Method/Details | Completed | — | — | Part of Plan Phase 1 (rows 1-10 land together) Canonical block applied through tools/apply_gate_docstring_convergence.py (call line untouched, label read from the call); re-run reports NO-OP (idempotent). End-of-batch run: filtered full suite 20206 passed/1 skipped; diff-cover 100% (20 lines, 0 missing); gates pass (check_docstrings Pass, ruff format/check Pass, check_tool_descriptions_sync Pass). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test files | Completed | — | — | Run after row 11 lands Targeted group: 50 passed (test_posture_gate_characterization.py + shell/test_shell_health_posture.py). |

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
- **Requirement ID**: `REQ-001` (canonical wrapper docstring), AC-2
- **Source issue**: issues/20261219-215126_mcpstartrev002_gate-getattr-contract.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-003309_mcpstartrev002_gate-getattr-contract.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-081430
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`

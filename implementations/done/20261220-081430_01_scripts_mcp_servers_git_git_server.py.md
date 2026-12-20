## Goal

Converge the `_enforce_posture_gate` wrapper docstring in `scripts/mcp_servers/git/git_server.py`
to the canonical two-part form (REQ-001, AC-2). No executable line changes.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/git/git_server.py` is modified by this document; the docstring at the
  wrapper (function at line 618) is the only change.

## Assumptions

- Canonical text is fixed by the Plan's Assumptions: gate-rule sentence matching the shared helper
  wording plus the wrapper-responsibility sentence; server-specific sensitive-path notes are
  dropped because the redaction rule is already global (`docs/22_mcp/mcp_02_02` line 72 and the
  shared helper docstring).

## Design decisions

- Canonical docstring (this is the form all ten rows adopt):

  ```python
  """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
  `shared.security.startup_flow.enforce_posture_gate`.

  This wrapper supplies only its posture, logger, and label "git-mcp".
  """
  ```

- The `(AC-003)` tag in the current first line is dropped: the canonical first line matches the
  shared helper's wording, which carries no acceptance-criterion tag.

## Alternatives considered

N/A: the Plan's Implementation Intent fixes the approach (docstring convergence only); the
explicit-interface alternatives are rejected there.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure
1. Replace the wrapper docstring (function at line 618) with the canonical two-part text above.
2. Keep the function signature, the single call line
   `enforce_posture_gate(_security_posture, logger, "git-mcp")`, and the `__main__` block
   unchanged.

### Method
Docstring replacement only; the body already matches the canonical shape.

### Details

- Dropped clause: "configured repository roots are sensitive paths" (per the Plan Assumptions).

## Compatibility considerations

- No test pins docstring text (Plan T-02); the per-server label pin in
  `tests/mcp_servers/test_posture_gate_characterization.py` is satisfied by the unchanged call.

## Security considerations

N/A: fail-closed behavior is structurally untouched (REQ-004).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Static baseline (plan-recorded, no complexity change): `uv run radon cc
  scripts/mcp_servers/server.py scripts/shared/security/startup_flow.py -s`.
- Tests: `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py` (row 11).
- Gates: `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The wrapper docstring is the canonical two-part form with label `git-mcp`; the characterization
  pins pass unchanged.

## Out of Scope

- The `getattr` lookup in `scripts/mcp_servers/server.py` (unchanged under the recorded decision).
- Rows 2-12.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the wrapper docstring as described in Implementation > Procedure/Method/Details | Completed | — | — | Part of Plan Phase 1 (rows 1-10 land together) Canonical block applied through tools/apply_gate_docstring_convergence.py (call line untouched, label read from the call); re-run reports NO-OP (idempotent). End-of-batch run: filtered full suite 20206 passed/1 skipped; diff-cover 100% (20 lines, 0 missing); gates pass (check_docstrings Pass, ruff format/check Pass, check_tool_descriptions_sync Pass). |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test file | Completed | — | — | Run after row 11 lands Targeted group: 50 passed (test_posture_gate_characterization.py + shell/test_shell_health_posture.py). |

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
- **Related target files**: `scripts/mcp_servers/git/git_server.py`

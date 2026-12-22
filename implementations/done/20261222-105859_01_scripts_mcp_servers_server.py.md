## Goal

Move the `self._enforce_startup_posture_gate()` call in `run_http` ahead of the dedup store bootstrap so a refused posture creates no store file, marker, or WAL state, and rewrite the adjacent bootstrap comment and the `run_http` docstring to state the final order (REQ-001, gate before store bootstrap; REQ-003, config isolation and fail-fast semantics unchanged; REQ-005, comments truthful to the final order).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-01 proceeds with the plan's recommended owner decision: gate-first ordering; the docs-record override route is not chosen.
- Sequencing recorded in the Plan Design: this move lands after plan 001 (gate record check/mark inside `_enforce_startup_posture_gate`, already-generated procedures `implementations/20261222-101000_*`) and plan 002 (the injected-handle `configure_control` call, `implementations/20261222-104835_02_scripts_mcp_servers_server.py.md`); it shifts only the position of the gate call, not gate content, record semantics, or handle count.
- Plan 004 (`plans/20261221-135919_mcpstartrev004_run-http-bootstrap-docstring.md`, later in the batch) is compatible: this document corrects the existing docstring order statement, plan 004 later adds the ordered bootstrap step list on top of the final order.
- The gate placement is after the own-config load, not before it (Plan Assumptions): the landed config-error asymmetry (`issues/done/20261219-215125_mcpstartrev001_config-error-semantics.md`) must keep running before the gate.

## Design decisions

- New call position: immediately after the config-isolation/own-config-load block (`scripts/mcp_servers/server.py:345-358`, the `restrict_to`/`try`/`except`/`else raise` block), before the `# Dedup bootstrap` comment (`scripts/mcp_servers/server.py:360-368`) and the deferred import block; the call stays outside the `try` block and `SystemExit(1)` still propagates uncaught (REQ-003, `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md`).
- Old call site removed at `scripts/mcp_servers/server.py:435` (currently after `configure_tool_retry_policies` / `configure_tool_preview_capabilities` at `:431-433`); nothing else in that region changes.
- The bootstrap comment's clause "before the posture gate and before any socket exists" becomes false after the move; it is reworded to state the final order (config validation and the posture gate both run before the store opens), keeping the mcpdl003 fail-fast intent sentence intact (REQ-005).

## Alternatives considered
N/A: the docs-record route (keep the current order and document the accepted side effect) is recorded in UNK-01 as the owner override and is not chosen.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Move one call statement, then reword two order statements; no symbol changes.

### Method
- Delete `self._enforce_startup_posture_gate()` at `scripts/mcp_servers/server.py:435` and insert it directly after the config-isolation/load block (after the `else: raise ConfigIsolationError(...)` arm closes, `scripts/mcp_servers/server.py:353-358`), before the `# Dedup bootstrap` comment block (`scripts/mcp_servers/server.py:360-368`) (REQ-001).
- In the `# Dedup bootstrap` comment, change the ordering clause so it states that the validated `[dedup]` table is injected after the posture gate has passed, while "Typed config errors propagate fail-fast" and the missing-own-config sentence keep their meaning (REQ-005, REQ-003).
- In the `run_http` docstring (`scripts/mcp_servers/server.py:328-334`), extend the sentence "Also enforces config isolation and the server's security posture gate before any socket is created" to state that the gate runs before the dedup store bootstrap, so a refused posture opens no store (REQ-005).

### Details
- Eager bootstrap itself is unchanged (REQ-002, `issues/done/20261107-132027_mcpstartup002_dedup-init-fail-open.md`): `load_dedup_section` / `configure_dedup` (`scripts/mcp_servers/server.py:383-384`) still open the store at startup when the posture validates, and `configure_dedup` still propagates start-state refusals.
- With the gate first, a refused startup exits before the audit client is built, reconcilers are registered, and the store opens; recorded in the Plan Risks as the intended effect (no consumer pin, Plan consumer scan).

## Compatibility considerations

- No new import edge (Plan Design): the gate call needs no import; the deferred imports inside `run_http` already exist. `lint-imports` contracts stay KEPT.
- Existing gate pins (`tests/mcp_servers/test_posture_gate_start_path.py:36-48` `:69-84`, `tests/mcp_servers/test_posture_gate_characterization.py:35`, the per-server `refusing to bind` health pins) stay green without edit (Plan Validation plan row 3).
- Plan 001's gate-record semantics and plan 002's injected-handle call site are position-independent and untouched by this move (Plan Design overlap judgment).

## Security considerations
N/A: gate content, loopback binding checks, and token handling are untouched; only the call position and two order statements change.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/git/test_git_health_posture.py` — new tests from document 02 plus unchanged pins green (Plan Validation plan rows 1 and 3).
- `uv run lint-imports`, ruff, and `uv run python tools/run_validation_gates.py` (fast mode); diff-cover reaches `--fail-under=90` on the changed `scripts/` lines — the moved call line is covered by the gate-refusal test from document 02 (`rules/toolchain.md` section 7).

## Completion criteria

- A forced posture refusal in `run_http` exits before `configure_dedup` runs: no store file, marker, or WAL state is created (AC-1); a validated posture still opens the store eagerly (AC-2); `SystemExit(1)` still propagates uncaught (AC-3); comment and docstring state the final order (AC-5).

## Out of Scope

- The new tests (document 02), the docs sentence (document 03), gate content and record semantics (plan 001), and the handle injection (plan 002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-162742 | 20261222-162742 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162742 | 20261222-162742 | New test file changes land in document 02 gates pass; tests/mcp_servers 4851 passed; lint-imports 10 kept; gate call moved ahead of the dedup bootstrap |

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
- **Requirement ID**: REQ-001 (gate before the dedup store bootstrap), REQ-003 (config isolation and fail-fast unchanged), REQ-005 (comments match the final order)
- **Source issue**: `issues/done/20261221-035104_mcpstartrev003_store-init-before-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135607_mcpstartrev003_store-init-before-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105859
- **Related target files**: `scripts/mcp_servers/server.py`

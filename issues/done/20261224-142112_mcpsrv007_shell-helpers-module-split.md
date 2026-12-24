# Split shell_service_static_helpers into concern-specific modules

## Priority
Low

## Summary
`scripts/mcp_servers/shell/shell_service_static_helpers.py` is a 733-line grab-bag holding 27 top-level functions across four concerns — sandbox backend checks, executable/env resolution, execution-identity validation, and resource limits — plus the 9-parameter `validate_shell_security` posture entry point. Split it into concern modules (e.g. `shell_security_checks.py`, `shell_env.py`, `shell_identity.py`) as a pure reorganization: same functions, same signatures, same behavior, new homes.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-8.
- `wc -l scripts/mcp_servers/shell/shell_service_static_helpers.py` → 733 lines; `grep -c "^def \|^async def "` → 27 top-level functions (`Explicit in code`).
- The function names show four concerns (`Explicit in code`): sandbox backend (`_sandbox_backend_error`, `_sandbox_backend_message`, `init_sandbox`), env/executable resolution (`is_loader_env_key`, `resolve_executable`), execution identity (`validate_execution_identity`, `_execution_identity_check`), resource limits (`_resource_limits_error`), and the posture entry point (`validate_shell_security` with `_path_composition_check`, `_cwd_policy_check`, `_contract_coverage_check`).
- `validate_shell_security` takes 9 parameters (`backend`, `command_allowlist`, `contract_entries`, `cwd_allowed_dirs`, `execution_user`, `shell_path`, `observed_options`, `observed_support`, `observed_version`) (`Explicit in code`).
- Importers: `scripts/mcp_servers/shell/shell_server.py` and `scripts/mcp_servers/shell/shell_execution_plan.py` (`grep -rln "from mcp_servers.shell.shell_service_static_helpers import" scripts/mcp_servers/shell/`), plus 12 test modules under `tests/` (`grep -rln shell_service_static_helpers tests/`) (`Explicit in code`).

## Problem
One module mixes four concerns, so a reader looking for, say, the env-resolution rules must scan sandbox and identity code too, and the module's name does not tell a newcomer what it owns. The 9-parameter posture entry point sits among unrelated helpers without a clear boundary.

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The shell package is stable and heavily tested; the split is a pure reorganization worth doing when the package is next touched, per the report's recommendation.

## Implementation Intent
- Split by concern into new modules within `scripts/mcp_servers/shell/` (indicative names: `shell_security_checks.py` for the posture checks, `shell_env.py` for env/executable resolution, `shell_identity.py` for execution identity; resource limits join the module that owns their only caller).
- Move functions unchanged — no signature changes, no behavior changes, no new abstractions.
- Update the two production importers and the 12 test modules to the new homes; keep the old module as a re-export shim only if removal would churn the tests unnecessarily — prefer updating importers and deleting the old module (clean break, the tests are the lock).
- Keep `validate_shell_security`'s signature and check order unchanged (the posture contract depends on the fixed order its docstring states).

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` (split source)
- New modules under `scripts/mcp_servers/shell/` (names per Implementation Intent)
- `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_execution_plan.py` (importer updates)
- 12 test modules under `tests/` that import the module (import-path updates only)

## Required Changes
- Create the concern modules and move the 27 functions into them unchanged.
- Update all importers (2 production modules, 12 test modules).
- Delete the old module (no re-export shim) so there is one home per function.

## Constraints
- Pure reorganization: every function's body, signature, and docstring MUST stay identical; no logic changes.
- `validate_shell_security`'s parameter list and check order MUST NOT change (posture contract).
- Import-layer contract preserved (`uv run lint-imports`): the new modules stay within `mcp_servers.shell` and keep existing dependency directions.
- No public API change for the shell server's tools.

## Acceptance Criteria
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` no longer exists; each function has exactly one home module (`grep -rn "def <name>" scripts/mcp_servers/shell/` per moved function).
- All 14 importer files reference the new modules; `grep -rln shell_service_static_helpers scripts/ tests/` returns no hit.
- `uv run pytest tests/mcp_servers/shell/ tests/agent/test_tool_approval_preflight.py -q` passes with only import-path edits in the test files; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- The 12 test modules pass with import-path updates only — no assertion changes (behavior lock for a pure reorganization).
- `uv run mypy scripts/mcp_servers/shell/`, ruff, and `uv run python tools/run_validation_gates.py` pass.

## Documentation Impact
- None required: internal reorganization. If `docs/22_mcp/` describes the shell package's module layout, update only if such a description exists (check first; do not add implementation-location mappings per `skills/DESIGN.md`).

## Out of Scope
- Any logic, signature, or check-order change.
- Splitting other shell modules (`shell_models.py`, `subprocess_runner.py`).
- The 9-parameter surface of `validate_shell_security` (redesigning it is a separate concern).

## Dependencies
N/A: none — sibling check on 2026-12-24 found no open issue or in-flight plan touching the shell package's helper layout.

## Unresolved Questions
- Final module names and the resource-limits home: pick by which keeps the importers' diff smallest (`Needs confirmation`).
- Whether `docs/22_mcp/` contains a shell module-layout description that must follow the split (`Needs confirmation` — check before writing docs).

## AI Implementation Instruction
- Pure reorganization: move functions verbatim; change no body, signature, docstring, or check order.
- Update all importers in the same change; delete the old module rather than leaving a shim.
- Do not redesign `validate_shell_security`'s parameters or the posture check order.
- Run `uv run pytest tests/mcp_servers/shell/ -q` after the move; stop and report if any test needs an assertion change (that would mean behavior drifted).

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-142112
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`; new modules under `scripts/mcp_servers/shell/`; `scripts/mcp_servers/shell/shell_server.py`; `scripts/mcp_servers/shell/shell_execution_plan.py`; 12 test modules under `tests/`
# Split make_health_response into focused builders instead of one 144-line parameter-interacting function

## Priority
Medium

## Summary
`scripts/mcp_servers/health_response.py`'s `make_health_response` is a 144-line function with 8 parameters whose optional inputs interact through documented constraints (`declared_capabilities` requires `prerequisites`; `degraded_reasons` is read only with capabilities; `counts` only feeds a derivation). Split it into two focused builders — a plain dependency body and a capability/prerequisite body — or one builder over a validated spec object, so the constraint matrix moves from docstring prose into construction-time checks and the payload assembly stays readable.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-4.
- AST scan of `scripts/mcp_servers/health_response.py`: `make_health_response` spans lines 112-255, 144 lines, with 8 parameters (`deps`, `details`, `security`, `capabilities`, `degraded_reasons`, `prerequisites`, `counts`, `declared_capabilities`) (`Explicit in code`).
- The docstring (lines 134-156) states the interaction constraints: `degraded_reasons` is read only in certain combinations, `counts` feeds the `derive_readiness` derivation, `declared_capabilities` is "only accepted alongside prerequisites", and supplying declared names on a body without prerequisites is an error (`Explicit in code`).
- The constraints are enforced at runtime inside the function body: a `declared_capabilities` non-empty-str check and a `prerequisites is None` ValueError (lines 158-168), and a prerequisite-name collision check (lines 183-187) (`Explicit in code`).
- Readiness has two paths: with `prerequisites` (`derive_readiness` plus dependency and security conditions, lines 169-176) and without it (`Explicit in code`).
- Callers: `scripts/shared/security/startup_flow.py` is the production caller; behavior locks exist in `tests/mcp_servers/test_health_response.py` plus per-server health tests (`tests/mcp_servers/cicd/test_mcp_server_health_status.py`, `tests/mcp_servers/shell/test_readiness_agreement.py`, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, and others matched by `grep -rln health_response tests/`) (`Explicit in code`).

## Problem
One function carries three responsibilities — parameter validation, readiness derivation branching, and payload assembly — and its correctness depends on parameter combinations that only the docstring fully describes. Callers must know the interaction rules to use it, and a future caller can pass an invalid combination that fails only at runtime, deep inside the body.

## Reason for Change
Maintainability: the function is the shared health contract for every MCP server, its parameter set has grown to 8 with interaction rules, and the health endpoint shape is security-relevant (readiness gating). No behavior defect observed today (`N/A: no observed defect`); the risk is misuse and hard-to-review branching.

## Implementation Intent
- Choose one of two shapes (see Unresolved Questions): (a) two public builders — one for the plain dependency/security body, one for the capability/prerequisite body — or (b) one builder over a small spec dataclass whose construction validates the interaction rules.
- Move the interaction validation (declared-without-prerequisites, collision, empty-str) to the boundary where the spec/builder is constructed, keeping the same error types and messages so existing callers and tests see identical failures.
- Keep the readiness derivation (`derive_readiness` usage) and the payload field set byte-compatible; the JSON body MUST NOT change for any valid input.
- Production caller `scripts/shared/security/startup_flow.py` migrates to the chosen shape; the public name may remain a thin wrapper for compatibility if tests pin it (`Needs confirmation` — check `tests/mcp_servers/test_health_response.py` imports).

## Target Files or Areas
- `scripts/mcp_servers/health_response.py`
- `scripts/shared/security/startup_flow.py` (caller migration)
- `tests/mcp_servers/test_health_response.py` and per-server health tests (behavior lock)

## Required Changes
- Split the validation, derivation-branching, and payload-assembly responsibilities per the chosen shape.
- Keep all existing ValueError messages and conditions identical.
- Migrate the production caller; keep response JSON identical for every valid input.

## Constraints
- The health response JSON for any valid input MUST NOT change (field names, values, ordering as pinned by tests).
- The two readiness paths (with/without `prerequisites`) MUST both remain supported; the 2026-12-09 decision recorded in the docstring (a server that passes no prerequisites is unaffected) stays in force.
- Import-layer contract: `scripts/shared/` MUST NOT import from `mcp_servers` beyond what `startup_flow.py` already does — do not widen the dependency (`uv run lint-imports`).
- Behavior-preserving; existing tests are the lock.

## Acceptance Criteria
- `make_health_response` (or its replacement) is split so validation, derivation branching, and payload assembly are each in one place; the 144-line single-function shape is gone.
- Invalid combinations raise the same ValueError messages as today (pinned by existing tests, or by new unit tests if a combination is not yet pinned).
- Response JSON for every valid input is unchanged: `uv run pytest tests/mcp_servers/ -q` and the health-related integration tests pass without modification.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- `tests/mcp_servers/test_health_response.py` and the per-server health tests pass without modification (behavior lock).
- If an invalid parameter combination is not pinned by an existing test, add a unit test for it at the new validation boundary.
- `uv run mypy scripts/mcp_servers/health_response.py scripts/shared/security/startup_flow.py`, ruff, and `uv run python tools/run_validation_gates.py` pass.

## Documentation Impact
- None required in `docs/*.md`: internal refactor. The builder contracts belong in docstrings; do not add implementation-location mappings.

## Out of Scope
- The health contract members in `scripts/shared/mcp_health_contract.py` (separately tracked by the in-flight plan `plans/20261224-132455_mcphealth001_health-contract-member-pins.md` — coordinate, do not modify those members here).
- Changing readiness semantics, capability vocabulary, or the 2026-12-09 decision.
- Per-server health endpoint logic beyond the shared builder.

## Dependencies
- `plans/20261224-132455_mcphealth001_health-contract-member-pins.md` (related area, not a hard dependency: it pins members of `scripts/shared/mcp_health_contract.py` that this builder consumes; coordinate ordering so the two do not edit the same health surface simultaneously).

## Unresolved Questions
- Shape choice: two public builders vs one spec-object builder — pick by which keeps `startup_flow.py` and the tests simplest (`Needs confirmation`).
- Whether `tests/mcp_servers/test_health_response.py` imports `make_health_response` by name (which would force keeping the public name as a wrapper) (`Needs confirmation`).

## AI Implementation Instruction
- Behavior-preserving refactor: response JSON for valid inputs and every ValueError message for invalid inputs MUST stay identical.
- Do not modify `scripts/shared/mcp_health_contract.py` members (out of scope, separately tracked).
- Keep the import-layer contract: no new `shared` -> `mcp_servers` dependency.
- Run the health tests after each step; stop and report if a parameter combination's behavior cannot be preserved.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-141633
- **Related target files**: `scripts/mcp_servers/health_response.py`; `scripts/shared/security/startup_flow.py`; `tests/mcp_servers/test_health_response.py`; per-server health tests under `tests/mcp_servers/`
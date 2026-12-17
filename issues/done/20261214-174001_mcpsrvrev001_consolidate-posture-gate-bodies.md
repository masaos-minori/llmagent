# Consolidate the ten copies of the MCP server posture gate body

## Priority
High

## Summary
`_enforce_posture_gate()` is defined independently in all ten MCP server modules, and the bodies are the same eight lines with only the log label changed. Move the body into one shared helper in `scripts/shared/security/startup_flow.py`, keep each module's `_enforce_posture_gate()` wrapper (the base class and the tests depend on that name), and let each wrapper call the helper with its own logger and label.

## Background
The ten definitions (`rg -n "def _enforce_posture_gate" scripts` returns exactly ten):
- `scripts/mcp_servers/shell/shell_server.py:451`
- `scripts/mcp_servers/mdq/mdq_server.py:583`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:360`
- `scripts/mcp_servers/file/write_server.py:328`
- `scripts/mcp_servers/file/read_server.py:221`
- `scripts/mcp_servers/file/delete_server.py:329`
- `scripts/mcp_servers/web_search/web_search_server.py:455`
- `scripts/mcp_servers/cicd/cicd_server.py:497`
- `scripts/mcp_servers/git/git_server.py:619`
- `scripts/mcp_servers/github/github_server.py:399`

Two bodies side by side (`git_server.py:619-636` and `shell_server.py:451-468`) are identical except the docstring tail and the log label:
```
    if _security_posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in _security_posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error("git-mcp: security posture FAILED (%s) — refusing to bind", failed)
    raise SystemExit(1)
```
```
    ...
    logger.error("shell-mcp: security posture FAILED (%s) — refusing to bind", failed)
    raise SystemExit(1)
```
`rag_pipeline_server.py:360-381` is the same code with a longer docstring and a multi-line `logger.error(` call.

Each module also holds its own posture global that the gate reads:
`shell_server.py:156`, `mdq_server.py:100` (built by `build_mdq_posture(...)` rather than `_build_security_posture()`), `git_server.py:133`, `rag_pipeline_server.py:91`, `github_server.py:141`, `file/read_server.py:93`, `file/delete_server.py:111`, `file/write_server.py:109`, `cicd_server.py:150`, `web_search_server.py:103` - all typed `_security_posture: SecurityPosture`. `_build_security_posture` itself is defined in nine of the ten modules (`rg -n "def _build_security_posture" scripts` returns nine; mdq is the exception).

Call sites (eleven): one per module in the direct `if __name__ == "__main__"` start path (`shell_server.py:470`, `git_server.py:639`, `github_server.py:419`, `cicd_server.py:517`, `web_search_server.py:477`, `mdq_server.py:604`, `file/read_server.py:243`, `file/write_server.py:350`, `file/delete_server.py:351`, `rag_pipeline_server.py:385`) plus `rag_pipeline_server.py:116` inside the server lifespan, whose docstring states it is "Called at the start of the server lifespan (every launch path) and again before `run_http()` in the direct start path."

The base class depends on the name existing per module: `scripts/mcp_servers/server.py:357` documents that it "Resolves `_enforce_posture_gate` from the module named in `app_module`", `:378` performs `gate = getattr(module, "_enforce_posture_gate", None)`, and `:381` raises `f"{module_name} defines no _enforce_posture_gate; refusing to start"`.

The tests depend on both the name and the module global: `tests/mcp_servers/test_posture_gate_start_path.py:66` asserts `callable(importlib.import_module(module_name)._enforce_posture_gate)` for all ten modules (`_SERVERS` lists all ten), `:82` expects `RuntimeError` matching `_enforce_posture_gate` when a module lacks it, and the tests monkeypatch the global (`monkeypatch.setattr(module, "_security_posture", _FAILED)` at `:39`). Per-server tests call the module function directly: `tests/mcp_servers/git/test_git_health_posture.py:128,149`, `shell/test_shell_health_posture.py:406,449,481,549`, `web_search/test_web_search_health_posture.py:151,178,188`, `github/test_github_health_posture.py:202,232,264`, `cicd/test_cicd_health_posture.py:258,308`, `mdq/test_mdq_health_posture.py:75,101,139`, `rag_pipeline/test_rag_pipeline_health_posture.py:177`, and the four `tests/mcp_servers/file/test_file_*health_posture.py` files.
(`shared/security/startup_flow.py` (9611 B) is already "the one startup-validation ordering every MCP server runs" per its own module docstring at line 1.)
(Explicit in code, Confidence: High.)

## Problem
The gate is the fail-closed boundary that decides whether an MCP process binds a socket at all. `registry/manifests/component_mandatoriness.yaml` states that role per server - for example "Removes files; fail-closed prevents destructive loss on posture failure" (`:29`) and "Performs git operations; fail-closed prevents source-control changes on posture failure" (`:72-73`). A security boundary that exists in ten copies is a boundary that can drift ten ways, and the copies already differ in the only respect that carries information: the docstrings each add a different explanation of what must not be logged ("configured repository roots are sensitive paths" in `git_server.py:625`, "database paths, the extension path, and the internal service hosts are excluded" in `rag_pipeline_server.py:369`), while the executable rule is stated nowhere centrally.

The concrete drift risk is the `validated` field. Every copy re-states the same "reads only `validated`, `ready` is derived in `make_health_response()`" rule in prose. If the posture contract ever adds a condition that must block binding - for example a check whose `status` is neither `OK` nor `FAILED` - the fix must be applied ten times, and a missed copy fails open silently: the server binds, and `/health` may still report `ready: false`. `issues/done/20261029-012525_ebrev003_serverbase-posture-gate-outside-try.md` already records one correction of where the gate is invoked relative to the `try` block; that is exactly the class of change that must reach all ten sites at once.

Ten copies also mean ten docstrings to keep consistent with the posture contract (`shared/security/posture_contract.py`, 9218 B), and no single place where a reader can learn what refusing to bind means.

## Reason for Change
This is the largest duplication in the MCP-server batch: 10 near-identical copies of a security boundary, versus one helper. Consolidation keeps every externally observable property - the module-level function name, the module global it reads, the `SystemExit(1)` semantics, the log label per server, and the gate's position before binding - while removing nine copies of the rule. The batch's other items are single-site hygiene; this one reduces the number of places a security decision can be wrong.

## Implementation Intent
Add one helper next to the startup ordering that already lives in `shared/security/startup_flow.py`:
- `enforce_posture_gate(posture: SecurityPosture, logger: Logger, label: str) -> None` that performs the `validated` test, builds the `check_id:reason_code` list, logs `"<label>: security posture FAILED (%s) — refusing to bind"`, and raises `SystemExit(1)`.
- In each of the ten modules, keep `def _enforce_posture_gate() -> None:` and reduce its body to `enforce_posture_gate(_security_posture, logger, "git-mcp")` (with the module's own label).
- Move the "reads only `validated`" and "the log line carries check ids and reason codes only" wording into the helper's docstring, and keep each module's sensitive-path note as a one-line comment where it is specific to that server (repository roots, database paths, service hosts).
- Do not fold `_build_security_posture()` into the same change: nine builder bodies differ per server by config type and checked dependencies, which is a separate decision (`mdq_server.py:100` already uses a different factory name, `build_mdq_posture`).

## Target Files or Areas
- `scripts/shared/security/startup_flow.py` (new helper)
- the ten `_enforce_posture_gate` definitions listed in Background
- `scripts/mcp_servers/server.py` (lines 357-381, the lookup; expected to stay unchanged)

## Required Changes
- One executable copy of the gate rule, in `shared/security/`.
- Each server module keeps a `_enforce_posture_gate()` wrapper with no arguments that reads its own `_security_posture` global and raises `SystemExit(1)` on failure.
- The per-server log label must stay identical, because tests and operators grep those strings.

## Constraints
- Fail-closed semantics must not change: `SystemExit(1)` (not `RuntimeError`, not a logged warning) and raised outside any `try` that could swallow it (`issues/done/20261029-012525_ebrev003_serverbase-posture-gate-outside-try.md`).
- Gate position must not change: before uvicorn bind in the direct start path, and at the start of the lifespan for `rag_pipeline_server.py` (which calls it twice, `:116` and `:385`).
- `MCPServer`'s `getattr(module, "_enforce_posture_gate", None)` lookup and the "refusing to start" `RuntimeError` (`server.py:378-381`) must keep working; a helper-only design that removes the per-module function breaks `test_posture_gate_start_path.py:66,82`.
- Tests monkeypatch the module global `_security_posture` (`test_posture_gate_start_path.py:39`) and call the module function; the wrapper must read the global at call time rather than capturing it at import time, or those tests stop seeing the patch.
- `shared/` is a leaf package (`.importlinter` contract `shared must not import from agent, mcp_servers, rag, or db`): the helper may take `SecurityPosture` (from `shared.security.posture_contract`) and a logger, and must not import any `mcp_servers` module. `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept / 0 broken.
- Do not weaken the log-content rule: check ids and reason codes only, never configured paths, tokens, or hosts.
- `shared/security/startup_flow.py` is 9611 B and the `scripts/` gate is 32768 B (`tools/check_module_size.py:43`), so the helper fits, but `uv run python tools/check_module_size.py` must stay ALL OK.
- Do not change `SecurityPosture`, `SecurityCheckStatus`, or the reason-code vocabulary in `shared/security/posture_contract.py` / `result_dto.py`.

## Acceptance Criteria
- `rg -c "if _security_posture.validated" scripts` reports ten wrappers that no longer contain the join/log/raise body, and `rg -n "def enforce_posture_gate" scripts/shared/security/startup_flow.py` reports one definition.
- `rg -n "raise SystemExit\(1\)" scripts/mcp_servers` no longer matches inside the ten gate bodies (the raise lives in the helper), while `rg -n "def _enforce_posture_gate" scripts/mcp_servers` still returns ten.
- The ten log labels are unchanged: `rg -n "security posture FAILED" scripts` still produces one line per server with the same `<server>-mcp:` prefix.
- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` passes unchanged, and `uv run pytest tests/mcp_servers -k posture` passes unchanged.
- `uv run python tools/check_module_size.py` ALL OK, `uv run mypy scripts` and `uv run ruff check scripts` clean with no new suppression, `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken.

## Testing Expectations
- Run `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` first: it is the contract that every launch path runs the gate and that a module without it refuses to start.
- Then `uv run pytest tests/mcp_servers -k posture`, then `uv run pytest tests/mcp_servers`, then `uv run pytest tests/integration/test_production_security_regression.py`.
- Drift proof: after the change, temporarily make the helper treat an unknown check status as failed in a scratch copy and confirm all ten servers' posture tests see the behavior change at once - that is the proof the rule is now single-sourced.
- `uv run mypy scripts/shared/security`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents startup modes and the posture gate; check it for a statement that each server implements its own gate and update it to name the shared helper. `registry/manifests/component_mandatoriness.yaml` records each server's fail-closed `safety_role` and is expected to stay unchanged (the role is per server, not per implementation). If `docs/23_agent/agent_14_reference-api-subpackages-generated.md` or the MCP reference tables carry a row for a gate helper, regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` and then `--check`. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for each document actually edited (`rules/tool-gates.md`).

## Out of Scope
- `_build_security_posture()`'s nine bodies and `mdq_server.py`'s `build_mdq_posture` factory.
- Where the gate is called relative to the `try` block (settled by `issues/done/20261029-012525_ebrev003_serverbase-posture-gate-outside-try.md`).
- `/health` payload construction (`scripts/mcp_servers/health_response.py`) and the `ready` derivation.
- The `_FastAPIApp` cast in the same ten server modules (`issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`).
- Agent-side startup posture validation (`scripts/agent/startup_validation.py`).

## Dependencies
- Independent of the other `mcpsrvrev` items, but it edits all ten server modules, so it must not land in the same commit as `mcpsrvrev011` (auth wiring in the same files) or `mcpsrvrev015` (logger literals in the same files).
- No dependency on the agent-side posture code.

## Unresolved Questions
- Needs confirmation: whether the maintainer wants the gate helper in `shared/security/startup_flow.py` or in a new small module next to `posture_contract.py`. The startup-flow module's docstring claims it owns "the one startup-validation ordering every MCP server runs", which argues for putting the gate there (`不明` which the maintainer prefers).
- Needs confirmation: whether keeping the ten zero-argument wrappers is acceptable as a permanent design, or whether the base class should eventually call the shared helper directly and the per-module functions should become thin shims only for tests. Removing the wrappers breaks `test_posture_gate_start_path.py:66,82` and `server.py:378-381` (`不明` intended end state).
- Needs confirmation: whether the per-server sensitive-path notes in the gate docstrings are meant to stay per server (they name what that server must not log) or be centralised as one list (`不明`).

## AI Implementation Instruction
Add one shared `enforce_posture_gate(posture, logger, label)` helper, reduce each of the ten bodies to a call to it, and keep the wrapper names, the module globals, the labels, and the `SystemExit(1)` semantics untouched. Run `tests/mcp_servers/test_posture_gate_start_path.py` first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174001
- **Related target files**: `scripts/shared/security/startup_flow.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/test_posture_gate_start_path.py`

## Goal

Give `MCPServer.mcp_tools` a real typed default (`mcp_tools: list[McpTool] = []`) with a comment
that names its real role, and replace the four `getattr(self, "mcp_tools", ())` bootstrap reads in
`run_http()` with direct `self.mcp_tools` reads at `scripts/mcp_servers/server.py` (mcpsrvrev012 REQ-001, REQ-002,
REQ-003, REQ-005).

## Scope
**Release unit**: server.py + test_startup.py

Commit the two Scope paths of this Plan in one commit (Plan `## Release units`): the direct reads
require the default to exist, and the sibling test pins the default added in the same edit. This
document covers `server.py`; `tests/agent/test_startup.py` is covered by this Plan's sibling
procedure document (document seq 01 here).

- In scope (this document): the declaration rewrite at `:276` and the four direct reads at
  `:411`/`:412`/`:430`/`:431` in `scripts/mcp_servers/server.py`.
- Out of this document: the new test, and every other line of `scripts/mcp_servers/server.py`.

## Assumptions

- Anchors revalidated at HEAD `ea163c7ab` (Plan Assumptions revalidation note); locate every edit by
  token, not by line number: the declaration is the lone class-body line
  `mcp_tools: list[McpTool]  # tool definitions (retained for subclass reference)`, and each guarded
  read is the exact argument text `getattr(self, "mcp_tools", ())` inside its call (Plan
  Implementation Target Files row carries the revalidated line numbers).
- `MCPServer` is a plain class (not a dataclass) and has no `__init__` parameters; the class-level
  `= []` default becomes an inherited attribute readable on the base class — runtime-verified today
  to raise `AttributeError`, which is the gap this Plan closes (Plan Background).
- The four consumers (`control_api.py:100`, `audit_reconciler.py:176-179`, `dispatch.py:214`,
  `execution_context.py:63-65`) accept `list[McpTool]` unchanged; their documented empty-input
  fail-safes stay the safety net for a server with an empty `TOOL_LIST` (Plan Out-of-Scope).

## Design decisions

- Real inherited attribute with a default (Plan Assumptions Q1, UNK-01): the four `run_http()` reads
  already treat `mcp_tools` as the policy source; an abstract declaration would contradict the
  fail-closed Constraint that empty input must stay legal.
- `list[McpTool] = []` (Plan Assumptions Q2, UNK-02): the Plan's probe-verified form; no mutation of
  `mcp_tools` exists anywhere in `scripts/` (Plan Constraint sweep), every subclass override is
  `mcp_tools = TOOL_LIST` with `TOOL_LIST` a `list[McpTool]`, so mypy class-variable override
  checking passes. Recorded for owner override in UNK-02.
- Direct reads in place (Plan Design decision 3): only the lookup mechanism changes; call order, the
  `audout002` ordering comment (`:405-410`), the audit-client block, and the
  `self._enforce_startup_posture_gate()` call (`:433`) stay byte-identical.

## Alternatives considered

- `Sequence[McpTool] = ()`: rejected for this Plan — a one-line variant plus test-assertion change,
  recorded in UNK-02 for an owner who prefers immutability.
- Abstract declaration (raising when a subclass forgets `mcp_tools`): rejected — contradicts the
  fail-closed empty-input Constraint and would break `test_startup.py`/`test_config_permission_cross_server.py`
  subclasses that set it explicitly (Plan Assumptions Q1).
- Keeping the `getattr(..., ())` guards: rejected — four `Any`-typed feeds is the problem this Plan
  removes (Plan Problem).

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
1. Rewrite the declaration line
   `mcp_tools: list[McpTool]  # tool definitions (retained for subclass reference)` as
   `mcp_tools: list[McpTool] = []  # tool definitions; every server overrides with its TOOL_LIST`
   (REQ-001, REQ-003).
2. Replace each of the four arguments `getattr(self, "mcp_tools", ())` with `self.mcp_tools` at
   `:411` (`configure_reconciliation_policies`), `:412` (`register_audit_reconcilers`), `:430`
   (`configure_tool_retry_policies`), `:431` (`configure_tool_preview_capabilities`), keeping every
   surrounding line byte-identical (REQ-002).
3. Change nothing else in `scripts/mcp_servers/server.py`. Sweep: `rg -n "getattr\(self, \"mcp_tools\"" scripts/mcp_servers/server.py` empty;
   `rg -n "mcp_tools" scripts/mcp_servers/server.py` shows the declaration with `= []`, the rewritten comment, and four
   `self.mcp_tools` reads (AC-1).
### Method
One declaration edit plus four argument substitutions in one module; no logic, docstring, or
signature changes.
### Details

- The four registries now receive a mypy-checked `list[McpTool]` instead of an `Any`-typed guard
  result: a mistyped future `TOOL_LIST` becomes an error at `server.py`, not inside a registry
  (Plan Validation quality analysis).
- The rewritten comment names the attribute's real role (the per-server policy source each module
  overrides with its `TOOL_LIST`), removing the stale "retained for subclass reference" wording
  (REQ-003).

## Compatibility considerations

- Startup behavior, registry contents, `/health`, auth, and `/v1/tools` output are unchanged; the ten
  `mcp_tools = TOOL_LIST` overrides shadow the default exactly as before (Plan Operational
  dependency inspection).
- `deploy/deploy.sh` rsyncs `scripts/`; the agent and MCP servers must restart after deploy to load
  the updated module, with no behavior change.
- `scripts/mcp_servers/server.py` is 22509 B at revalidation HEAD, well under the 32768 B `check_module_size.py` limit; the
  net edit is a few dozen bytes (REQ-005).

## Security considerations

- N/A: the fail-closed startup posture gate and config isolation live elsewhere in `scripts/mcp_servers/server.py` and stay
  byte-identical (Plan Out-of-Scope).

## Rollback considerations

- N/A: revert the single 012 commit; reverting only this file would break the release unit (direct
  reads without the default, or an unpinned default) by design (Plan Release units).

## Validation plan

- Scoped: `rg -n "getattr\(self, \"mcp_tools\"" scripts/mcp_servers/server.py` empty;
  `PYTHONPATH=scripts uv run python -c "from mcp_servers.server import MCPServer; print(MCPServer.mcp_tools)"`
  prints `[]`; `uv run mypy scripts/mcp_servers/server.py` clean (the ten subclass `list` overrides re-checked as
  class-variable overrides); `uv run ruff check scripts/mcp_servers/server.py` clean (AC-1, AC-2, AC-4).
- With the sibling test edited: `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py -q`
  (18 + 5 collected), and the AC-5 mutation check (temporarily delete `= []`, confirm the new test
  fails, revert).
- Batch gates at end of the release unit (run once for the unit): `uv run mypy scripts`, `uv run
  ruff check scripts tests`, `uv run python tools/check_module_size.py`, `uv run python
  tools/check_docstrings.py`, `uv run pytest tests/mcp_servers -k "posture or startup or reconcil or
  retry or preview"` (412 collected), `uv run pytest tests/mcp_servers`, the full marker-filtered
  suite, and `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `scripts/mcp_servers/server.py` declares `mcp_tools: list[McpTool] = []` with the rewritten comment and contains no
  `getattr(self, "mcp_tools"` occurrence (REQ-001, REQ-002, REQ-003).
- `git diff scripts/mcp_servers` lists only `scripts/mcp_servers/server.py`; the four consumers, the ten `mcp_tools =
  TOOL_LIST` lines, `docs/`, and `tools/check_docstrings_baseline.txt` show no diff (AC-3, AC-4).

## Out of Scope

- `tests/agent/test_startup.py` (this Plan's sibling procedure document).
- The four consumers, the ten `mcp_tools = TOOL_LIST` assignments, the `audout002` comment, the
  posture gate call, the posture getattr at `:315`, the `_FastAPIApp` protocol/casts (Plan
  Out-of-Scope); dataclass/abc enforcement and renaming (Plan Out-of-Scope).
- Any doc edit: `docs/22_mcp/mcp_07_tool_schema_export_policy.md:32` stays accurate (Plan
  Documentation Impact).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-212441 | 20261217-212441 | Rewrote the mcp_tools declaration at :276 with the empty-list default and new comment and replaced the four getattr guards at :411 :412 :430 :431 with direct self.mcp_tools reads |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: the test change is the sibling procedure document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-212441 | 20261217-212441 | Scoped validation 2026-12-17: getattr sweep empty, base default prints [], mypy ruff check_module_size check_docstrings clean, consumer and baseline diffs empty |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-001 to REQ-005
- **Source issue**: `issues/20261214-174012_mcpsrvrev012_declare-mcp-tools-attribute.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-084210_mcpsrvrev012_declare-mcp-tools-attribute.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-203103
- **Related target files**: `scripts/mcp_servers/server.py`

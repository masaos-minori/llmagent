# Type the status probe's server config parameter

## Priority
Medium

## Summary
`McpStatusService._probe_single_server_with_interpretation()` declares `cfg: Any` while its body reads six attributes of the concrete config object (`auth_token`, `url`, `auth_headers()`, `transport`, `startup_mode`, `role`, `is_disabled`) and its only caller passes the value from `ctx.cfg.mcp.mcp_servers`, which is `dict[str, McpServerConfig]`. Replacing `Any` with `McpServerConfig` restores attribute checking at a probe that builds user-visible `/mcp status` rows.

## Background
- `scripts/agent/services/mcp_status.py:134-142`:
  ```
  async def _probe_single_server_with_interpretation(
      self,
      probe: httpx.AsyncClient,
      ctx: AgentContext,
      key: str,
      cfg: Any,
      *,
      timeout_sec: float | None = None,
  ) -> McpProbeResult:
  ```
  `rg -n "cfg: Any" scripts/agent/services/mcp_status.py` returns exactly one match (line 139) - the rest of the file types its parameters.
- The only production caller: `mcp_status.py:123-130` inside `probe_all()`:
  ```
  for key, cfg in ctx.cfg.mcp.mcp_servers.items():
      effective_timeout = get_effective_health_timeout(cfg)
      ...
      result = await self._probe_single_server_with_interpretation(
          probe, ctx, key, cfg, timeout_sec=effective_timeout
      )
  ```
  and `scripts/agent/config_dataclasses.py:325` declares `mcp_servers: dict[str, McpServerConfig] = field(default_factory=dict)`.
- The config class is `scripts/shared/mcp_config.py:100` `class McpServerConfig`, with `transport: TransportType`, `url: str`, `startup_mode: StartupMode`, `auth_token: str`, `role: str`, `def auth_headers(self) -> dict[str, str]` at `mcp_config.py:134`, and `@property def is_disabled(self) -> bool` at `mcp_config.py:129-132` ("Whether this server is currently disabled (startup_mode=NONE)"). Every attribute the probe reads is declared on the class.
- Attributes the method actually reads: `cfg.auth_token` (line 148), `cfg.url` and `cfg.auth_headers()` (lines 167-168), `cfg.transport` and `cfg.startup_mode` (lines 207-208), `cfg.role` (line 211), `cfg.transport` again in the `redact_url(...)` conditional (line 217), and `cfg.is_disabled` (line 235).
- The module already imports from that module: `mcp_status.py:14` `from shared.mcp_config import TransportType, get_effective_health_timeout`, and it has a `TYPE_CHECKING` block at lines 28-30. `from __future__ import annotations` is present (line 6), so the annotation can be added to the `TYPE_CHECKING` block without a runtime import.
- `Any` is otherwise unused in this file's signatures (`rg -n ": Any" scripts/agent/services/mcp_status.py` shows only line 139).
(Explicit in code, Confidence: High.)

## Problem
The probe is where the `/mcp status` row is assembled: it maps `transport`, `startup_mode`, `role`, and the redacted URL into `McpProbeResult`. Declaring the parameter `Any` means mypy stops verifying every one of those reads, so a renamed field, a type change (for example `startup_mode` becoming a string), or a new required field on `McpServerConfig` produces no static error here - only a runtime failure in a status command, in a code path that is wrapped in `except McpProbeError` handling and degrades to a status row rather than a traceback.

The `Any` is also inconsistent with its own context: the caller loop types `cfg` correctly through `config_dataclasses.py:325`, and the same file types `probe`, `ctx`, and `key`. The widening happens at exactly one parameter, which reads as a leftover from an earlier signature change rather than a deliberate escape hatch, and nothing in the file explains it.

There is a concrete safety consequence in this method: `cfg.transport == TransportType.HTTP` (line 217) is compared against an imported enum. If `transport` stopped being `TransportType`, the comparison would silently become always-false and the row would show an empty endpoint. Static typing is the only place that comparison is checked.

## Reason for Change
The MCP-call batch's typing items are cheap and independent, and this is the only one where the missing type guards user-visible output rather than an internal helper (`mcprev002` guards construction, `mcprev007` removes a cast that is already redundant). It also removes the batch's only `Any` parameter, which matters because `rules/coding.md` type-safety guidance treats `Any` at a data boundary as the thing to fix first.

## Implementation Intent
Type the parameter and keep the change to that:
- Add `McpServerConfig` to the existing `TYPE_CHECKING` import block (`mcp_status.py:28-30`) or to the runtime import at line 14, and change `cfg: Any` to `cfg: McpServerConfig`.
- Confirm mypy reports no new error at the attribute reads (it should report none, because the concrete class declares them all).
- Check the sibling probe helpers for the same pattern (`_resolve_health_state`, `get_effective_health_timeout` call sites) and confirm none of them need the same treatment; do not type unrelated parameters in the same change.

## Target Files or Areas
- `scripts/agent/services/mcp_status.py` (`_probe_single_server_with_interpretation`, lines 134-142)

## Required Changes
- Replace `cfg: Any` with `cfg: McpServerConfig`.
- Import `McpServerConfig` in the file (prefer the `TYPE_CHECKING` block, since annotations are postponed).
- Leave every attribute read, the return value, and the log strings unchanged.

## Constraints
- No behavior change: the probe's output fields (`transport`, `startup_mode`, `role`, `endpoint`, `static_visibility`) must remain identical; if typing reveals a genuine attribute mismatch, stop and report it rather than adjusting the read to satisfy mypy.
- `McpServerConfig` is a `shared/` dataclass (`shared/mcp_config.py:100`); `agent -> shared` is an existing permitted edge and `mcp_status.py` already imports from that module. The `.importlinter` contract `No agent module imports MCP server config models` forbids only `mcp_servers.shell.shell_models`, `mcp_servers.git.git_models`, `mcp_servers.github.github_models_config`, `mcp_servers.cicd.cicd_models` (`.importlinter:84-93`), so the shared dataclass is legal; `PYTHONPATH=scripts uv run lint-imports` must stay at 10 kept / 0 broken.
- Do not replace `Any` with a new Protocol for the config: the concrete class is already the caller's type, and a Protocol here would add an abstraction with one implementation.
- Do not add `# type: ignore` to make the change pass; if a read needs one, the read is the finding (`rules/coding.md:42`).
- `Any` import may become unused: ruff must stay clean (`F401` on an unused `Any` import at `mcp_status.py:11`).

## Acceptance Criteria
- `rg -n "cfg: Any" scripts/agent/services/mcp_status.py` returns no match, and `rg -n ": Any" scripts/agent/services/mcp_status.py` shows no remaining `Any`-typed parameter in that file.
- `uv run mypy scripts/agent/services` passes with no new suppression, and `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match.
- `uv run pytest tests/agent/services -k "status or probe"` then `uv run pytest tests/agent` pass unchanged.
- `uv run ruff check scripts/agent/services` is clean (including no unused `Any` import).

## Testing Expectations
- Run `uv run pytest tests/agent/services -k "mcp_status or probe"` first, then `uv run pytest tests/agent/services`, then `uv run pytest tests/agent`.
- Static proof: after the change, temporarily rename a read (for example `cfg.role` to `cfg.roe`) in a scratch copy and confirm mypy reports the missing attribute - this proves the parameter is now checked.
- `uv run mypy scripts/agent/services`, `uv run ruff check scripts/agent/services`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` and `docs/23_agent/agent_06_*/` MCP-status chapters describe the probe's fields in behavior terms and do not name `Any` or the parameter list, so no prose change is expected. The generated reference table (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`) renders manifest signatures for public API; `_probe_single_server_with_interpretation` is a private method, so regeneration should be a no-op - verify with `uv run python tools/generate_reference_table.py --check`. Run the doc gates in `rules/tool-gates.md` only for a document actually edited.

## Out of Scope
- Deleting `_get_http_status()` (`issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md`) and the redundant `cast()` (`issues/20261214-141007_mcprev007_delete-redundant-health-cast.md`), which edit the same file.
- The defensive `getattr(lifecycle, "get_process_snapshot", None)` in the same method body (`issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md`).
- `McpServerConfig`'s own field set, defaults, or validation.
- `/mcp status` rendering, owned by `issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md`.

## Dependencies
- Sequence after `issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md` if both land, so the deletion does not shift line numbers under this edit; otherwise order is free.
- No dependency on `issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md` (command renderers) - this issue changes no rendered value.

## Unresolved Questions
- Needs confirmation: whether `cfg: Any` was introduced to let a test fake pass a looser object. `rg -n "_probe_single_server_with_interpretation" tests` returns no match, which suggests no test reaches this signature directly (`不明`).
- Needs confirmation: whether `cfg.is_disabled` is a declared property of `McpServerConfig` or computed elsewhere; `rg -n "is_disabled" scripts/shared/mcp_config.py` was not inspected field by field in this review, and if `is_disabled` is not on the class the typing change will surface a real defect (`不明`).

## AI Implementation Instruction
Change the annotation and the import. Run mypy. If mypy reports an error at any `cfg.*` read, stop and report the read and what the config class actually declares instead of changing the read.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141003
- **Related target files**: `scripts/agent/services/mcp_status.py`, `scripts/shared/mcp_config.py`, `scripts/agent/config_dataclasses.py`

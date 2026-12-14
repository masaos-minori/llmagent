# Drop the defensive lifecycle snapshot getattr and type the snapshot

## Priority
Medium

## Summary
`McpStatusService` reaches the process snapshot through `getattr(lifecycle, "get_process_snapshot", None)` even though `LifecycleManagerProtocol` declares that method, and then reads `snapshot.get("termination_outcome")` out of a bare `dict`. Meanwhile a typed accessor exists - `get_process_info()` returning `ProcessInfoSnapshot` - but the protocol does not declare it, so the status service cannot reach it. Declare the typed accessor on the protocol, read the field by name, and delete the `getattr` fallback.

## Background
- The consumer: `scripts/agent/services/mcp_status.py:172-183`
  ```
  lifecycle = ctx.services_required.lifecycle
  lifecycle_state = lifecycle.get_transport_state(key).value
  snapshot_fn = getattr(lifecycle, "get_process_snapshot", None)
  snapshot = snapshot_fn(key) if snapshot_fn is not None else None
  ...
  termination_outcome = (
      snapshot.get("termination_outcome") if snapshot is not None else None
  )
  ```
  and `mcp_status.py:227` `last_shutdown_result=termination_outcome or "",`.
- `ctx.services_required.lifecycle` is typed: `scripts/agent/context.py:360` declares the `AppServices.__init__` parameter `lifecycle: LifecycleManagerProtocol`, `context.py:381` assigns `self.lifecycle = lifecycle`, and `context.py:443` `services_required` returns `AppServices`. `get_transport_state` is called directly on the same object one line above the `getattr`, so the code already trusts the protocol everywhere except here.
- The protocol declares the method: `scripts/agent/lifecycle_protocol.py:104-106`
  ```
  def get_process_snapshot(self, server_key: str) -> dict | None:
      """Return process snapshot dict for a managed subprocess server, or None."""
      ...
  ```
  `LifecycleManagerProtocol` is `@runtime_checkable` (`lifecycle_protocol.py:26`), and its implementations are `_ServerLifecycleRouter` (`agent/lifecycle_router.py:143-145`) and `_SubprocessLifecycleManager` (`lifecycle_router.py:390-392`), each of which delegates to the low-level manager.
- A typed accessor already exists and is not on the protocol: `scripts/agent/http_lifecycle.py:232-234` `def get_process_info(self, server_key: str) -> ProcessInfoSnapshot | None:` and `scripts/agent/lifecycle_router.py:159-161` (same signature, "delegates"), built by `_build_snapshot()` (`http_lifecycle.py:201-230`) which returns `ProcessInfoSnapshot(... termination_outcome=(record.last_outcome.value if record.last_outcome is not None else None))`.
- The dict version is `asdict()` of the same object: `http_lifecycle.py:236-241` `def get_process_snapshot(...) -> dict | None: ... return asdict(snap)`.
- `ProcessInfoSnapshot` is a frozen dataclass in `scripts/agent/services/models.py:35-51` with `termination_outcome: str | None = None`; `mcp_status.py:22` already imports `McpProbeResult` from that module, so the typed snapshot is one import away.
- `get_process_snapshot()`'s only production call site is the `getattr` line above: `rg -n "get_process_snapshot\(" scripts tests` shows the definitions at `http_lifecycle.py:236`, `lifecycle_router.py:143,390`, `lifecycle_protocol.py:104`, plus tests only (`tests/agent/test_http_lifecycle_integration.py:609,619,1842`, `tests/agent/test_http_lifecycle.py:541`, `tests/agent/test_lifecycle.py:1561,1695`). By contrast `get_process_info()` is asserted by `tests/agent/test_http_lifecycle_integration.py:622-640,1823-1827` and `tests/agent/test_lifecycle.py:1630-1702`.
- `rg -n "cast\(" scripts/agent/services/mcp_status.py` (one, see `mcprev007`) and `rg -n "getattr\(" scripts/agent/services/mcp_status.py` (this one) are the file's two type escape hatches.
(`lifecycle_protocol.py` is 4308 B. Explicit in code, Confidence: High.)

## Problem
The `getattr` fallback is a runtime guard against a method the static contract guarantees. `AppServices` requires a non-`None` `lifecycle` (`context.py:369-380` raises `RuntimeError` for a required service that is `None`) and its type is the protocol, which declares `get_process_snapshot`. So `snapshot_fn is None` is a state the type system already excludes, and the code pays for it with a two-line dance and an `Optional`-of-callable the reader must reason about for no benefit.

The `dict` return is the more costly half. `get_process_snapshot()` throws away the type of `ProcessInfoSnapshot` via `asdict()`, so `snapshot.get("termination_outcome")` is an untyped `Any` flowing into `McpProbeResult.last_shutdown_result` (a user-visible `/mcp status` field). Rename a field on the dataclass, or change `termination_outcome` from `str | None` to the `TerminationOutcome` enum (which `lifecycle_protocol.py:20` already imports), and no static check at the consumer notices: the string key lookup silently yields `None`, and `mcp_status.py:227`'s `or ""` converts that into an empty cell that reads as "no shutdown happened".

Keeping both accessors also splits the same snapshot two ways - typed for tests, lossy for the one production consumer - and the protocol's declared surface (only the dict form) is what pushes the consumer to the lossy one. That is backwards: the protocol declares the weaker shape, so the manager must publish the weaker shape.

## Reason for Change
`mcp_status.py` is the batch's most-edited file (`mcprev001`, `mcprev003`, `mcprev007`), and this is the change that makes the rest of that file's typing meaningful: the probe row is assembled from three sources (health probe, lifecycle state, process snapshot) and today only the lifecycle-state read is checked. It also retires the lossy accessor's only reason to exist, which is the batch's clearest "typed accessor exists, dict accessor survives" duplication.

## Implementation Intent
Type the read instead of guarding it:
- Add `get_process_info(self, server_key: str) -> ProcessInfoSnapshot | None` to `LifecycleManagerProtocol` (`agent/lifecycle_protocol.py`), next to `get_process_snapshot`.
- In `mcp_status.py`, replace the `getattr` dance with `snapshot = lifecycle.get_process_info(key)` and read `snapshot.termination_outcome if snapshot is not None else None`. Import `ProcessInfoSnapshot` from `agent.services.models` (line 22's import already reaches that module).
- Then decide the dict accessor's fate: if no consumer remains, delete `get_process_snapshot()` from `http_lifecycle.py`, `lifecycle_router.py` (both implementations) and the protocol, and move the tests that assert it (`tests/agent/test_http_lifecycle_integration.py:609,619,1842`, `tests/agent/test_lifecycle.py:1561,1695`, `tests/agent/test_http_lifecycle.py:541`) onto `get_process_info()`. If the dict form is kept as a public serialization surface, record that reason in its docstring and keep the protocol declaration; do not leave it undeclared.
- Keep `McpProbeResult.last_shutdown_result` as `str` and keep the `or ""` normalization.

## Target Files or Areas
- `scripts/agent/services/mcp_status.py` (lines 172-183, 227)
- `scripts/agent/lifecycle_protocol.py` (`LifecycleManagerProtocol`, around lines 82-108)
- `scripts/agent/http_lifecycle.py` (`get_process_snapshot`, lines 236-241; `get_process_info`, lines 232-234)
- `scripts/agent/lifecycle_router.py` (lines 143-145, 159-161, 390-392)
- `scripts/agent/services/models.py` (`ProcessInfoSnapshot`, lines 35-51; `McpProbeResult.termination_outcome`, line 51)
- tests named in Background for `get_process_snapshot` and `get_process_info`

## Required Changes
- Declare the typed accessor on the protocol and use it at the consumer.
- Remove the `getattr(...)` fallback in `mcp_status.py`.
- Either delete the dict accessor and its delegations, or document why both accessors exist. Pick one; the current state (dict declared, typed undeclared) is the state being rejected.
- Keep the produced `/mcp status` values identical.

## Constraints
- No behavior change in `/mcp status`: the row's `last_shutdown_result` must show the same string for the same underlying `record.last_outcome`, and `""` when there is no snapshot or no recorded outcome. If typing reveals that `termination_outcome` is sometimes an enum rather than a string, stop and report it rather than coercing at the consumer.
- The protocol is `runtime_checkable` and implemented by three classes (`_ServerLifecycleRouter`, `_SubprocessLifecycleManager`, and the low-level `HttpServerLifecycleManager` that the router delegates to). Adding a protocol method makes conformance mandatory for every implementation; confirm each one already defines `get_process_info` before adding the declaration (`rg -n "def get_process_info" scripts` currently reports `http_lifecycle.py:232` and `lifecycle_router.py:159`).
- Do not make `get_process_info()` return a `dict` to match the old code path; the point of the change is the typed field access.
- `ProcessInfoSnapshot` lives in `agent/services/models.py`, which `lifecycle_protocol.py` would then import (`agent.lifecycle_protocol` -> `agent.services.models`). `.importlinter` has no contract on intra-`agent` direction (its 10 contracts are cross-package, `.importlinter:19-115`), but `agent/shared/__init__.py`'s downward-import ban is a pattern the codebase cares about; if `agent/services/models.py` ever imports `agent/lifecycle_protocol.py`, that becomes a cycle. Verify with `rg -n "lifecycle_protocol" scripts/agent/services/models.py` before choosing the placement, and consider declaring the protocol method's return as `ProcessInfoSnapshot` under `TYPE_CHECKING` (the file already has a `TYPE_CHECKING` block at `lifecycle_protocol.py:23-24`, and `from __future__ import annotations` is present at line 12) to keep the runtime import out.
- Deleting a public accessor requires checking the manifests: `rg -n "get_process_snapshot|get_process_info" registry/manifests` must be checked, and if either is a manifest entry the reference table must be regenerated with `uv run python tools/generate_reference_table.py --manifests --type agent` (then `--check`).
- Test fakes: `tests/agent/test_lifecycle.py:1644` and `:1700` replace `mgr._http_mgr.get_process_info` / `mgr._subprocess_mgr.get_process_info` with mocks, so the delegation tests already speak the typed accessor's language; keep them working and extend them to the status consumer rather than rewriting them.
- `tests/agent/commands/test_cmd_mcp.py:49,338,378` stub `lifecycle.get_transport_state`; if those fakes are `MagicMock`-based they will satisfy any signature, but any hand-written fake class must gain `get_process_info` once the protocol declares it.

## Acceptance Criteria
- `rg -n "getattr\(lifecycle" scripts` returns no match.
- `rg -n "def get_process_info" scripts/agent/lifecycle_protocol.py` returns a match, and `rg -n "get_process_snapshot" scripts` shows either no match (accessor deleted) or a documented accessor plus its protocol declaration.
- `rg -n "snapshot.get\(" scripts/agent/services/mcp_status.py` returns no match (the field is read by attribute).
- `uv run mypy scripts/agent` passes with no new suppression, and `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match.
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_integration.py tests/agent/commands/test_cmd_mcp.py` passes, then `uv run pytest tests/agent` passes.
- `uv run python tools/check_module_size.py` stays ALL OK (`lifecycle_protocol.py` 4308 B, `mcp_status.py` 16133 B, `http_lifecycle.py` 20733 B), and `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept / 0 broken.

## Testing Expectations
- Run `uv run pytest tests/agent/commands/test_cmd_mcp.py` first (it asserts the rendered status row), then `uv run pytest tests/agent/test_http_lifecycle_integration.py -k "snapshot or process"`, then `uv run pytest tests/agent`.
- Static proof: after the change, temporarily rename `ProcessInfoSnapshot.termination_outcome` in a scratch copy and confirm mypy reports the error at `mcp_status.py` - that is the proof the dict hole is closed.
- Exit-unconfirmed path: keep the test that proves a retained record (`EXIT_UNCONFIRMED` / `SIGNAL_NOT_DELIVERED`) still produces a snapshot and an operator-action row (`mcp_status.py:176-190`, REQ-009 AC-1).
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents the status row's fields and the retained-record behavior; check it for a claim that names `get_process_snapshot` or describes the snapshot as a dict. `docs/23_agent/agent_14_reference-api-subpackages-generated.md` renders manifest rows: if the accessors are manifest entries, regenerate the table. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for each document actually edited (`rules/tool-gates.md`).

## Out of Scope
- The redundant `cast` in the same file (`issues/20261214-141007_mcprev007_delete-redundant-health-cast.md`).
- `_get_http_status()` deletion and the `cfg: Any` parameter (`mcprev001`, `mcprev003`).
- `ProcessInfoSnapshot`'s own field set (for example whether `termination_outcome` should carry the `TerminationOutcome` enum instead of its `.value` string) - that is a contract decision for the status model, not this consumer fix.
- Lifecycle state semantics (`LifecycleState`, `EXIT_UNCONFIRMED`, `SIGNAL_NOT_DELIVERED`) and the termination code paths in `http_lifecycle.py`.

## Dependencies
- Same-file sequence with `mcprev001`, `mcprev003`, `mcprev007` (all edit `scripts/agent/services/mcp_status.py`); land one at a time.
- Independent of `issues/20261214-141004_mcprev004_share-capability-resolver.md` and `issues/20261214-141005_mcprev005_share-interruptible-sleep.md`, which edit the lifecycle *helpers* rather than the protocol.
- Touches the same protocol the startup batch reads: `issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md` and the startup-mode docs batch must not also add protocol members in the same window.

## Unresolved Questions
- Needs confirmation: whether `get_process_snapshot()`'s dict form is a deliberate public serialization surface (for JSON display or a future API) or an accident of the protocol being written against a dict. Its only production consumer is the `getattr` call this issue deletes (`不明`).
- Needs confirmation: whether the maintainer wants `ProcessInfoSnapshot` imported at runtime by `agent/lifecycle_protocol.py`, or confined to the existing `TYPE_CHECKING` block. The file already has that block for `ShutdownBudget` (`lifecycle_protocol.py:23-24`), which suggests the latter (`不明` which the maintainer prefers, and whether a runtime import creates a cycle with `agent/services/models.py`).
- Needs confirmation: whether `ProcessInfoSnapshot.termination_outcome` should become the `TerminationOutcome` enum (already imported at `lifecycle_protocol.py:20`) so the status row stops normalizing with `or ""`. This issue keeps the current string contract (`不明` whether that is the intended final shape).

## AI Implementation Instruction
Add the typed accessor to the protocol, replace the `getattr` dance with a direct typed call, and then resolve the dict accessor's fate in the same change (delete it or document why both forms exist). Do not change any rendered value.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141008
- **Related target files**: `scripts/agent/services/mcp_status.py`, `scripts/agent/lifecycle_protocol.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py`, `scripts/agent/services/models.py`

# Read the dedup store for /health through an accessor instead of getattr on private globals

## Priority
Medium

## Summary
`scripts/mcp_servers/health_response.py::dedup_health_details()` reads `dispatch._dedup_store` and `dispatch._dedup_config` with `getattr(..., None)` instead of an accessor. The dispatcher already has a pair accessor, `_dedup_context()`, but it is not usable from `/health` because it mutates dispatcher state and logs. Add a read-only accessor in `scripts/mcp_servers/dispatch.py` and call it, so `/health` stops reaching into another module's private names by string.

## Background
The getattr pair (`scripts/mcp_servers/health_response.py:234-242`):

```python
def dedup_health_details() -> dict[str, object]:
    """Build the `details.dedup` block for a server's health response (REQ-004).

    The store and config are read through the imported dispatcher module, because a module-level
    name import would capture `None` at import time. The dispatcher import is function-local so
    module import order stays as it is.
    ...
    """
    from mcp_servers import dispatch

    store = getattr(dispatch, "_dedup_store", None)
    config = getattr(dispatch, "_dedup_config", None)
    if store is None or config is None:
        return {}
    try:
        return {"dedup": collect_dedup_metrics(store, config)}
    except (sqlite3.Error, OSError) as exc:
        logger.warning("dedup metrics read failed, no dedup block reported: %s", exc)
        return {}
```

The private globals it reads (`scripts/mcp_servers/dispatch.py:194-200`):

```python
_dedup_store: DedupStore | None = None
_dedup_config: DedupStoreConfig | None = None
_dedup_disabled = False
_dedup_start_state: str | None = None
_purge_done = False
_tool_retry_policies: dict[str, str] = {}
```

The existing accessor (`scripts/mcp_servers/dispatch.py:236-249`) is not side-effect free:

```python
def _dedup_context() -> tuple[DedupStore | None, DedupStoreConfig | None]:
    """Return the (store, config) pair, or (None, None) when durable dedup is disabled."""
    global _dedup_disabled, _dedup_start_state
    if _dedup_store is not None and _dedup_config is not None:
        return _dedup_store, _dedup_config
    if _dedup_disabled:
        return None, None
    _dedup_disabled = True
    _dedup_start_state = "not_configured"
    logger.warning(
        "durable dedup store not configured: configure_dedup() was never called; "
        "overlay-only fallback"
    )
    return None, None
```

Calling `_dedup_context()` from `/health` would therefore set `_dedup_disabled = True`, set `_dedup_start_state = "not_configured"`, and emit a warning on a read-only endpoint. That conflicts with the degradation rule the health builder itself documents (`health_response.py:226-229`): "Degradation is silent by design, mirroring `_purge_once`: `/health` never fails because the store is busy or broken, and a reported status never gates behaviour (D-6)." So the existing accessor cannot be reused as-is.

Every other read of those two names in `scripts/` goes through `_dedup_context()`; `health_response.py` is the only cross-module getattr on them. Cross-module getattr on private names in `scripts/mcp_servers` totals four occurrences (`rg -n "getattr\([a-z_]+, \"_"`): `health_response.py:235,236` (this issue), `server.py:378` (`_enforce_posture_gate`, the posture-gate lookup handled by `issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`), and `rag_pipeline/rag_pipeline_service.py:126` (a same-class getattr, out of scope here).

Test coupling to the private names: `tests/mcp_servers/test_health_response.py:131-132` monkeypatches them directly - `monkeypatch.setattr(dispatch, "_dedup_store", store)` and `monkeypatch.setattr(dispatch, "_dedup_config", store_config)` - after building a real store at `:120` (`DedupStoreConfig(db_path=str(tmp_path / "mcp_dedup.sqlite"))`). `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:199,247` also read `dispatch._dedup_store` directly. No test asserts the `getattr` form itself, so the names stay reachable as module attributes after the change.
(Explicit in code, Confidence: High.)

## Problem
Two string lookups replace one typed call, and both fail silently in the direction that matters. If either private name is renamed - the dispatcher's dedup state is a likely consolidation target, since six module globals are written by three different functions (`configure_dedup` at `:201-211`, `_dedup_context` at `:236-249`, and the purge path) - `getattr(..., None)` returns `None`, `dedup_health_details()` returns `{}`, and `/health` simply stops publishing the `details.dedup` block. Nothing raises, nothing logs, and the change looks harmless: the health body is a dict whose dedup key is optional, so both the servers and `tests/mcp_servers/test_health_response.py:101` (which supplies `"dedup": "gen=1;schema=deadbeef"` as a stand-in) tolerate its absence. A rename of a store handle would therefore delete a monitored field from every server's `/health` without a single failing test in the code path that broke.

mypy cannot see this. `getattr(dispatch, "_dedup_store", None)` is typed `Any`, so the values flowing into `collect_dedup_metrics(store, config)` are unchecked, whereas an accessor returning `tuple[DedupStore | None, DedupStoreConfig | None]` (the shape `_dedup_context()` already declares at `:236`) makes the whole read type-checked.

Reusing `_dedup_context()` is not an alternative: its lazy "not_configured" initialization is deliberate for the dispatch path, where a first call must decide and record the start state for the audit, and its warning is the diagnostic that makes that decision visible. Importing that mutation into a monitoring endpoint would turn `/health` polls into state transitions and fill logs with warnings from a read that changes nothing.

## Reason for Change
The repository's rule for reaching into a module's process state is the accessor, not the attribute: `configure_dedup()` and `_dedup_context()` are documented as the bootstrap seam and its read side, and `health_response.py:222-224` already goes to the trouble of importing the dispatcher module lazily "because a module-level name import would capture `None` at import time" - a workaround whose reason disappears once a function is called at read time. This change keeps the documented degradation contract (no failure, no gating) while removing the two unchecked lookups that can silently drop a contract field.

## Implementation Intent
- Add a side-effect-free read accessor to `scripts/mcp_servers/dispatch.py`, for example:

```python
def dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]:
    """Return the currently configured (store, config) pair without changing any state.

    Unlike `_dedup_context()`, this performs no lazy initialization: it never sets
    `_dedup_disabled` or `_dedup_start_state` and never logs. For read-only consumers
    such as `/health` (D-6).
    """
    return _dedup_store, _dedup_config
```

- In `scripts/mcp_servers/health_response.py`, replace `getattr(dispatch, "_dedup_store", None)` and `getattr(dispatch, "_dedup_config", None)` with one call to that accessor, keeping the existing function-local `from mcp_servers import dispatch` import and the existing `{}` return when either value is `None`.
- Leave `_dedup_context()` and its lazy initialization untouched, and leave `configure_dedup()` untouched.
- Update the docstring sentence at `health_response.py:222-224` so it describes the accessor rather than the getattr workaround, and keep the D-6 paragraph verbatim.

## Target Files or Areas
- `scripts/mcp_servers/dispatch.py` (`:194-200` region, new accessor near `_dedup_context()` at `:236`)
- `scripts/mcp_servers/health_response.py` (`:219-243`)
- `tests/mcp_servers/test_health_response.py` (`:120-132`, expected to keep working unchanged)

## Required Changes
- `rg -n "getattr\(dispatch" scripts` reports no match.
- `scripts/mcp_servers/health_response.py` obtains the store and config from one named dispatcher function whose return type is `tuple[DedupStore | None, DedupStoreConfig | None]`.
- `dispatch.py` exposes both a mutating accessor (`_dedup_context()`) and a non-mutating one, each documented with which consumers use it.

## Constraints
- The new accessor must not mutate `_dedup_disabled`, `_dedup_start_state`, `_purge_done`, or log. `/health` must remain a pure read (D-6, recorded at `health_response.py:226-229`), and the health block must stay optional: a server with no store configured must still return `{}` for the dedup key exactly as it does today.
- Keep the function-local `from mcp_servers import dispatch` import inside `dedup_health_details()`: the values must be read at call time, and a module-level import of the names would capture `None`. Import-linter impact is unchanged (the module already imports `mcp_servers.dispatch`).
- `tests/mcp_servers/test_health_response.py:131-132` monkeypatches `dispatch._dedup_store` / `dispatch._dedup_config`, which still works only if the accessor reads the module globals at call time. Do not cache the pair in a new object or read it through a closure that snapshots the values, or the existing tests silently stop injecting a store.
- `dispatch.py` is 28750 B against the 32768 B `scripts/` gate (`tools/check_module_size.py:43`); adding an accessor keeps it under the limit, and `uv run python tools/check_module_size.py` must still report ALL OK.
- `tools/check_docstrings_baseline.txt:125` already lists `mcp_servers/dispatch.py	missing separator`; the module stays in the baseline and no baseline line changes.
- Do not rename `_dedup_store` or `_dedup_config` in this issue: the point is to add the accessor, and `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:199,247` plus `tests/mcp_servers/test_health_response.py:131-132` read those names directly.
- `collect_dedup_metrics` and its exception contract (`except (sqlite3.Error, OSError)` at `health_response.py:240-242`) must keep their current shape: a failing read still logs one warning and returns `{}`.

## Acceptance Criteria
- `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py` reports no match.
- `rg -n "def dedup_store_and_config|_dedup_context" scripts/mcp_servers/dispatch.py` reports two functions, and only `_dedup_context()` contains a `global` statement.
- `uv run mypy scripts` reports no new error, and `collect_dedup_metrics(store, config)` in `health_response.py` no longer receives `Any`-typed arguments (`uv run mypy --reveal-type` on a probe, or the absence of a `getattr` in the file, is the check).
- `uv run python tools/check_module_size.py` ALL OK, `uv run ruff check scripts` clean, no new suppression.

## Testing Expectations
- `uv run pytest tests/mcp_servers/test_health_response.py` first: it is the contract for the `details.dedup` block, including the no-store case (`test_no_posture_publishes_only_the_existing_keys` at `:160`) and the metric fields at `:81`.
- Add one test that a `/health` read does not change dispatcher state: capture `dispatch._dedup_disabled` and `dispatch._dedup_start_state` before and after calling `dedup_health_details()` on an unconfigured dispatcher and assert both are unchanged, and assert no warning is logged (via `caplog`). Today that behavior is untested, and it is the exact behavior the new accessor exists to guarantee.
- `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (it reads `dispatch._dedup_store`) and then `uv run pytest tests/mcp_servers`, then full `uv run pytest`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` documents the health body and its `details.dedup` fields; it does not name `getattr` or `_dedup_store` today (`rg -n "_dedup_store|getattr" docs/22_mcp/mcp_02_02_startup-modes-and-health.md` returns no match), so no prose change is expected. If the implementation names the new accessor in that document's dedup-field paragraph, run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited document, per `rules/tool-gates.md`.

## Out of Scope
- Consolidating the six dedup globals in `dispatch.py:194-200` into one state object or dataclass (a larger design change; this issue only adds the read seam the consolidation would later need).
- The `_dedup_context()` lazy "not_configured" initialization and its warning, which the dispatch path depends on.
- `server.py:378` `getattr(module, "_enforce_posture_gate", None)` (`issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`).
- `rag_pipeline/rag_pipeline_service.py:126` `getattr(self, "_http", None)`, which is a same-class lazy-init, not a cross-module read.
- Making the dedup metrics read loud or gating behavior on it, which D-6 explicitly forbids.

## Dependencies
- Independent of other `mcpsrvrev` items: `dispatch.py` and `health_response.py` are edited by no other item in this batch.
- `mcpsrvrev004` (the `ToolArgs` duplicate) also touches `dispatch.py`, but in its import block (`:54-62`); if both land, keep them in separate commits so a dedup-state regression is not mixed with an import regression.

## Unresolved Questions
- Needs confirmation: whether the new accessor should be public (`dedup_store_and_config`) or private (`_dedup_state`). `health_response.py` is inside the same package, and the current convention in `dispatch.py` is a mix: `configure_dedup()` and `_dedup_context()` are public and private in name only (`不明` intended naming rule).
- Needs confirmation: whether tests should inject the store through a public seam instead of monkeypatching `dispatch._dedup_store` (`tests/mcp_servers/test_health_response.py:131-132`, `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:199,247`). Consolidating those injections is a larger test-side change (`不明` whether it is wanted now).
- Needs confirmation: whether a missing `_dedup_store` on a server that called `configure_dedup()` should be treated as a bug worth reporting in `/health` (a `details.dedup` value of `"unavailable"`) instead of omitting the key. Today omission is the only behavior and D-6 says a reported status never gates behavior (`不明` whether an explicit unavailable marker is wanted).

## AI Implementation Instruction
Add the non-mutating accessor to `dispatch.py`, replace the two `getattr` calls in `health_response.py` with one call to it, update the affected docstring sentences, and add the state-unchanged / no-warning test. Do not touch `_dedup_context()`, `configure_dedup()`, or the names `_dedup_store` / `_dedup_config`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174010
- **Related target files**: `scripts/mcp_servers/health_response.py`, `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_health_response.py`

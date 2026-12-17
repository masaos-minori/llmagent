## Goal
- Replace the two cross-module `getattr(dispatch, "_dedup_store"/_dedup_config", None)` lookups in `scripts/mcp_servers/health_response.py::dedup_health_details()` with one call to a new side-effect-free accessor `dedup_store_and_config()` in `scripts/mcp_servers/dispatch.py`, keep the mutating `_dedup_context()` and `configure_dedup()` untouched, update the two affected docstring sentences, and add the missing purity test: a `/health` read must not change `_dedup_disabled`/`_dedup_start_state` and must not log.

## Priority
Medium

## Scope
- **In-Scope**: add `def dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]:` to `dispatch.py` immediately after `_dedup_context()` (returns `(_dedup_store, _dedup_config)` read at call time; no `global`, no mutation, no logging); extend the `_dedup_context()` docstring by a consumer sentence only (body byte-identical) to satisfy the "each documented with which consumers use it" requirement; in `health_response.py`, replace `getattr(dispatch, "_dedup_store", None)` and `getattr(dispatch, "_dedup_config", None)` (`:235-236`) with one `store, config = dispatch.dedup_store_and_config()` call, keeping the function-local `from mcp_servers import dispatch` import (`:233`), the `{}` early return (`:237-238`), and the `except (sqlite3.Error, OSError)` degradation block (`:240-242`); update the docstring workaround sentence (`:221-223`) to describe the accessor while keeping the D-6 paragraph (`:228-230`) verbatim; add one test to `tests/mcp_servers/test_health_response.py` asserting state-unchanged and no-warning behavior on an unconfigured dispatcher.
- **Out-of-Scope**: consolidating the six dedup globals (`dispatch.py:194-199`) into a state object; changing `_dedup_context()`'s lazy "not_configured" initialization or its warning; renaming `_dedup_store`/`_dedup_config` (tests monkeypatch them directly); `server.py:378` `getattr(module, "_enforce_posture_gate", None)` (Frozen Plan `mcpsrvrev001`); `rag_pipeline/rag_pipeline_service.py:126` `getattr(self, "_http", None)` and `shared/mcp_dedup_ledger.py:359` `getattr(self, "_config", None)` (lazy-init getattrs on `self`, not cross-module reads); making the dedup metrics read loud or gating behavior on it (D-6 forbids); switching tests to a public injection seam; publishing a `"unavailable"` dedup marker instead of omitting the key.
- **Dependencies**: the Issue claims `dispatch.py` and `health_response.py` are edited by no other batch item; that holds except for Frozen Plan `mcpsrvrev004`, which edits `dispatch.py`'s import block (`:53-64` re-export removal, `:67` models import, `:96` comment reword) — disjoint from this Plan's `:236-249` accessor region. Per the Issue's own rule, land 010 in a separate commit from 004 (dedup-state regression must not mix with an import regression); memo1 order lands 004 before 010, and 010 re-derives its anchors from the post-004 file state (`_dedup_context` def may shift by ~1 line as 004's import edits change line counts above it; all this Plan's anchors are token-locatable: `def _dedup_context()`, `store = getattr(dispatch,`, `def seeded_store`). Frozen Plans 001 and 002 list `health_response.py`/`dispatch.py` only as Reference Files (read, not edited) — verified against their target tables.

## Background
- All Issue claims verified at HEAD `377f13fd7` with three anchor corrections. `health_response.py` (11795 B): `def dedup_health_details()` at `:219`, docstring workaround sentence "The store and config are read through the imported dispatcher module, because a module-level name import would capture `None` at import time. The dispatcher import is function-local so module import order stays as it is." at `:221-223`, D-6 paragraph "Degradation is silent by design, mirroring `_purge_once`: `/health` never fails because the store is busy or broken, and a reported status never gates behaviour (D-6)." at `:228-230` (Issue cites `:222-224` and `:226-229` — off-by-one/two, correction 1), function-local `from mcp_servers import dispatch` at `:233`, the getattr pair at `:235-236`, `{}` early return at `:237-238`, `collect_dedup_metrics(store, config)` at `:240` (`collect_dedup_metrics` imported from `shared.mcp_dedup` at `:28`), `except (sqlite3.Error, OSError)` log-and-return-`{}` at `:241-242`.
- `dispatch.py` (28750 B, verified byte count): the six globals `_dedup_store`/`_dedup_config`/`_dedup_disabled`/`_dedup_start_state`/`_purge_done`/`_tool_retry_policies` at `:194-199` (Issue cites `:194-200`); `def configure_dedup` at `:202` (Issue cites `:201-211`); `def _dedup_context() -> tuple[DedupStore | None, DedupStoreConfig | None]:` at `:236-249` exactly as quoted — `global _dedup_disabled, _dedup_start_state`, lazy set of `_dedup_disabled = True` / `_dedup_start_state = "not_configured"`, and `logger.warning("durable dedup store not configured: ... overlay-only fallback")` — so calling it from `/health` would turn a monitoring poll into a state transition: confirmed unusable as-is.
- Getattr ownership verified: `rg -n "getattr\(dispatch" scripts` returns exactly the two lines `health_response.py:235-236`; the private-name getattr family in `scripts/mcp_servers` is exactly the four the Issue lists (`health_response.py:235,236`, `server.py:378`, `rag_pipeline_service.py:126`) — plus `shared/mcp_dedup_ledger.py:359` `getattr(self, "_config", None)`, a same-class lazy-init outside `scripts/mcp_servers` (correction 2: the Issue's sweep pattern would match it too; it is out of scope by the same "not a cross-module read" logic as the rag_pipeline one). Every other read of `_dedup_store`/`_dedup_config` in `scripts/` goes through `_dedup_context()`.
- Test coupling verified: `tests/mcp_servers/test_health_response.py` (35 collected): stand-in `"dedup": "gen=1;schema=deadbeef"` at `:101`, `DEDUP_METRIC_KEYS` block at `:81-92`, `seeded_store` fixture building a real `DedupStoreConfig(db_path=str(tmp_path / "mcp_dedup.sqlite"))` and `monkeypatch.setattr(dispatch, "_dedup_store", store)` / `(_dedup_config, store_config)` at `:131-132`, no-store posture test `test_no_posture_publishes_only_the_existing_keys` at `:160`; `rg caplog` in that file returns nothing — the state-unchanged/no-warning behavior is untested today (Issue claim confirmed). `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (5 collected) reads `dispatch._dedup_store` directly at `:199` and `:247`.
- Docs claim verified: `rg -n "_dedup_store|getattr" docs/22_mcp/mcp_02_02_startup-modes-and-health.md` returns no match — no prose change expected (this Plan edits no document).
- Baseline anchor verified: `tools/check_docstrings_baseline.txt:122` lists `mcp_servers/dispatch.py missing separator` (Issue cites `:125` — correction 3; `:125` is `mcp_servers/file/delete_server.py`). The row stays; no baseline line changes. Positional note: 004 changes no baseline rows; the earlier Plans' removed rows (`:147`, `:156`, `:157-160`, `:232`) all sit below `:122`, so the dispatch row's position is stable through the batch regardless.
- mypy typing claim verified: `getattr(obj, name, default)` is `Any`-typed; the new accessor's declared return `tuple[DedupStore | None, DedupStoreConfig | None]` makes `collect_dedup_metrics(store, config)` (`shared/mcp_dedup`) type-checked instead of `Any`-flowing.

## Problem
- Two string lookups replace one typed call and fail silently in the dangerous direction: if either private global is renamed, `getattr(..., None)` yields `None`, `dedup_health_details()` returns `{}`, and `/health` stops publishing `details.dedup` on every MCP server with no raise, no log, and no failing test — the health body is a dict whose dedup key is optional (the suite itself supplies a stand-in string at `test_health_response.py:101` and tolerates absence). The dispatcher's dedup state is a likely consolidation target (six globals written by `configure_dedup`, `_dedup_context`, and the purge path), so the silent-drop scenario is plausible, not hypothetical.
- mypy cannot see it: the getattr values are `Any`, so `collect_dedup_metrics(store, config)` is unchecked today. Reusing `_dedup_context()` is not an option: its lazy `not_configured` initialization plus warning are deliberate for the dispatch path, and importing that mutation into `/health` would turn polls into state transitions and fill logs from a read that changes nothing — violating the D-6 contract the same function documents.

## Reason for Change
- The repository's rule for reaching into a module's process state is the accessor, not the attribute: `configure_dedup()` and `_dedup_context()` are the documented bootstrap seam and its read side, and `health_response.py` already works around late binding with a function-local module import — a workaround whose reason (capturing `None` at import time) disappears once a function is called at read time. This is also the same convention `mcpsrvrev009` just enforced in the file family (replace cross-module private-name coupling with a named shared function): `getattr(dispatch, "_dedup_*")` is the string-keyed variant of that smell. The degradation contract (no failure, no gating, optional key) stays byte-identical; only the lookup mechanism changes.

## Implementation Intent
- Implement the Issue's four-bullet Implementation Intent verbatim: add the side-effect-free accessor exactly in the quoted shape (name `dedup_store_and_config`, docstring naming `/health` (D-6) and contrasting with `_dedup_context()`), call it from `dedup_health_details()` in place of both getattrs while keeping the function-local import and the `{}` paths, leave `_dedup_context()`'s body and `configure_dedup()` byte-identical, and rewrite only the two docstring sentences in `health_response.py` that describe the getattr workaround (D-6 paragraph stays verbatim). Add the state-unchanged / no-warning test.

## Requirements
- `REQ-001`: `dispatch.py` defines `dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]` that returns the two module globals read at call time — no `global` statement, no mutation of `_dedup_disabled`/`_dedup_start_state`/`_purge_done`, no logging — and both accessors carry docstrings naming which consumers use them (`_dedup_context()`: dispatch path; `dedup_store_and_config()`: read-only `/health`) (Issue Implementation Intent bullet 1, Required Changes bullet 3).
- `REQ-002`: `health_response.py::dedup_health_details()` obtains store and config from one call to the accessor, keeps the function-local `from mcp_servers import dispatch`, keeps `return {}` when either value is `None`, and keeps the `except (sqlite3.Error, OSError)` log-once-and-return-`{}` shape byte-identical (Issue Implementation Intent bullet 2, Constraints bullets 2, 6).
- `REQ-003`: `rg -n "getattr\(dispatch" scripts` and `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py` are both empty; the accessor's arguments into `collect_dedup_metrics` are no longer `Any`-typed (Issue Required Changes bullets 1-2, Acceptance bullets 1-3).
- `REQ-004`: the new test proves the purity contract on an unconfigured dispatcher: `_dedup_disabled` and `_dedup_start_state` unchanged before/after `dedup_health_details()`, `caplog` records no "durable dedup store not configured" warning, and the returned block is `{}` (Issue Testing Expectations bullet 2).
- `REQ-005`: existing injection keeps working unchanged: `test_health_response.py:131-132` monkeypatches of `dispatch._dedup_store`/`_dedup_config` still inject a store (the accessor reads the module globals at call time — no snapshot, no cache, no closure), and `test_shell_preview_no_side_effect.py:199/:247` direct reads are untouched; the names are not renamed (Issue Constraints bullets 3, 5).
- `REQ-006`: no baseline or docs churn: `tools/check_docstrings_baseline.txt` unchanged (dispatch row `:122` at HEAD intact), `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` unedited, and `uv run python tools/check_module_size.py` ALL OK (`dispatch.py` 28750 B + ~400 B < 32768), `uv run ruff check scripts` and `uv run mypy scripts` clean with no new suppression (Issue Constraints bullet 4, Documentation Impact, Acceptance bullet 4).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify: add `dedup_store_and_config` after `_dedup_context()`; docstring-only consumer note on `_dedup_context()` | Replace silent getattr contract with a typed, purity-guaranteed read seam | REQ-001, REQ-003 | `:194-199` globals, `:236-249` accessor, 28750 B | `test_health_response.py`, `test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/health_response.py` | Modify: one accessor call replaces two getattrs; two docstring sentences reworded | Remove `Any`-typed cross-module private lookups | REQ-002, REQ-003, REQ-006 | `:221-223`, `:233-242` verified verbatim | `test_health_response.py` (35 collected) | Verified |
| `tests/mcp_servers/test_health_response.py` | Modify: add one state-unchanged / no-warning test | The purity guarantee has no coverage today (`rg caplog` empty) | REQ-004, REQ-005 | `:101`, `:131-132`, `:160` anchors verified | n/a (it is the test) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup.py` | `collect_dedup_metrics(store, config)` signature — the typed consumer the accessor must satisfy | REQ-002, REQ-003 |
| `scripts/mcp_servers/dispatch.py` (`_purge_once` at `:252`) | The degradation model the D-6 sentence mirrors ("mirroring `_purge_once`"); sits directly after `_dedup_context()` — the new accessor is inserted between them; `_purge_once` itself read-only | REQ-002 (D-6 stays verbatim), Design |
| `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` | Direct `dispatch._dedup_store` reads (`:199`, `:247`) prove the names must stay module attributes | REQ-005 |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Documents the `details.dedup` fields; verified to name neither `getattr` nor `_dedup_store` — unchanged | REQ-006 |
| `tools/check_docstrings_baseline.txt` | Row `:122` (`dispatch.py missing separator`) must survive unchanged | REQ-006 |
| `scripts/mcp_servers/server.py` | `getattr(module, "_enforce_posture_gate", None)` at `:378` — named in Out-of-Scope, owned by Frozen Plan 001 | Out-of-Scope |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-003): `rg -n "getattr\(dispatch" scripts` empty; `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py` empty; `rg -n "def dedup_store_and_config|def _dedup_context" scripts/mcp_servers/dispatch.py` reports both functions, and `rg -n "global" scripts/mcp_servers/dispatch.py` shows no `global` statement inside `dedup_store_and_config`'s body (only `_dedup_context`, `configure_dedup`, and the purge path retain theirs).
- AC-2 (REQ-002): `dedup_health_details()` contains `dispatch.dedup_store_and_config()` once; the function-local `from mcp_servers import dispatch`, the `store is None or config is None -> {}` guard, and the `except (sqlite3.Error, OSError)` block (warning text `dedup metrics read failed, no dedup block reported: %s`) are byte-identical; the D-6 docstring paragraph is byte-identical.
- AC-3 (REQ-004): `uv run pytest tests/mcp_servers/test_health_response.py -q` passes with 36 collected (35 + 1); the new test asserts unchanged `_dedup_disabled`/`_dedup_start_state`, an empty `caplog` for the dispatch logger during the read, and a `{}` block.
- AC-4 (REQ-005): `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` passes unchanged (5 collected); the `seeded_store` fixture (`:131-132`) is byte-identical and still injects a real store into the dedup block tests.
- AC-5 (REQ-006): `git diff --stat` lists exactly the three Scope files; `git diff tools/check_docstrings_baseline.txt docs/22_mcp/mcp_02_02_startup-modes-and-health.md` empty; `uv run python tools/check_module_size.py` ALL OK (`dispatch.py` under 32768 B after the addition); `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py` clean with no new suppression; `uv run pytest tests/mcp_servers` and the full marker-filtered suite pass at their execution-time baselines.

## Tests
- No test removed or rewritten; one test added. Run order per the Issue's Testing Expectations: `uv run pytest tests/mcp_servers/test_health_response.py` (35 -> 36), then `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (5, unchanged), then `uv run pytest tests/mcp_servers`, then the full marker-filtered suite.
- New test (in `test_health_response.py`): monkeypatch `dispatch._dedup_store = None` and `dispatch._dedup_config = None` (same module object the production function imports — the mechanism already proven by `:131-132`), record `_dedup_disabled`/`_dedup_start_state`, call `dedup_health_details()`, assert `{}`, both state values unchanged, and — with `caplog.at_level(logging.WARNING)` — no record matching "not configured" was emitted; contrast comment notes that calling `_dedup_context()` instead would fail this test.

## Documentation Impact
No document edited: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` verified not to name `getattr` or `_dedup_store`, and the Issue's Documentation Impact says no prose change is expected; this Plan does not take the optional accessor-naming route (keeping the docs-to-code surface unchanged; the accessor is documented in its own docstring). The in-code docstring edits are two sentences in `health_response.py` and one sentence each in `dispatch.py`'s two accessors. `check_docstrings.py` (module-level only) is unaffected; run `uv run python tools/check_docstrings.py` to confirm the dispatch baseline row still exactly covers the module.

## Assumptions
- Owner-confirmation items proceeded with the recommended option, recorded for override: (1) Issue Question 1 — public name `dedup_store_and_config` (the Issue's own example) rather than private `_dedup_state`: the consumer is a different module, and making a cross-module private import would recreate exactly the smell `mcpsrvrev009` just removed (its AC-2 bans cross-module `_on_*` imports); `dispatch.py` already names its bootstrap seam publicly (`configure_dedup`). (2) Issue Question 2 — tests keep monkeypatching `dispatch._dedup_store`/`_dedup_config`: the Constraint requires call-time global reads precisely so these injections keep working, and consolidating the injection seam is a larger test-side change the Issue itself leaves open; unchanged is the low-risk recommendation. (3) Issue Question 3 — omit-not-marker: the Constraint states a server with no store "must still return `{}` for the dedup key exactly as it does today", and D-6 says a reported status never gates behavior; a `"unavailable"` marker is a contract change for the agent-side health reader and is out of scope.
- Intent tension resolved, recorded: the Issue's AI Implementation Instruction says "Do not touch `_dedup_context()`" while Required Changes bullet 3 demands "both ... documented with which consumers use it". Resolution: `_dedup_context()`'s docstring gains one consumer sentence; its body (lazy init, warning, returns) stays byte-identical — a docstring-only change satisfies both statements. `configure_dedup()` and the six globals are fully untouched.
- Step 8b overlap judgment at freeze: `scripts/mcp_servers/dispatch.py` is shared with Frozen Plan `mcpsrvrev004` (its Scope edits the import block `:53-64`, models import `:67`, and comment `:96` — all above this Plan's `:236+` accessor region); no design contradiction: 004 re-points names in imports, 010 adds a function in the dedup-state section; 004 lands first (memo1 order), separate commits per the Issue's Dependencies bullet, and 010 re-derives `_dedup_context`'s position by token from the post-004 file state (line numbers shift only by 004's import-line delta). `scripts/mcp_servers/health_response.py` and `tests/mcp_servers/test_health_response.py` appear in other plans only as Reference Files (001 lists `health_response.py` as out-of-scope confirmation; 002 lists `dispatch.py` as read-only evidence) — verified against their target tables, no target conflict. The post-freeze scan result is recorded in Design.
- Verification corrections recorded against the Issue: baseline dispatch row is `:122` (not `:125`); the docstring sentences sit at `:221-223`/`:228-230` (Issue cites `:222-224`/`:226-229`); the six globals block ends at `:199` and `configure_dedup` starts at `:202` (Issue cites `:194-200`/`:201-211`); the Issue's four-occurrence private-getattr sweep also matches `shared/mcp_dedup_ledger.py:359` (`getattr(self, "_config", None)`), out of scope by the same self-lazy-init logic it applies to `rag_pipeline_service.py:126`. All substantive claims (two getattrs only, `_dedup_context()` side effects verbatim, sizes 28750 B, test anchors `:101/:131-132/:160/:199/:247`, untested purity, docs silence) re-verified and hold.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Intended public/private naming rule for accessor functions in `dispatch.py` (Issue Question 1) | No maintainer statement; existing names mix (`configure_dedup` public, `_dedup_context` private) | Proceed with public `dedup_store_and_config`; a later naming-rule issue can rename both accessors consistently | False |
| UNK-02 | Whether tests should inject the store through a public seam (Issue Question 2) | No maintainer statement; three test sites monkeypatch the globals today | Proceed with unchanged monkeypatching (Constraint requires call-time global reads anyway); seam consolidation is a separate future change | False |
| UNK-03 | Whether a missing store after `configure_dedup()` should publish `"unavailable"` instead of omitting the key (Issue Question 3) | No maintainer statement; D-6 only forbids gating | Proceed with omission (today's behavior, pinned by the Constraint); a marker would be a health-contract change requiring the agent reader's coordination | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Modify | Medium: shared dispatcher used by all eight MCP servers; new function only, existing bodies byte-identical | 9 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/health_response.py` | Modify | Medium: `dedup_health_details` feeds every server's `/health`; behavior byte-identical | 7 | High (92% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low: adds 1 test, 35 unchanged | 7 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): three files, one new 8-line accessor, a two-line call-site swap in a function whose degradation contract stays byte-identical, two docstring rewordings, and one added test. Path B machinery is unnecessary — the accessor's shape is dictated by `_dedup_context()`'s existing return type, the consumers are a closed set (verified by sweeps), and every failure mode this Plan prevents is greppable.

Key design decisions:
1. **Purity by construction**: `dedup_store_and_config()` contains no `global`, no `if _dedup_disabled` branch, no logger call — its body is `return _dedup_store, _dedup_config`. The D-6 contract (a `/health` read changes nothing) becomes structurally impossible to violate, and the new test pins it. Keeping the two accessors distinct (mutating for the dispatch path, pure for monitoring) is the point: merging them would either pollute `/health` polls with state transitions or remove the dispatch path's deliberate audit-start-state diagnostic.
2. **Call-time reads, no caching**: the accessor returns the live globals, so the existing monkeypatch injections (`test_health_response.py:131-132`, shell preview reads) keep working with zero test edits — the Constraint's "do not cache the pair" rule is honored by the return expression itself.
3. **Function-local import stays**: `from mcp_servers import dispatch` inside `dedup_health_details()` remains (Constraints bullet 2): it preserves import-order decoupling (import-linter impact unchanged — the module already imports `mcp_servers.dispatch`), and the accessor reads fresh state at call time either way.
4. **Public accessor name** (Assumptions Q1): `dedup_store_and_config` — cross-module consumers must not import private names; the batch itself is an anti-private-cross-module-import campaign (mcpsrvrev009 removes `_on_*` imports; this Issue removes `_dedup_*` getattrs), and a private new name would contradict the batch direction.
5. **Docstring consumer notes both ways**: each accessor's docstring names its consumer set (`_dedup_context()`: `dispatch_tool` path / audit start-state recording; `dedup_store_and_config()`: `health_response.dedup_health_details` under D-6) so the next reader picks the right one instead of re-deriving the side-effect analysis (Required Changes bullet 3).

Historical analysis: the dedup health block arrived with the mcpdl005 REQ-004 metric contract (the `DEDUP_METRIC_KEYS` comment names it in the test file); the getattr form was a late-binding convenience from that same era, while `_dedup_context()`'s lazy-init design was already the documented read seam. 010 closes the last consumer outside that seam. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: the change adds the one missing coverage layer — app-level purity of the health read (previously only the handler-level `{}`-on-none path was tested via posture tests at `:160`). Mutation of the new accessor (e.g., someone later adding lazy init to it, mirroring `_dedup_context`) is caught by the new test's state and caplog assertions. No coverage dropped.

Operational dependency inspection: `deploy/deploy.sh` rsyncs `scripts/`; the agent and the MCP servers must be restarted after deploy to load the new accessor (no behavior change for any server — `/health` output is byte-identical in every configuration). No config key, manifest, DB, or health-contract format change; the agent-side contract parser reads the same `details.dedup` shape. No user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: accessor + call-site swap + test (one commit)**
   - [ ] In `dispatch.py`, immediately after `_dedup_context()` (HEAD `:249`): add `def dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]:` with the Issue's quoted docstring plus a consumer sentence, body `return _dedup_store, _dedup_config`; append one consumer sentence to `_dedup_context()`'s docstring (body untouched). In `health_response.py`: replace `:235-236` with `store, config = dispatch.dedup_store_and_config()` and reword the `:221-223` docstring sentence to describe the call-time accessor (keep "The dispatcher import is function-local so module import order stays as it is." and the D-6 paragraph verbatim). In `test_health_response.py`: add the state-unchanged / no-warning test (monkeypatched unconfigured pair, recorded states, `caplog`). Run `rg -n "getattr\(dispatch" scripts` (empty), `rg -n "_dedup_store|_dedup_config" scripts/mcp_servers/health_response.py` (empty), `uv run pytest tests/mcp_servers/test_health_response.py` (36 pass), `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` (5 pass), `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_module_size.py` (ALL OK), `uv run python tools/check_docstrings.py`. (REQ-001 to REQ-006)
2. **Phase 2: regression suite and report**
   - [ ] Run `uv run pytest tests/mcp_servers` (execution-time baseline, +1 collected), the full marker-filtered suite, AC-1 to AC-5 static checks (`git diff --stat` = exactly three files; baseline and docs diffs empty), then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02/UNK-03 dispositions. (REQ-005, REQ-006)

### Release units
**Unit**: dispatch.py + health_response.py + test file | **Phases**: 1 | **Reason**: the call-site swap only compiles once the accessor exists, and the new test asserts against the accessor — the three files are one atomic change. Separate commit from `mcpsrvrev004` (shared `dispatch.py`, import vs state-section regions) per the Issue's Dependencies bullet.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Getattr removal | Static | `rg -n "getattr\(dispatch" scripts`; `rg -n "_dedup_store\|_dedup_config" scripts/mcp_servers/health_response.py` | Both empty (AC-1) |
| Accessor pair | Static | `rg -n "def dedup_store_and_config\|def _dedup_context" scripts/mcp_servers/dispatch.py`; manual `global`-statement check of the new body | Two defs; new body pure (AC-1) |
| Health contract tests | Unit | `uv run pytest tests/mcp_servers/test_health_response.py -q` | 36 collected (35 + new purity test), all pass (AC-3) |
| Shell preview witness | Unit | `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` | 5 pass unchanged — direct `_dedup_store` reads intact (AC-4) |
| Dispatcher regression | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_mcp_dispatch_concurrency.py -q` | Pass unchanged (`_dedup_context`/`configure_dedup` bodies byte-identical) |
| Typing | Static | `uv run mypy scripts` | Clean; `collect_dedup_metrics` receives typed values (AC-5) |
| Package + whole suite | Unit | `uv run pytest tests/mcp_servers`; `uv run pytest` (marker-filtered) | Execution-time baselines green, +1 collected in `tests/mcp_servers` (AC-5) |
| Size / lint / baseline gates | Static | `uv run python tools/check_module_size.py`; `uv run ruff check scripts tests`; `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | ALL OK; clean; baseline/docs diffs empty (AC-5) |
| Diff scope | Static | `git diff --stat` | Exactly the three Scope files (AC-5) |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: the new accessor caches or snapshots the pair, silently breaking the monkeypatch injections. **Mitigation**: body is the fixed `return _dedup_store, _dedup_config` expression (Design decision 2); the unchanged `seeded_store`-based tests passing (AC-4) is the injection proof.
- **Risk**: someone later "unifies" the two accessors and reintroduces lazy init into `/health`. **Mitigation**: the new purity test asserts state + caplog unchanged; the docstring consumer notes state the intended split.
- **Risk**: mypy flags `DedupStore | None` flowing into `collect_dedup_metrics` — the guard (`store is None or config is None -> {}`) narrows the types; if narrowing fails, `assert store is not None and config is not None` after the guard is the sanctioned fix, not a `# type: ignore`.
- **Risk**: anchor drift from `mcpsrvrev004` landing first in `dispatch.py`. **Mitigation**: token-based anchors (`def _dedup_context()` def line, its closing `return None, None`); the 010 edit is strictly below 004's import region, and AC statics are content-based.
- **Residual**: UNK-01/UNK-02/UNK-03 proceed on public-name / keep-monkeypatch / keep-omission; owner can revisit any without invalidating the mechanics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | accessor + call-site swap + purity test | Pending | — | — | REQ-001 to REQ-006 |
| 2 | Regression suite and report | Pending | — | — | REQ-005, REQ-006 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-082334
- **Evidence revision**: 377f13fd739dfc2f0e57f2fb5a521d7c2c6914d7 — the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent bullet 1, Required Changes bullet 3 | `scripts/mcp_servers/dispatch.py` | 1 | AC-1 | Accessor pair row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 2, Constraints bullets 2, 6 | `scripts/mcp_servers/health_response.py` | 1 | AC-2 | Health contract tests row | Explicit in issue |
| REQ-003 | Issue Required Changes bullets 1-2, Acceptance bullets 1-3 | both code files | 1 | AC-1 | Getattr removal row | Explicit in issue |
| REQ-004 | Issue Testing Expectations bullet 2 | `tests/mcp_servers/test_health_response.py` | 1 | AC-3 | Health contract tests row | Explicit in issue (untested-today verified) |
| REQ-005 | Issue Constraints bullets 3, 5 | `tests/mcp_servers/test_health_response.py` (unchanged parts) | 1, 2 | AC-4 | Shell preview witness row | Explicit in issue |
| REQ-006 | Issue Constraints bullet 4, Documentation Impact, Acceptance bullet 4 | all targets | 1, 2 | AC-5 | Size / lint / baseline gates + diff scope rows | Explicit in issue (baseline anchor corrected `:125` -> `:122`) |

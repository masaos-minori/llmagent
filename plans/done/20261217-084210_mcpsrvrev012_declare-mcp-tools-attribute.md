## Goal
- Give `MCPServer.mcp_tools` a real typed default (`mcp_tools: list[McpTool] = []`) at `scripts/mcp_servers/server.py:276` (revalidation anchor; frozen HEAD `:339`) so the base-class attribute always exists, replace the four `getattr(self, "mcp_tools", ())` bootstrap reads in `run_http()` with direct `self.mcp_tools` reads, rewrite the stale "retained for subclass reference" comment to name the real role, and add one test asserting the base default is readable — converting four `Any`-typed bootstrap feeds into four mypy-checked attribute reads with no behavior change.

## Priority
Medium

## Scope
- **In-Scope**: in `scripts/mcp_servers/server.py`: change `mcp_tools: list[McpTool]  # tool definitions (retained for subclass reference)` (`:276` at revalidation HEAD `ea163c7ab`) to `mcp_tools: list[McpTool] = []  # tool definitions; every server overrides with its TOOL_LIST` (the Issue's primary suggested form, probe-verified); replace `configure_reconciliation_policies(getattr(self, "mcp_tools", ()))` (`:411`), `register_audit_reconcilers(getattr(self, "mcp_tools", ()), created_epoch_for)` (`:412`), `configure_tool_retry_policies(getattr(self, "mcp_tools", ()))` (`:430`), and `configure_tool_preview_capabilities(getattr(self, "mcp_tools", ()))` (`:431`) with `self.mcp_tools` at each position, keeping call order and every surrounding line byte-identical; in `tests/agent/test_startup.py`, add one test asserting `"mcp_tools" in vars(MCPServer)` and `MCPServer.mcp_tools == []` (the Issue's Testing Expectations bullet 3).
- **Out-of-Scope**: the ten `mcp_tools = TOOL_LIST` subclass assignments and every `TOOL_LIST`; the four consumers (`control_api.py:100`, `audit_reconciler.py:176-179`, `dispatch.py:214`, `execution_context.py:63-65`) and their documented empty-input fail-safes (`dispatch.py:218-221`, `control_api.py:103-105`); renaming `mcp_tools` or aliasing it (Constraint bullet 5 — `tools/check_compat_shims.py` guards the token form, witness test `tests/tools/test_check_compat_shims.py:203-217` verified); merging `mcp_tools` with each module's `TOOL_LIST` into one source; making a missing `mcp_tools` a startup error; the `audout002` ordering comment at `:405-410` and the gate call `self._enforce_startup_posture_gate()` at `:433` (position preserved); `getattr(module, "_enforce_posture_gate", None)` at `:315` (landed Plan `mcpsrvrev001`, read-only there); the `_FastAPIApp` protocol/casts (Frozen Plan `mcpsrvrev011`, Path A — `server.py` untouched by it); `getattr(self, "_http", None)` in `rag_pipeline_service.py:126`; turning `MCPServer` into a dataclass or adding `@abc.abstractmethod` enforcement (Issue Question 3).
- **Dependencies**: pairs with `mcpsrvrev010` (same guarded-read pattern; different files — `dispatch.py`/`health_response.py` vs `server.py`; can land in either order, and 010 already froze). It edits `server.py`, which the Frozen Plans `mcpsrvrev002` (deletes `:15`, `:49-50`, `:87-118`), `mcpsrvrev003` (deletes `:52-75`, rewords `:54`), and `mcpsrvrev004` (`:34` models import, deletes `:45-47`) also edit — all strictly above this Plan's `:339`/`:474-494` regions; keep 012 in its own commit, per the Issue's "keep them sequential" rule (see Assumptions for the dependency-list corrections: 001's frozen table lists `server.py` as read-only and `mcpsrvrev011` Path A does not edit `server.py` at all). Memo1 order lands 001 -> 002 -> 003 -> 004 -> ... -> 012; 012 re-derives its anchors by token (`mcp_tools: list[McpTool]` line, the four `getattr(self, "mcp_tools", ())` call lines) from the post-002/003/004 file state — revalidated at HEAD `ea163c7ab`: those landed plans moved the frozen anchors 63 lines up — the declaration is now `:276` and the four reads `:411`/`:412`/`:430`/`:431` (posture gate `:433`); landed Plans 001-011 are all committed and 011's Path A did not edit `server.py`.

## Background
- All Issue claims verified at HEAD `377f13fd7` with four anchor corrections; revalidated wholesale at HEAD `ea163c7ab` (post-001..011): `server.py` declaration `:276`, four guarded reads `:411`/`:412`/`:430`/`:431`, audout002 comment `:405-410`, posture gate call `:433`, posture getattr `:315`, `Sequence` import `:20` and use `:476`, `McpTool` TypedDict `models.py:254`, consumer anchors `dispatch.py:214`/`:215-221`, `control_api.py:101-106`/`:103-104`, `audit_reconciler.py:176-179`, `execution_context.py:63-65`, baseline row `:180`, ten subclass assignments shifted (listed below), `-k` registry subset 412 collected, `test_startup.py` 17 and `test_config_permission_cross_server.py` 5 collected — all claims hold with the corrected anchors; `server.py` behavior is otherwise unchanged since the freeze. `server.py`: class `MCPServer` at `:319` (`:256` at revalidation HEAD `ea163c7ab`; plain class, not a dataclass); contract docstring at `:321-324` (`:258-261`) ("Subclasses declare server_name, server_version, server_key, http_host, http_port, app_module, and mcp_tools as class attributes, and override dispatch()" — the Issue paraphrases it at `:323`); `own_config_file: str = ""` at `:338` (`:275`) (has a default) and `mcp_tools: list[McpTool]  # tool definitions (retained for subclass reference)` at `:339` (`:276`) (annotation-only). Runtime re-verified at `ea163c7ab`: `MCPServer.mcp_tools` raises `AttributeError: type object 'MCPServer' has no attribute 'mcp_tools'`.
- The four guarded reads verified verbatim at revalidation HEAD: `:411-412` (reconciler pair, directly under the `audout002` REQ-004/REQ-005 ordering comment at `:405-410`) and `:430-431` (retry + preview pair), with `self._enforce_startup_posture_gate()` at `:433` after them — the ordering Constraint's anchors hold exactly.
- All ten subclass assignments verified as exactly `mcp_tools = TOOL_LIST` — re-verified at `ea163c7ab` at `shell:437`, `mdq:555`, `git:603`, `github:368`, `rag_pipeline:345`, `write:313`, `read:206`, `delete:314`, `web_search:441`, `cicd:484` (frozen Issue anchors `shell:439`, `mdq:557`, `git:605`, `github:387`, `rag_pipeline:348`, `write:316`, `read:209`, `delete:317`, `web_search:443`, `cicd:485`; shifted chiefly by Plan 011's edits to the ten modules). The whole-repo sweep (`rg -n "mcp_tools" scripts`) shows no in-place mutation of the attribute anywhere (correction 1 to the test anchor: the second test subclass is at `tests/agent/test_startup.py:354` — `_TestServer` with `mcp_tools = []` — not `:727`; that file is 427 lines long; `tests/agent/test_config_permission_cross_server.py:72` verified as cited).
- Consumer signatures verified verbatim: `control_api.py:100` `configure_reconciliation_policies(entries: Iterable[Mapping[str, Any]]) -> None`; `audit_reconciler.py:176-179` `register_audit_reconcilers(entries: Iterable[Mapping[str, Any]], created_epoch_lookup: CreatedEpochLookup) -> int`; `dispatch.py:214` `configure_tool_retry_policies(entries: Iterable[Mapping[str, Any]]) -> None`; `execution_context.py:63-65` `configure_tool_preview_capabilities(entries: Iterable[Mapping[str, object]]) -> None`. Fail-safe docstrings verified: `dispatch.py:215-221` ("tools absent from the map stay non-retryable (fail-safe...)") and `control_api.py:101-106` ("tools absent from the map have no policy"). `McpTool` is a `TypedDict` at `models.py:254` (`:250` at the frozen HEAD). `Sequence` is already imported in `server.py` (`:20`) and `Sequence[McpTool]` is already used at `:476` — the file's in-house style note for the default-shape question (Assumptions Q2).
- Probe claim reproducible per the Issue: the probe changed `:339` to `mcp_tools: list[McpTool] = []` and the four reads to `self.mcp_tools`; mypy/ruff clean on that single file. The ten subclass `list` overrides are type-identical to the `list[McpTool]` default, so the full `uv run mypy scripts` compile of this Plan's shape carries no override-compatibility risk (contrast with the `Sequence` variant — see Risks).
- Baseline verified: `tools/check_docstrings_baseline.txt:187` is the `mcp_servers/server.py	missing separator` row (correction 2: the Issue cites `:190` — the same stale anchor `mcpsrvrev011` recorded; at revalidation HEAD `ea163c7ab` the row sits at `:180`). `tools/check_module_size.py:43` `DEFAULT_LIMIT = 32768` verified. Compat-shim guard verified: `tests/tools/test_check_compat_shims.py:203-217` (`test_mcp_tools_token_form_flagged`, `'"_mcp_tools"'`) — the Plan keeps the live name, so the guard is untouched.
- Docs (correction 3): `rg -n "mcp_tools" docs` does match `docs/22_mcp/mcp_07_tool_schema_export_policy.md:32` — "Each server assigns its `TOOL_LIST` to the `mcp_tools` attribute of its `MCPServer` subclass..." (the Issue's "names no attribute" is understated). That sentence remains true after this change (the ten assignments are untouched; only the base gains a default), so no prose change is needed; the Plan edits no document.
- Dependency census (correction 4): the Issue's "five items touch `server.py`" lists 001/002/003/011 but omits 004. At HEAD: `mcpsrvrev001`'s frozen target table lists `server.py` as "`:378-381` ... read, not edited"; `mcpsrvrev011` (Path A, the path it records) edits only the ten server modules, not `server.py`; `mcpsrvrev004` does edit `server.py` (`:34` import extension, `:45-47` deletion). The real sequential-commit neighbors of 012 in `server.py` are therefore 002 -> 003 -> 004 -> 012. Test baselines verified: `tests/agent/test_startup.py` 17 collected, `tests/agent/test_config_permission_cross_server.py` 5, `tests/mcp_servers -k "posture or startup or reconcil or retry or preview"` 393 collected at the frozen HEAD (412 collected at revalidation HEAD `ea163c7ab`); `tests/agent/test_startup.py` is registered in `tools/test_taxonomy_baseline.txt:133` as a file row (no count), so adding a test does not move any baseline row.

## Problem
- The fallback guards a condition that cannot happen in the repository (all twelve subclasses assign the attribute), and its real effect is to make four bootstrap calls type-blind: `getattr(..., ())` is `Any`, so mypy never checks the value against the four consumers' `Iterable[Mapping[str, Any]]` / `Iterable[Mapping[str, object]]` parameters. A subclass assigning a mistyped tool list or a tuple of malformed policies would first fail inside the policy registries, not at the call boundary.
- The silent-degradation path is real: if a future server relied on the fallback, `configure_reconciliation_policies(())` and `configure_tool_retry_policies(())` would register nothing, and each consumer's documented fail-safe (non-retryable, unreconciled tools) makes the bug look like a deliberate policy choice. Meanwhile `MCPServer.mcp_tools` raises `AttributeError` on the base class (verified at HEAD), so the annotation documents a contract the base itself does not satisfy.

## Reason for Change
- The MCP-server-side counterpart of Frozen Plan `mcpsrvrev010` (guarded attribute read standing in for a checked contract): one default value plus four shorter expressions converts four unchecked `Any` feeds into four checked attribute reads. The batch closes the `getattr`-as-contract family in `scripts/mcp_servers` (009 shared handlers, 010 dedup accessor, 011 cast removal, 012 this).

## Implementation Intent
- Implement the Issue's four-bullet Implementation Intent in its primary variant: give `mcp_tools` the typed default `list[McpTool] = []` (the probe-verified form; Assumptions Q2 records the `Sequence[McpTool] = ()` alternative and why `list` was chosen), replace the four guarded reads with `self.mcp_tools` in place, rewrite the trailing comment to name the real role ("the source of the four policy-bootstrap reads" per Implementation Intent bullet 3, via the Issue's suggested wording "every server overrides with its TOOL_LIST"), and keep the ten subclass assignments byte-identical. Add the small default-readability test.

## Requirements
- `REQ-001`: `MCPServer` defines `mcp_tools` with a value at the class level (`mcp_tools: list[McpTool] = []` with the rewritten comment), so `MCPServer.mcp_tools` is readable on the base class instead of raising `AttributeError` (Issue Required Changes bullet 2, Implementation Intent bullet 1).
- `REQ-002`: the four bootstrap calls read `self.mcp_tools` directly at the same positions and in the same order inside `run_http()` (reconcilers pair at `:411-412`, retry + preview pair at `:430-431`, both before `self._enforce_startup_posture_gate()` at `:433` at the revalidation HEAD), with every other line of the bootstrap block byte-identical (Issue Implementation Intent bullet 2, Constraints bullet 3).
- `REQ-003`: `rg -n "getattr\(self, \"mcp_tools\"" scripts` reports no match, and mypy checks the passed value against each consumer's parameter type (no `Any` flow, no cast, no suppression) (Issue Required Changes bullets 1, 3).
- `REQ-004`: zero behavior change: the ten `mcp_tools = TOOL_LIST` assignments and every `TOOL_LIST` stay byte-identical; the four consumers and their empty-input fail-safes stay byte-identical (`mcp_tools = []` test subclasses must keep producing "no policies registered", not an error); `mcp_tools` is not renamed or aliased (Issue Constraints bullets 1, 4, 5).
- `REQ-005`: static gates pass: `uv run mypy scripts` `Success: no issues found`, `uv run ruff check scripts` clean, `uv run python tools/check_module_size.py` ALL OK (`server.py` shrinks), `uv run python tools/check_docstrings.py` no new failure, `tools/check_docstrings_baseline.txt` diff empty (the `server.py` row survives) (Issue Acceptance bullet 2-3, Constraints bullet 4-5).
- `REQ-006`: one added test pins the base-class default: `MCPServer.mcp_tools` is readable (`"mcp_tools" in vars(MCPServer)`) and empty, so removing the default in the future fails a test instead of surfacing as silently empty policies (Issue Testing Expectations bullet 3).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: typed default + comment rewrite at `:276`; four direct `self.mcp_tools` reads at `:411`/`:412`/`:430`/`:431` | Convert four `Any`-typed guarded reads into checked attribute reads | REQ-001 to REQ-005 | `:276` annotation-only verified at `ea163c7ab` (runtime `AttributeError` re-confirmed), `:405-433` bootstrap block verified verbatim | `test_startup.py` (17), `test_config_permission_cross_server.py` (5) | Verified |
| `tests/agent/test_startup.py` | Modify: add one test asserting the base-class `mcp_tools` default is readable and empty | The default has no coverage today; today `MCPServer.mcp_tools` raises | REQ-006 | `:354` `_TestServer` subclass with `mcp_tools = []` verified (Issue anchor `:727` corrected) | n/a (it is the test) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/control_api.py` | `:100` consumer signature and `:103-104` empty-input fail-safe — unchanged but defines the contract `self.mcp_tools` must satisfy | REQ-002, REQ-004 |
| `scripts/mcp_servers/audit_reconciler.py` | `:176-179` consumer signature — unchanged | REQ-002, REQ-004 |
| `scripts/mcp_servers/dispatch.py` | `:214` consumer signature and `:217-221` fail-safe docstring — unchanged | REQ-002, REQ-004 |
| `scripts/mcp_servers/execution_context.py` | `:63-65` consumer signature — unchanged | REQ-002, REQ-004 |
| `scripts/mcp_servers/models.py` | `:254` `McpTool` TypedDict (`:250` frozen) — the annotation type of the default | REQ-001 |
| The ten `*_server.py` modules | `mcp_tools = TOOL_LIST` assignments at the verified lines must stay byte-identical | REQ-004 |
| `tests/agent/test_config_permission_cross_server.py` | `:72` second test subclass with `mcp_tools = []` driving the fail-safe path | REQ-004 |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | `:32` names the `mcp_tools` assignment contract; verified to stay accurate after the change — unchanged | REQ-004, Documentation Impact |
| `tools/check_docstrings_baseline.txt` | `server.py` row at `:180` (revalidation HEAD; `:187` frozen) must survive unchanged | REQ-005 |
| `tests/tools/test_check_compat_shims.py` | `:203-217` guards the legacy `_mcp_tools` token form — the Plan keeps the live name | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-003): `rg -n "getattr\(self, \"mcp_tools\"" scripts` empty; `rg -n "mcp_tools" scripts/mcp_servers/server.py` shows the declaration with `= []`, the rewritten comment, and four `self.mcp_tools` reads; `PYTHONPATH=scripts uv run python -c "from mcp_servers.server import MCPServer; print(MCPServer.mcp_tools)"` prints `[]` (no `AttributeError`).
- AC-2 (REQ-002): the `run_http()` bootstrap block diff is exactly four call-expression changes; the `:405-410` comment, the audit-client block, and the `self._enforce_startup_posture_gate()` call are byte-identical and in the same order.
- AC-3 (REQ-004): `git diff scripts/mcp_servers` lists only `server.py`; the four consumers, the ten `mcp_tools = TOOL_LIST` lines, and `docs/` show no diff; `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py -q` passes with 18 + 5 collected (17 + 1 new).
- AC-4 (REQ-005): `uv run mypy scripts` `Success: no issues found`; `uv run ruff check scripts tests` clean; `uv run python tools/check_module_size.py` ALL OK (`server.py` smaller than HEAD); `uv run python tools/check_docstrings.py` no new failure; `git diff tools/check_docstrings_baseline.txt` empty.
- AC-5 (REQ-006): the new test passes and fails when the default is removed (verified by a temporary local mutation during implementation, reverted after).

## Tests
- One test added, none removed or rewritten. Run order per the Issue's Testing Expectations: `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py` (17 -> 18, 5), then `uv run pytest tests/mcp_servers -k "posture or startup or reconcil or retry or preview"` (412 collected at the revalidation HEAD), then `uv run pytest tests/mcp_servers`, then the full marker-filtered suite. Per-family registry tests (`tests/mcp_servers/github/test_github_tool_registry.py` and the equivalents) must pass unchanged — the four registries still receive the real tool lists.
- New test (in `test_startup.py`): asserts `"mcp_tools" in vars(MCPServer)` and `MCPServer.mcp_tools == []` with a docstring naming this Plan (a future default removal must fail here, not surface as empty policies).

## Documentation Impact
No document edited: `docs/22_mcp/mcp_07_tool_schema_export_policy.md:32` documents the subclass-assignment contract and stays accurate after the change (verified against its exact wording); the Issue's "names no attribute" claim is corrected but the no-prose-change conclusion holds. No doc gates beyond the standard validation-gate run.

## Assumptions
- Owner-confirmation items proceeded with the recommended option, recorded for override: (1) Issue Question 1 (real inherited attribute vs subclass-only contract): proceed with a real inherited attribute with a default — the four `run_http()` reads already treat `mcp_tools` as the policy source, the Issue's recommended variant is a default value (its alternative, an abstract declaration, contradicts the fail-safe Constraint that empty input must stay legal), and the comment rewrite resolves the recorded ambiguity in favor of the observed role. (2) Issue Question 2 (`list[McpTool] = []` vs `Sequence[McpTool] = ()`): proceed with `list[McpTool] = []`, the Issue's primary suggested form and the only probe-verified variant; the Constraint's own sweep (re-verified: assignments only, no mutation anywhere in `scripts/`) makes the shared-mutable risk inert, and every subclass override is type-identical, eliminating mypy override risk; the `()` variant matches today's fallback exactly and `Sequence` is already imported (`server.py:20`, used at `:476`), so an owner preferring immutability can switch the Plan's one line — recorded as UNK-02. (3) Issue Question 3 (dataclass/abc enforcement): no action (explicitly out of scope; a class-shape decision touching `server_name`/`http_port`/`app_module` belongs to a separate issue).
- Step 8b overlap judgment: `server.py` is also targeted by Frozen Plans `mcpsrvrev002` (`:15`, `:49-50`, `:87-118` deletions), `mcpsrvrev003` (`:52-75` deletion, `:54` comment), and `mcpsrvrev004` (`:34`, `:45-47`) — all strictly above this Plan's `:339`/`:474-494` regions; no design contradiction (they delete or re-point names; 012 only touches the class attribute and the four bootstrap expressions). `mcpsrvrev001` lists `server.py` as read-only in its frozen table (its `:378-381` reference row), and `mcpsrvrev011` Path A does not edit `server.py` — the Issue's dependency list (which named 001/011 but not 004) is corrected in Background. Sequencing: memo1 order 002 -> 003 -> 004 -> 012, separate commits per the Issue's "keep them sequential" rule; 012 re-derives anchors by token from the post-002/003/004 file state. `mcpsrvrev015` (log paths, not yet frozen) is a forward exclusion for its server-module logger lines; if it also edits `server.py` its Plan re-derives from the post-012 state. The post-freeze scan result is recorded in Design.
- Verification corrections recorded against the Issue: test subclass anchor `test_startup.py:354` (not `:727` — file is 427 lines); baseline `server.py` row at `:187` (not `:190`, same stale anchor as mcpsrvrev011; `:180` at revalidation HEAD `ea163c7ab`); `docs/22_mcp/mcp_07_tool_schema_export_policy.md:32` does name `mcp_tools` (Issue said docs name no attribute) but stays accurate, so the no-doc-change conclusion stands; dependency census corrected (004 edits `server.py`; 001 and 011-Path-A do not edit it). All substantive claims (annotation-only declaration with base-class `AttributeError`, four guarded reads verbatim, ten subclass assignments verbatim, consumer signatures, fail-safe docstrings, probe reproducibility, no-mutation sweep, compat-shim guard, size limit) re-verified and hold.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether `mcp_tools` is intended as a real inherited attribute or purely a subclass contract (Issue Question 1) | No maintainer statement; the comment records the ambiguity | Proceed with a real inherited attribute + default + comment rewrite naming the policy-bootstrap role; an owner who wants an abstract-only contract can revert to annotation + a Protocol-level statement | False |
| UNK-02 | Preferred default shape: `list[McpTool] = []` vs `Sequence[McpTool] = ()` (Issue Question 2) | No maintainer statement; the file already uses `Sequence[McpTool]` at `:476` | Proceed with the probe-verified `list[]` form (Assumptions Q2); switching to `()` is a one-line change plus one test assertion (`== ()`), gated by `uv run mypy scripts` re-checking the ten `list` overrides as covariant class-variable overrides | False |
| UNK-03 | Whether `MCPServer` should become a dataclass or use `@abc.abstractmethod` enforcement (Issue Question 3) | No maintainer statement | No action (Issue Out of Scope); a future class-shape issue can decide independently of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | tool-computed | 10 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | tool-computed | 11 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): one default value, four mechanical expression replacements, one comment rewrite, and one added test in two files; the consumers, subclass assignments, and fail-safes are untouched, and the shape is probe-verified.

Key design decisions:
1. **Default value, not an abstract contract** (Assumptions Q1): `MCPServer.mcp_tools = []` makes the annotation live. The default is unreachable in production (all ten subclasses override) and legal for the fail-safe tests (`mcp_tools = []` subclasses keep registering nothing), satisfying both the REQ-001 readability and the Constraint's fail-safe requirement.
2. **`list[McpTool] = []` chosen over `Sequence[McpTool] = ()`** (Assumptions Q2 / UNK-02): probe-verified, type-identical to every existing override, and the shared-mutable hazard is excluded by the no-mutation sweep; the `()` alternative remains a one-line owner switch documented in Unknowns.
3. **Direct reads in place**: each of the four `getattr(...)` expressions becomes `self.mcp_tools` at its exact position — the audout002 ordering (policies before reconcilers at `:411-412`, both before the posture gate at `:433`) is untouched, so the change is purely the lookup mechanism, the same pattern as 010's accessor swap.
4. **One commit, server.py + its bootstrap test**: the attribute default and the direct reads must land together (direct reads against an annotation-only attribute would `AttributeError` on bare-base test doubles), and the new test pins the default in the same commit.

Historical analysis: `mcp_tools` is a legacy field from the per-server tool-list era (the class docstring and the `mcp_07:32` contract sentence both record the subclass-assignment role); the four guarded reads arrived with the audout002 reconciler bootstrap (`:468-473` comment) and the retry/preview registries, each choosing `getattr` for late-binding convenience. 012 converts the last of these into the checked form. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: the change converts four unchecked `Any` feeds into four typed checks mypy performs at the call boundary (a mistyped future `TOOL_LIST` becomes an error at `server.py`, not inside a registry), and the new test closes the current zero-coverage gap on the base attribute (verified: today `MCPServer.mcp_tools` raises). Mutation of the default (someone deleting `= []`) is caught by AC-5's temporary-removal check plus the new test. No coverage dropped.

Operational dependency inspection: `deploy/deploy.sh` rsyncs `scripts/`; the agent and the MCP servers must be restarted after deploy. `/health`, auth, policy registries, and `/v1/tools` output are byte-identical (the ten overrides feed the same `TOOL_LIST` objects); no config key, DB, manifest, or contract change; no user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: default + direct reads + test (one commit)**
   - Target rows: `scripts/mcp_servers/server.py`, `tests/agent/test_startup.py`.
   - [ ] In `server.py`: rewrite `:276` to `mcp_tools: list[McpTool] = []  # tool definitions; every server overrides with its TOOL_LIST`; replace the four `getattr(self, "mcp_tools", ())` arguments at `:411`/`:412`/`:430`/`:431` with `self.mcp_tools` (anchors re-derived by token from the post-002/003/004 file state). In `tests/agent/test_startup.py`: add the base-default test (`"mcp_tools" in vars(MCPServer)`, `MCPServer.mcp_tools == []`, with docstring). Run `rg -n "getattr\(self, \"mcp_tools\"" scripts` (empty), `PYTHONPATH=scripts uv run python -c "from mcp_servers.server import MCPServer; print(MCPServer.mcp_tools)"` (`[]`), `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py -q` (18 + 5), `uv run mypy scripts` (Success), `uv run ruff check scripts tests` (clean), `uv run python tools/check_module_size.py` (ALL OK), `uv run python tools/check_docstrings.py`. AC-5 mutation check: temporarily delete `= []`, confirm the new test fails, revert. (REQ-001 to REQ-006)
2. **Phase 2: regression suite and report**
   - [ ] Run `uv run pytest tests/mcp_servers -k "posture or startup or reconcil or retry or preview"` (412), `uv run pytest tests/mcp_servers`, the full marker-filtered suite, per-family registry tests unchanged, AC-1 to AC-5 statics (`git diff --stat` = exactly two files; baseline/docs/consumer diffs empty), then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02/UNK-03 dispositions. (REQ-004, REQ-005)

### Release units
**Unit**: server.py + test_startup.py | **Phases**: 1 | **Reason**: direct reads require the default to exist; the test asserts the default added in the same edit — one atomic compile-clean change. Its own commit, sequential after 002/003/004 in `server.py` per the Issue's Dependencies rule.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Guarded-read removal | Static | `rg -n "getattr\(self, \"mcp_tools\"" scripts` | Empty (AC-1) |
| Base attribute | Static + runtime | `rg -n "mcp_tools" scripts/mcp_servers/server.py`; `uv run python -c` attribute read | Declaration with `= []`; prints `[]` (AC-1) |
| Bootstrap order | Static | diff review of `run_http()` block | Four expression changes only; comment/gate lines byte-identical (AC-2) |
| Bootstrap tests | Unit | `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py -q` | 18 + 5 pass (REQ-004, REQ-006) |
| Policy-registry filter | Unit | `uv run pytest tests/mcp_servers -k "posture or startup or reconcil or retry or preview" -q` | 412 pass unchanged (393 at the frozen HEAD) |
| Typing | Static | `uv run mypy scripts` | Success; four consumer calls now type-checked (AC-4) |
| Gates | Static | `uv run ruff check scripts tests`; `uv run python tools/check_module_size.py`; `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt docs` | Clean; ALL OK (server.py shrinks); no new failure; baseline/docs diffs empty (AC-4) |
| Diff scope | Static | `git diff --stat` | Exactly `server.py` + `test_startup.py` (AC-3) |
| Whole suite | Unit | `uv run pytest tests/mcp_servers`; marker-filtered full suite | Execution-time baselines green, +1 collected in `tests/agent` |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: a later Plan (`mcpsrvrev015`) edits `server.py` between freeze and execution and shifts anchors. **Mitigation**: all four call lines and the declaration are token-unique strings; every anchor in this Plan is re-derived by token from the execution-time file state. Closed (2026-12-17, after `mcpsrvrev015` froze): `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md` verified that it targets no `server.py` line — its `server.py` references (`:330`, `:451`, `:466`, `:490`) are reference-only rows (the `server_name` consumers stay byte-identical), so the named risk does not materialize; 012 and 015 are also disjoint on code (`server.py` vs the ten `*_server.py` modules) and land as separate commits in memo1 order.
- **Risk**: the shared class-level `[]` default gets mutated in place by future code, leaking into subclasses that do not override. **Mitigation**: verified no mutation exists today; the comment states the override contract; if an owner prefers belt-and-braces, UNK-02's `Sequence[McpTool] = ()` switch (one line + one assertion) is the sanctioned mitigation, not a new `list()` factory.
- **Risk**: the new test passes vacuously if written as `hasattr(MCPServer, "mcp_tools")` on a subclass. **Mitigation**: assertions target `vars(MCPServer)` (the base's own namespace) and the exact `== []` value; AC-5's temporary-removal check proves the test actually fails without the default.
- **Risk**: behavior drift if any consumer distinguishes `()` from `[]` (e.g., falsiness or type checks on `entries`). **Mitigation**: all four consumers take `Iterable[...]` and iterate/skip (verified docstrings); production servers always pass their own `TOOL_LIST` list — the empty default only exists for hypothetical non-overriding subclasses, and the two `mcp_tools = []` tests already exercise the empty-list path against all four registries (they pass today with `[]` via the subclass assignment).
- **Residual**: UNK-01/UNK-02/UNK-03 proceed on the real-attribute / `list[]` / no-class-shape options; owner can revisit any without invalidating the mechanics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | default + direct reads + base-default test | Completed | — | 20261217-212442 | REQ-001 to REQ-006 |
| 2 | Regression suite and report | Completed | — | — | REQ-004, REQ-005 Full validation 2026-12-17: AC-1 getattr sweep empty and base default prints [] (no AttributeError), AC-2 bootstrap diff is exactly four call-expression changes with audout002 comment audit-client block and posture gate byte-identical, AC-3 git diff scripts lists only server.py with consumers ten TOOL_LIST lines and docs diffs empty and startup plus cross-server tests 18 5 pass, AC-4 mypy ruff check_module_size check_docstrings clean and baseline diff empty, AC-5 mutation check confirmed the new test fails without the default and passes after revert; subset 412 4788 full suite 20021 passed 10 skipped and gates --full exit 0; UNK-01 UNK-02 UNK-03 dispositions reported with recommended options implemented |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-203103_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-203103_02_tests_agent_test_startup.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174012_mcpsrvrev012_declare-mcp-tools-attribute.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-084210
- **Evidence revision**: ea163c7abff81fc3786040df263112dd3bd32c09
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/agent/test_startup.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 2, Implementation Intent bullet 1 | `scripts/mcp_servers/server.py` | 1 | AC-1 | Base attribute row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 2, Constraints bullet 3 | `scripts/mcp_servers/server.py` | 1 | AC-2 | Bootstrap order row | Explicit in issue |
| REQ-003 | Issue Required Changes bullets 1, 3 | `scripts/mcp_servers/server.py` | 1 | AC-1 | Guarded-read removal row | Explicit in issue |
| REQ-004 | Issue Constraints bullets 1, 4, 5 | targets + consumer/subclass reference files | 1, 2 | AC-3 | Bootstrap tests + registry filter rows | Explicit in issue |
| REQ-005 | Issue Acceptance bullets 2-3, Constraints bullet 4 | `scripts/mcp_servers/server.py` | 1, 2 | AC-4 | Typing + Gates rows | Explicit in issue (baseline anchor corrected `:190` -> `:187`) |
| REQ-006 | Issue Testing Expectations bullet 3 | `tests/agent/test_startup.py` | 1 | AC-5 | Bootstrap tests row | Explicit in issue (anchor corrected `:727` -> `:354`) |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-203103 -->

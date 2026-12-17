## Goal
- Give the per-tool schema vocabulary a single owner: delete the two unread declarations `TOOL_SCHEMA_V2_FIELDS` (`scripts/mcp_servers/server.py`) and `McpToolProperty` (`scripts/mcp_servers/models.py`) plus the `NotRequired` typing import they orphan, rewrite the surviving `MCP_TOOL_SCHEMA_VERSION` comment to point at the real contract (`shared/tool_metadata.TOOL_FIELD_SET_VERSION` and `shared/resource_scope.validate_tool_schema_v2()`), and change no behavior — the live contract and its 13 producers stay byte-identical.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/mcp_servers/server.py` — delete the `TOOL_SCHEMA_V2_FIELDS` tuple and its comment block (`:57-75` at HEAD) and rewrite only the third comment line of the surviving block (`:54`, "See TOOL_SCHEMA_V2_FIELDS below ...") to name the real owner; `scripts/mcp_servers/models.py` — delete `class McpToolProperty` (`:278-283`, the file tail) and remove `NotRequired` from the typing import (`:9`), whose only annotation use is the deleted class.
- **Out-of-Scope**: `MCP_TOOL_SCHEMA_VERSION` itself (`server.py:55` — live: used at `server.py:573` in the `/v1/tools` payload and imported by agent-side discovery); merging `MCP_TOOL_SCHEMA_VERSION` and `TOOL_FIELD_SET_VERSION` into one value (two documented separate contract fields, `mcp_07:43`); typing `TOOL_LIST` entries with a replacement model; the `_FastAPIApp` protocol in `server.py` (`:78+`, `mcpsrvrev011`); the response-truncation region already handled by `mcpsrvrev002`; `scripts/shared/tool_metadata.py` and `scripts/shared/resource_scope.py` (the enforcement point, byte-identical); all 13 producer `TOOL_LIST` modules; `docs/22_mcp/mcp_07_tool_schema_export_policy.md` (already names the surviving contract and neither deleted name).
- **Dependencies**: independent Plan, but it edits `scripts/mcp_servers/server.py` in the region `:52-75`, adjacent to `mcpsrvrev002`'s deletion region (`:49-118`) in the same file: the Issue demands they not share a commit (and `mcpsrvrev011` likewise edits the same file). Recorded sequencing rule: `mcpsrvrev002` (memo1 order) lands first; this Plan's implementation re-derives its anchor line numbers from the post-002 file state rather than from the HEAD numbers cited here.

## Background
- All Issue claims verified at HEAD `377f13fd7` with corrected anchors: `MCP_TOOL_SCHEMA_VERSION` at `scripts/mcp_servers/server.py:55` with the three-line comment `:52-54` whose third line is "See TOOL_SCHEMA_V2_FIELDS below for the separate per-tool field set."; the `TOOL_SCHEMA_V2_FIELDS` block is the comment `:57-63` (ending "See scripts/shared/resource_scope.py for the validator that enforces this contract.") plus the eleven-name tuple `:64-75`. `rg -n "TOOL_SCHEMA_V2_FIELDS" scripts tests docs registry` returns exactly two matches, both in `server.py` (`:54` comment, `:64` definition); zero importers, zero test references.
- `McpToolProperty` is `scripts/mcp_servers/models.py:278-283` — the tail of the file (283 lines total): `type`, `description` (`Required[str]`) and `minItems` (`NotRequired[int]`). `rg -n "McpToolProperty" scripts tests docs registry` returns exactly the class definition. No `__all__` in `models.py`. The live tool-entry model `McpTool` (`:250-276`) types `inputSchema` as `Required[dict[str, Any]]` (`:262`) and never references `McpToolProperty`, confirming the Issue's "does not match what servers emit" point. `rg -c "NotRequired" models.py` = 3: the import (`:9`), a docstring word (`:257`), and `minItems` (`:283`) — deleting the class orphans the `NotRequired` import name.
- The live vocabulary owner is confirmed: `scripts/shared/tool_metadata.py:75` `TOOL_FIELD_SET_VERSION = "2.1"`, docstring `:13` "the single place the field-set version value is written"; `scripts/shared/resource_scope.py` enforces the fields — `_scope_keys_problems` at `:185`, `_policy_problems` at `:235` (checks `side_effect_class`, `retry_policy`, `reconciliation_policy`, `preview_capability`, `agent_safety_tier` against closed sets, `idempotency_required` bool, and `policy_version == TOOL_FIELD_SET_VERSION` at `:258-259`), `validate_tool_schema_v2` at `:263`. (Anchor corrections against the Issue: it cites the validator region as `:236-270` and `_scope_keys_problems` as `:232`; the live defs are `:185`, `:235`, `:263`.)
- `MCP_TOOL_SCHEMA_VERSION` live sites (Issue anchors corrected): definition `server.py:55`; own use `server.py:573` (`"schema_version": MCP_TOOL_SCHEMA_VERSION` in the `/v1/tools` payload) and docstring mention `server.py:548`; agent side: `scripts/agent/services/mcp_tool_discovery_fetch.py:31` import (`:29` in the Issue is stale) with comparisons at `:206`, `:217`, `:219`, `:227` (`:168-178` in the Issue is stale — that region is `_unified_findings`); docstring citation `scripts/agent/services/mcp_tool_discovery.py:13`; test anchors `tests/agent/services/test_mcp_tool_discovery.py:1337` (import) and `:1349` (`body["schema_version"] == MCP_TOOL_SCHEMA_VERSION`).
- Producers: `rg -c "agent_safety_tier" scripts/mcp_servers` shows exactly 13 `*_tools.py` producer files (cicd 4, file delete 2 / read 9 / write 4, git 10, github tools_file 4 / tools_issues 5 / tools_pull_requests 6 / tools_repository 6, mdq 7, rag_pipeline 4, shell 1, web_search 2) plus the two non-producer matches (`models.py` field declaration, `server.py` comment) — the Issue's "13 producer modules" count holds. `docs/22_mcp/mcp_07_tool_schema_export_policy.md:43` documents the envelope/field-set split and names `validate_tool_schema_v2()` as "the single enforcement point"; the doc mentions neither deleted name.
- Static-tool invisibility (why these survived): `tools/check_docstrings_baseline.txt` records file-level docstring entries for `mcp_servers/server.py` and `mcp_servers/models.py` but no symbol-level entries, and neither name appears in `registry/` manifests or generated docs, so no baseline row or generated table references them. `scan_change_consumers --seed McpToolProperty` lists Testmon candidates (tests that executed `models.py`), all confirmed name-free by the rg sweep — candidates, not consumers.
- History context for the misleading comment: `server.py:58-61` asserts "every TOOL_LIST entry across all 13 producer modules must declare these fields. Schema 2.1 (agentcfg003) ..." while the version value lives in `shared/tool_metadata.py` and the enforcement in `resource_scope.py` — the tuple duplicates a contract another module owns, exactly the drift hazard the Issue describes.

## Problem
- The same eleven-field vocabulary has three written owners (`server.py` tuple, the `mcp_07` doc table, the `resource_scope.py` validator) while the `server.py` copy is read by nobody and is the most visible one — a contributor renaming a policy field would edit the wrong copy first. `McpToolProperty` is the same shape in the type layer: an unreferenced TypedDict whose fields (`type`, `description`, `minItems`) do not match the JSON Schema fragments `McpTool.inputSchema` actually carries, and its deletion also exposes an orphaned `NotRequired` import.

## Reason for Change
- The repository already declares the single-owner rule in prose (`mcp_07:43`) and in code (`tool_metadata.py:13`); deleting the two unread declarations makes the code match its own documented contract rule instead of leaving a look-authoritative decoy next to the live version constant. Deletion of zero-consumer declarations carries no behavior risk.

## Implementation Intent
- Delete exactly the two declarations plus the orphaned import name, rewrite exactly one surviving comment line to point at the real owner, and prove the enforcement layer, the 13 producers, and the agent-side discovery contract are untouched via the Issue's test trio and the acceptance greps. (`Issue AI Implementation Instruction`: "Delete the two declarations, rewrite the surviving comment ... Do not touch the field names themselves.")

## Requirements
- `REQ-001`: `scripts/mcp_servers/server.py` no longer contains `TOOL_SCHEMA_V2_FIELDS` or its `:57-63` comment block; the surviving `:52-54` block keeps its two envelope-version lines and its third line is reworded to name `shared/tool_metadata.TOOL_FIELD_SET_VERSION` and `shared/resource_scope.validate_tool_schema_v2()` as the per-tool field-set owner; `MCP_TOOL_SCHEMA_VERSION` keeps name, value, location, and its `:548`/`:573` uses byte-identical. (Issue Implementation Intent bullets 1 and 3, Constraints bullet 1.)
- `REQ-002`: `scripts/mcp_servers/models.py` no longer contains `class McpToolProperty`, and the typing import (`:9`) drops `NotRequired` (verified sole annotation use is the deleted class) while keeping `Any`, `Literal`, `Required`, `TypedDict`; `McpTool` and every other model byte-identical. (Issue Implementation Intent bullet 2, Constraints bullet 4; the `NotRequired` cleanup is this Plan's verification addition required by ruff F401.)
- `REQ-003`: enforcement and producers are byte-identical: `scripts/shared/tool_metadata.py`, `scripts/shared/resource_scope.py` (`_policy_problems`, `_scope_keys_problems`, `validate_tool_schema_v2` unchanged), all 13 producer `*_tools.py` TOOL_LIST entries, `scripts/agent/services/mcp_tool_discovery_fetch.py`, and `docs/22_mcp/mcp_07_tool_schema_export_policy.md`. (Issue Required Changes bullet 3, Constraints bullets 2-3.)
- `REQ-004`: acceptance statics: `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty" scripts tests docs registry` empty; `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts` still matches `server.py:55,548,573` plus the discovery-fetch import and comparison sites; `uv run mypy scripts` and `uv run ruff check scripts` clean with no new suppression; `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken; `tools/check_docstrings_baseline.txt` needs no change (file-level rows unaffected) and `uv run python tools/check_module_size.py` stays ALL OK (both files shrink). (Issue Acceptance bullets 1-4, Constraints bullet 5.)
- `REQ-005`: no new tests (no behavior change); regression proof is the Issue's suite runs: `tests/agent/services/test_mcp_tool_discovery.py` (109 collected at HEAD), `uv run pytest tests/shared -k "resource_scope or tool_schema"` (67 collected), `tests/mcp_servers` (no module referenced the deleted names), then the full suite. (Issue Testing Expectations.)

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: delete `TOOL_SCHEMA_V2_FIELDS` + comment block (`:57-75`); reword `:54` comment pointer; keep `MCP_TOOL_SCHEMA_VERSION` byte-identical | The unread vocabulary copy the Issue deletes | REQ-001, REQ-004 | `scripts/mcp_servers/server.py:52-75` (region), `:548,573` (live uses of the surviving constant) | `tests/agent/services/test_mcp_tool_discovery.py`, `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/models.py` | Modify: delete `class McpToolProperty` (`:278-283`, file tail); drop `NotRequired` from the typing import (`:9`) | Zero-consumer TypedDict whose deletion orphans the import name | REQ-002, REQ-004 | `scripts/mcp_servers/models.py:278-283`; `rg -c "NotRequired" models.py` = 3 (import, docstring word, `minItems` only) | `tests/mcp_servers/test_models.py` (models coverage), `tests/mcp_servers` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_metadata.py` | `:13` and `:75` — the surviving single owner of the field-set version; must stay byte-identical | REQ-001, REQ-003 |
| `scripts/shared/resource_scope.py` | `:185` `_scope_keys_problems`, `:235` `_policy_problems`, `:263` `validate_tool_schema_v2` — the single enforcement point, byte-identical | REQ-003 |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | `:31` import and `:206-227` comparisons of `MCP_TOOL_SCHEMA_VERSION` — the live consumer proving the constant stays | REQ-001, REQ-004 |
| `scripts/agent/services/mcp_tool_discovery.py` | `:13` docstring citation of the contract; unchanged | REQ-003 |
| `scripts/mcp_servers/mdq/mdq_tools.py` | Largest producer sample (`agent_safety_tier` x7); TOOL_LIST entries unchanged | REQ-003 |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | `:43-48` documents the surviving contract and the field table; expected unchanged | REQ-003, Documentation Impact |
| `tests/agent/services/test_mcp_tool_discovery.py` | `:1337,1349` schema-version contract anchors that must keep passing | REQ-001, REQ-005 |
| `tools/check_docstrings_baseline.txt` | `:182,:187` file-level rows for `models.py`/`server.py`; confirms no symbol-level baseline change | REQ-004 |
| `tools/check_module_size_baseline.txt` | Empty file (uniform 32768 B ceiling) — confirms no baseline row to tighten after the shrink | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty" scripts tests docs registry` is empty; the rewritten `:52-54` comment (in the post-002 file state) names `TOOL_FIELD_SET_VERSION` and `validate_tool_schema_v2` and no longer names the deleted tuple; `rg -n "NotRequired" scripts/mcp_servers/models.py` returns only the `:257` docstring word.
- AC-2 (REQ-001): `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts` matches `server.py` (definition + docstring reference + payload use) and `mcp_tool_discovery_fetch.py` (import + comparisons); `git diff` shows no change to the constant line itself.
- AC-3 (REQ-003): `git diff -- scripts/shared/tool_metadata.py scripts/shared/resource_scope.py scripts/agent/services/mcp_tool_discovery_fetch.py scripts/agent/services/mcp_tool_discovery.py docs/22_mcp/mcp_07_tool_schema_export_policy.md` is empty; the 13 `*_tools.py` producer files are outside the diff; `rg -c "agent_safety_tier" scripts/mcp_servers` still reports the 13 producers (the `server.py` comment match disappears with the block, leaving the producer count unchanged and `models.py`'s field declaration).
- AC-4 (REQ-004): `uv run ruff check scripts`, `uv run mypy scripts` clean, no new suppression; `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken; `uv run python tools/check_module_size.py` ALL OK; `check_docstrings_baseline.txt` unchanged and still passing.
- AC-5 (REQ-005): `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` (109), `uv run pytest tests/shared -k "resource_scope or tool_schema"` (67), `uv run pytest tests/mcp_servers`, and the full marker-filtered suite pass at execution-time baselines; `uv run python tools/generate_reference_table.py --manifests` then `--check` reports no regeneration diff (no manifest or generated doc names the deleted symbols — verified `rg registry/` empty); `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No new tests (Issue Testing Expectations final bullet: "no behavior changes"). Regression proof is three targeted runs plus the full suite: `tests/agent/services/test_mcp_tool_discovery.py` (109 collected at HEAD — the schema-version contract), `uv run pytest tests/shared -k "resource_scope or tool_schema"` (67 collected of 2082 — the field-set validator), then `uv run pytest tests/mcp_servers` (proves no server module imported the deleted names; execution-time baseline 4751 if `mcpsrvrev002` has already landed, 4763 at pure HEAD), then `uv run pytest` (marker-filtered per `rules/toolchain.md` section 7).
- Baselines captured 2026-12-17 at HEAD `377f13fd7`: `tests/mcp_servers/test_mcp_server_base.py` 41, `tests/mcp_servers` 4763, whole suite 1 failed / 19852 passed / 1 skipped — the single failure is `tests/tools/test_check_workitem_structure.py::test_the_live_active_documents_hold_no_template_leftover`, caused by active Plan skeletons and cleared once the Plans are filled; re-capture at execution time.

## Documentation Impact
None. `docs/22_mcp/mcp_07_tool_schema_export_policy.md` already names the surviving contract and contains neither deleted name (`rg -n "TOOL_SCHEMA_V2_FIELDS" docs` empty at HEAD, re-verified for `McpToolProperty`); no docs file is edited, so the `rules/tool-gates.md` docs checkers are not run for edited-file reasons (the standing `run_validation_gates.py --full` still covers docs consistency). `generate_reference_table.py --manifests` regeneration is expected empty-diff and is run and reported (no manifest names the deleted symbols). The rewritten comment is a code comment, not a doc.

## Assumptions
- Owner-confirmation items are proceeded with the recommended option per the batch policy, recorded for override: (1) `TOOL_SCHEMA_V2_FIELDS` is not reserved for a planned agent-side validation pass — delete it (Issue Question 1). Evidence: enforcement is already single-owner in `resource_scope.validate_tool_schema_v2()` as `mcp_07:43` states; discovery (`mcp_tool_discovery_fetch.py`) already validates every entry through that path; nothing imports the tuple, and a future enforcement pass would read the producer entries, not a stale copy in a server module. (2) `McpToolProperty` is not intended public API — delete it (Issue Question 2). Evidence: unexported (no `__all__`), undocumented, unreferenced, and its shape contradicts the live model (`McpTool.inputSchema: Required[dict[str, Any]]` at `models.py:262` never mentions it); public API would require export + docs first.
- Verification corrections recorded against the Issue (claims true, anchors stale): discovery-fetch import is `:31` and comparisons are `:206-227` (Issue cites `:29,168-178`); `resource_scope.py` defs are `_scope_keys_problems` `:185`, `_policy_problems` `:235`, `validate_tool_schema_v2` `:263` (Issue cites `:236-270` and `:232`). All substantive claims (zero consumers, live contract location, 13 producers) re-verified and hold.
- The `NotRequired` removal from `models.py:9` is required by the deletion (ruff F401) and is stated in REQ-002; `Any`, `Literal`, `Required`, `TypedDict` stay (used by `McpTool` and the response models) — confirmed by ruff at implementation.
- Step 8b overlap judgment at freeze: shares `scripts/mcp_servers/server.py` with the Frozen Plan `plans/20261217-071755_mcpsrvrev002_resolve-response-truncation.md`. Judgment: no design contradiction — 002 deletes the truncation region (`:49-50`, `:87-118`) and 003 deletes the schema-vocabulary block (`:57-75`) and rewrites `:54`; disjoint declarations, adjacent regions in one file. Sequencing: 002 lands first (memo1 order, single own commit per the Issue's no-shared-commit rule); 003 re-derives its anchors from the post-002 file state (line numbers shift up by ~40 after 002's deletions). `mcpsrvrev011` (`_FastAPIApp`, same file, later Issue) inherits the same exclusion when planned. Later judgment (2026-12-17, after `mcpsrvrev004` froze): `mcpsrvrev004` (`plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md`) shares both target files with this Plan — in `server.py` it deletes the `ToolArgs` declaration at `:45-47` (adjacent to this Plan's `:57-75` block, disjoint declarations) and extends the models import at `:34`; in `models.py` it adds the `ToolArgs` alias in the module-level vocabulary region while this Plan deletes `McpToolProperty` at the tail and drops `NotRequired` from `:9` (`Any` stays, which 004's alias relies on) — no design contradiction; execution order 003 -> 004, 004 re-derives anchors from the post-003 file state. Later judgment (2026-12-17, after `mcpsrvrev012` froze): `plans/20261217-084210_mcpsrvrev012_declare-mcp-tools-attribute.md` also targets `scripts/mcp_servers/server.py` — it edits the `mcp_tools` class attribute at `:339` and the four bootstrap `getattr` reads at `:474`-`:494`, strictly below this Plan's `:54`/`:57-75` region; no design contradiction; execution order 002 -> 003 -> 004 -> 012, separate commits, and 012 re-derives its anchors by token from the post-002/003/004 file state.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether `TOOL_SCHEMA_V2_FIELDS` is reserved for a planned agent-side validation pass (Issue Question 1) | No maintainer statement | Proceed with deletion per recommendation; the value is recoverable from git if a future pass needs it, and the enforcement path already exists | False |
| UNK-02 | Whether `McpToolProperty` is intended as public API for external tool producers (Issue Question 2) | No maintainer statement | Proceed with deletion; any future public tool-property type must be designed against the actual `inputSchema` fragments, not this class | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Low: deletes a zero-consumer declaration block and reword a comment; live constant untouched | 10 | High (98% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/models.py` | Modify | Low: deletes a zero-consumer TypedDict and one import name | 6 | High (92% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): two files, deletion-only plus one comment reword, zero behavior change, no live symbol touched, no docs edit, no schema change. Path B machinery is unnecessary — every claim is greppable and the enforcement layer is explicitly frozen.

Key design decisions:
1. **Delete both declarations rather than wire or document them**: both are zero-consumer (rg sweep over `scripts`/`tests`/`docs`/`registry` confirms), and the repository already declares the single-owner rule in `mcp_07:43` and `tool_metadata.py:13`; keeping a look-authoritative copy next to the live version constant is the drift hazard the Issue targets (UNK-01/UNK-02 proceed on the recommended deletion).
2. **Reword, do not delete, the surviving comment block**: the first two lines (`:52-53`) document the envelope-version bump rule and stay; only `:54`'s pointer is retargeted from the deleted tuple to `shared/tool_metadata.TOOL_FIELD_SET_VERSION` and `shared/resource_scope.validate_tool_schema_v2()` — matching the Issue's Implementation Intent bullet 1 and Required Changes bullet 2.
3. **Remove the orphaned `NotRequired` import name**: verified the only annotation use is `McpToolProperty.minItems`; leaving it fails ruff F401 and would violate the no-suppression acceptance bullet. `Any`/`Literal`/`Required`/`TypedDict` remain used by `McpTool` and the response models.
4. **Keep `MCP_TOOL_SCHEMA_VERSION` untouched in name, value, and location**: live at three `server.py` sites (`:55`, `:548`, `:573`) and four agent-side comparison sites; its docstring mention at `:548` ("see docstring on MCP_TOOL_SCHEMA_VERSION") is not rewritten by this Plan (the docstring it names belongs to the constant itself and stays accurate — the "See TOOL_SCHEMA_V2_FIELDS below" phrase lives only in the `:54` comment being reworded).
5. **Sequencing against `mcpsrvrev002`**: same-file adjacent region, separate commits, second implementer re-derives anchors (Assumptions Step 8b judgment; Issue Dependencies bullet).

Historical analysis: the tuple and its "Schema 2.1 (agentcfg003)" comment came from the agent-config vocabulary work (`agentcfg003` era) while enforcement later moved to `resource_scope.py`; churn figures are in the Affected areas table (server.py 10 commits/30d, models.py 6). Neither name appears in any manifest, generated doc, or baseline file, so no regeneration or baseline-maintenance step is attached to the deletion.

Validation quality analysis: the current suite already covers everything that will remain live — 109 discovery tests pin the envelope-version contract, 67 shared tests pin the field-set validator, and `tests/mcp_servers` imports every module (a broken import from the deletion would fail there). No coverage gap is introduced because no behavior exists for the deleted names.

Operational dependency inspection: `deploy/deploy.sh` rsyncs `scripts/` only for these two files — modified existing paths only, no new module, no config key, no migration, no service behavior change. Dependency files untouched. No user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change; `TOOL_FIELD_SET_VERSION` value and the reason-code/field vocabularies are explicitly frozen.

## Implementation steps
1. **Phase 1: Delete the vocabulary copy in `server.py`**
   - [ ] In `scripts/mcp_servers/server.py` (post-`mcpsrvrev002` state — re-derive anchors from the current file, HEAD map: comment `:57-63`, tuple `:64-75`, surviving block `:52-54`): delete the `TOOL_SCHEMA_V2_FIELDS` comment block and tuple; reword the third line of the `MCP_TOOL_SCHEMA_VERSION` comment to `# The per-tool field set is owned by shared/tool_metadata.TOOL_FIELD_SET_VERSION and enforced by shared/resource_scope.validate_tool_schema_v2().` (REQ-001). Run `uv run ruff check scripts/mcp_servers/server.py` and `uv run mypy scripts/mcp_servers/server.py`. Do not commit alone (Release unit). (REQ-001; row 1)
2. **Phase 2: Delete the type-layer copy in `models.py`**
   - [ ] In `scripts/mcp_servers/models.py`: delete `class McpToolProperty` (`:278-283`) and remove `NotRequired` from `from typing import Any, Literal, NotRequired, Required, TypedDict` (`:9`) (REQ-002). Run `uv run ruff check scripts/mcp_servers/models.py` (no F401 in either direction), `uv run mypy scripts/mcp_servers`, and `uv run pytest tests/mcp_servers/test_models.py tests/agent/services/test_mcp_tool_discovery.py tests/shared -k "resource_scope or tool_schema" -q` scoped runs. Commit Phases 1-2 as one change (both deletions are the Issue's single declared action). (REQ-002; row 2)
3. **Phase 3: Full validation and report**
   - [ ] Run `uv run pytest tests/mcp_servers -q`, `uv run pytest` (marker-filtered), the AC-1/AC-2/AC-3 greps and `git diff` emptiness checks, `lint-imports`, `check_module_size.py`, `check_docstrings_baseline` (via its checker), `generate_reference_table.py --manifests` + `--check` (expected empty-diff), then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02 disposition. (AC-1 to AC-5)

### Release units
**Unit**: both deletions | **Phases**: 1, 2 | **Reason**: the Issue defines one action ("delete the two declarations, rewrite the surviving comment"); at a Phase-1-only commit the repository still contains the second orphan declaration, and splitting adds no validation benefit since neither phase can break the other. Phase 3 is validation/report only.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Discovery contract (live constant) | Unit (run first per the Issue) | `uv run pytest tests/agent/services/test_mcp_tool_discovery.py -q` | 109 collected, all pass |
| Field-set validator | Unit | `uv run pytest tests/shared -k "resource_scope or tool_schema" -q` | 67 collected, all pass |
| Server modules | Unit | `uv run pytest tests/mcp_servers -q` | Execution-time baseline (4751 if 002 landed), all pass |
| Absence greps | Static | `rg -n "TOOL_SCHEMA_V2_FIELDS\|McpToolProperty" scripts tests docs registry` | Empty in all four trees (AC-1) |
| Live-constant greps | Static | `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts` | Definition + own payload use + agent import/comparisons remain (AC-2) |
| Untouchable paths | Static | `git diff -- scripts/shared/tool_metadata.py scripts/shared/resource_scope.py scripts/agent/services/mcp_tool_discovery.py scripts/agent/services/mcp_tool_discovery_fetch.py docs/22_mcp/mcp_07_tool_schema_export_policy.md` and the 13 `*_tools.py` producers | Empty (AC-3) |
| Static gates | Static | `uv run ruff check scripts`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; docstrings checker; `uv run vulture scripts/ --min-confidence 80` | Clean / 10 kept 0 broken / ALL OK / baseline unchanged / no new findings |
| Generated docs | Static | `uv run python tools/generate_reference_table.py --manifests` then `--check` | No diff (no manifest names the deleted symbols) |
| Whole batch | Unit suite | `uv run pytest` (marker-filtered per `rules/toolchain.md` section 7), then `uv run python tools/run_validation_gates.py --full` | Execution-time baselines green; diff-cover >= 90 (deletions contribute no uncovered lines) |

## Risks
- **Risk**: a hidden consumer (dynamic getattr, string-dispatch, star-import) uses a deleted name. **Mitigation**: rg sweep across all four trees found only definition sites; `McpToolProperty` has no `__all__`; `tests/mcp_servers` + `tests/agent/services` + full suite import and exercise every server module, so any missed reference fails loudly at import or call time.
- **Risk**: the comment reword at `:54` diverges from `mcp_07:43`'s wording and the pair drifts. **Mitigation**: the new pointer names the same two symbols `mcp_07` names (`TOOL_FIELD_SET_VERSION`, `validate_tool_schema_v2`); AC-3 keeps `mcp_07` byte-identical so the docs remain the canonical phrasing.
- **Risk**: same-file collision with the already-landed `mcpsrvrev002` or later `mcpsrvrev011`. **Mitigation**: Scope + Step 8b judgment mandate separate commits and anchor re-derivation from the post-previous file state; memo1 order lands 002 before 003.
- **Risk**: `NotRequired` removal accidentally breaks a type annotation not seen by the rg (e.g. a comment-embedded annotation read by mypy). **Mitigation**: `rg -c "NotRequired"` census (3: import, docstring word, minItems) plus mypy/ruff runs immediately after Phase 2.
- **Residual**: UNK-01/UNK-02 proceed on recommended deletions; if the owner later reserves either name, it is re-introduced from git history as a fresh design with tests, not restored silently.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `TOOL_SCHEMA_V2_FIELDS` block; reword `:54` pointer | Completed | — | 20261217-133755 | REQ-001 |
| 2 | Delete `McpToolProperty` + orphaned `NotRequired` import | Completed | — | 20261217-133755 | REQ-002; commit with step 1 |
| 3 | Full validation and report | Completed | 20261217-131500 | 20261217-133400 | AC-1 to AC-5 gates green: discovery 109, validator 67, test_models 12, tests/mcp_servers 4770 passed 4 skipped (= post-002 baseline, 4751 expectation outdated); run_validation_gates --full Pass incl. filtered full suite + diff-cover + pre-commit; AC-1 to AC-5 pass; vulture 9 findings unchanged (server.py middleware_type row shifted line, pre-existing); UNK-01/UNK-02 proceeded as deletion per owner default |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-131111_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-131111_02_scripts_mcp_servers_models.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174003_mcpsrvrev003_delete-unused-schema-vocabulary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-073131
- **Evidence revision**: 377f13fd739dfc2f0e57f2fb5a521d7c2c6914d7 — the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/models.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary, Implementation Intent bullets 1/3, Constraints bullet 1 | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2 | Discovery contract row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 2, Constraints bullet 4 | `scripts/mcp_servers/models.py` | 2 | AC-1 | Server modules row | Explicit in issue (import cleanup added) |
| REQ-003 | Issue Required Changes bullet 3, Constraints bullets 2-3 | N/A: no edit — preservation rows in Reference Files | 1, 2, 3 | AC-3 | Untouchable paths row | Explicit in issue |
| REQ-004 | Issue Acceptance bullets 1-4, Constraints bullet 5 | `scripts/mcp_servers/server.py`, `scripts/mcp_servers/models.py` | 3 | AC-4 | Static gates row | Explicit in issue |
| REQ-005 | Issue Testing Expectations | N/A: no edit — existing tests | 2, 3 | AC-5 | Discovery/validator/server rows | Explicit in issue |

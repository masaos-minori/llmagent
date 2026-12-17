## Goal
- Delete the zero-consumer action vocabulary `scripts/shared/action_result.py` together with its unit test, its two baseline entries (`check_docstrings_baseline.txt`, `test_taxonomy_baseline.txt`), the `shared_02_02` section 7 that presents it as "agent action routing", and the `ActionResult` name in the `shared_02_01` grouping list — in one commit; the live `ConversationActionType`/`ConversationActionResult` pair in `agent/services/` stays untouched.

## Priority
Medium

## Scope
- **In-Scope**: delete `scripts/shared/action_result.py` (701 B, 30 lines); delete `tests/shared/test_action_result.py` (2637 B, 85 lines, 15 collected); delete the baseline row `shared/action_result.py` at `tools/check_docstrings_baseline.txt:225` (revalidation HEAD `632771286`; `:232` at the original HEAD — see Assumptions); delete the baseline row `tests/shared/test_action_result.py` at `tools/test_taxonomy_baseline.txt:184` (unchanged anchor); delete section 7 (`## 7. ActionResult (shared/action_result.py)`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:32-36` including its `---` separator, so exactly one separator remains between section 6 and section 7a); remove `ActionResult` from the grouping list at `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32`, leaving "Agent action and tool metadata: `ToolSpec`, `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`."
- **Out-of-Scope**: `scripts/agent/services/models.py` (`ConversationActionResult`, `:184-187`), `scripts/agent/services/enums.py` (`ConversationActionType`, `:33`), `scripts/agent/services/conversation_service.py`, `tests/agent/services/test_conversation_service.py` — the live pair, similar names only; moving `ActionType` into `agent/services/enums.py` (explicitly forbidden by the Issue); `shared/tool_spec.py`, `shared/transport_dto.py`, `shared/tool_registry.py`, `shared/runtime_tool.py` (cohabitants of `shared_02_02`, unchanged); renumbering `shared_02_02` sections (`7a`, `7c`, `7d`, `7e` stay as they are); other `shared/` small modules kept by the 2 KB merge review (`tool_spec.py` 1540 B, `tool_lifecycle.py` 815 B).
- **Dependencies**: independent of other `mcpsrvrev` items code-wise. It shares `tools/check_docstrings_baseline.txt` with landed Plans `mcpsrvrev005`/`006`/`007` (their rows removed by their own commits) and Frozen Plans `crawlrev011` and `flowrev020` — this Plan removes the distant row `:225` at the revalidation HEAD, all edits token-located and mutually distinct; separate commits, each implementer locates rows by module-path token. It shares `tools/test_taxonomy_baseline.txt` with no other active Plan found (revalidation confirms: the target row is still at `:184`, file 244 rows).

## Background
- All Issue claims verified at HEAD `377f13fd7` with four anchor corrections. `scripts/shared/action_result.py` is 701 B / 30 lines (Issue says 31 — correction 1): docstring "Universal action/result contract for all machine-interpreted outputs.", `from __future__ import annotations`, `from dataclasses import dataclass, field`, `from typing import Any, Literal`, `ActionType = Literal["continue", "call_tool", "retrieve_more_context", "ask_user", "fail", "retry"]` (written multi-line at `:11-18`), and `@dataclass(frozen=True) class ActionResult` (`:21-30`) with fields `action/reason/required_context/payload/errors/confidence` — semantically identical to the Issue snippet.
- Reference sweep (`rg -n "action_result|ActionResult|ActionType" scripts tests docs tools registry`): production importers zero (no `from shared.action_result import` anywhere; `scripts/shared/__init__.py` has no match — no re-export, verified); test importer only `tests/shared/test_action_result.py:9` (`from shared.action_result import ActionResult` — correction 2: the import is at `:9`, not `:8`); baseline rows `tools/check_docstrings_baseline.txt:232` (`shared/action_result.py`, "missing separator" — correction 3: the Issue cites `:238`; the live row is `:232`; revalidation at HEAD `632771286`: the row moved to `:225` after Plans 017/005/006/007 removed six rows above it) and `tools/test_taxonomy_baseline.txt:184` (`tests/shared/test_action_result.py`, reason names `issues/done/20261119-145310_cliplc012_characterization-test-split.md` — anchor confirmed, unchanged at revalidation; the file itself is 244 rows at the revalidation HEAD, not the 184 rows implied by the Plan's AC-2 wording — remote commits grew it); `registry/manifests` contains no `action_result` row (the only matches are `ConversationActionType`/`ConversationActionResult` at `registry/manifests/agent_api.yaml:1220/:1239` — the live agent pair).
- The live pair is verified and distinct: `scripts/agent/services/models.py:184 class ConversationActionResult` with `action: ConversationActionType` at `:187` (Issue cites `:172/:175` — correction 4, stale anchors); consumed by `scripts/agent/services/conversation_service.py:14-15` (imports), `:28`, `:40`, `:51`; asserted by `tests/agent/services/test_conversation_service.py:67/:105/:208` (Issue cites `:65/:100/:203`); defined as `StrEnum` at `scripts/agent/services/enums.py:33`. The generated reference table rows mentioning `ActionResult`-like names are `docs/23_agent/agent_14_reference-api-subpackages-generated.md:160/:164/:217` and name only `ConversationActionResult`/`ConversationActionType` (Issue cites `:168/:172/:223`); no generated row names `shared/action_result.py`.
- Dead vocabulary verified: `rg -n "retrieve_more_context" scripts` and `rg -n "ask_user" scripts` match only `scripts/shared/action_result.py:14-15`; none of the six `ActionType` values appears in `scripts/agent` as a decision vocabulary.
- Test file verified: 2637 B / 85 lines; three classes `TestActionResultDefaults` (`test_action_is_required`, `test_defaults_are_empty`, `test_frozen_immutable`), `TestActionResultAllTypes` (parametrized `test_valid_action_types`), `TestActionResultFields` (6 field tests); 15 collected; `tests/shared` collects 2082 at the original HEAD and 2087 at the revalidation HEAD `632771286` (remote commits added 5 tests since the freeze; 2072 after deletion, the -15 delta unchanged).
- Docs verified: `shared_02_02:32-36` is exactly `## 7. ActionResult (shared/action_result.py)` (`:32`), body sentence "A generic machine-decidable schema (an `ActionType` enum plus a frozen dataclass) for agent action routing." (`:34`), and a `---` separator (`:36`) before `## 7a. ToolSpec` (`:38`); the previous section's own `---` (`:30`) stays, so deleting `:32-37` (heading through separator+blank) leaves separators balanced and the non-contiguous numbering (`7a`, `7c`, `7d`, `7e`) untouched. `shared_02_01:32` matches the Issue verbatim. `rg -ln "ActionResult" docs` = `agent_14` (Conversation pair, stays) + the two `docs/40_shared/` documents (both edited here).
- Baseline coupling verified: `tools/check_docstrings.py` fails on baseline entries naming missing modules (recorded for `mcprev010`/`mcpsrvrev005`); `tools/test_taxonomy_baseline.txt:1-5` header states entries are removed when a module is classified and `check_test_taxonomy.py` reports baseline modules that have become classified or gone — so deleting the test file without deleting its row would make the checker fail; both rows must ride the same commit as the file deletions.
- Deploy behavior: `deploy/deploy.sh:76` rsyncs `scripts/` with `--delete` (deployed copy removed automatically); `:212` rsyncs `docs/` (edited documents propagate).

## Problem
- A module whose docstring claims a universal role with zero consumers is a naming trap: `ActionResult`/`ActionType` is the obvious import target for "what did the agent decide to do", and adopting it would create a fourth parallel action vocabulary beside `ConversationActionType`, the `agent/shared/tool_models.py` tool-call state vocabulary, and the dispatch outcome strings the MCP servers return. Six of the six `ActionType` values (`retrieve_more_context`, `ask_user` verified, plus `continue`/`call_tool`/`fail`/`retry` as a decision vocabulary) never entered the codebase.
- The documents are the damaging half: `shared_02_02` §7 asserts a responsibility ("for agent action routing") and `shared_02_01:32` groups `ActionResult` under "Agent action and tool metadata", both telling a reader the agent has a shared action schema. It does not — its action result is `ConversationActionResult` — so the docs actively advertise a phantom contract.

## Reason for Change
- Deletion, not consolidation or wiring: `ActionResult` has no consumer to merge into, and the nearest same-concept type (`ConversationActionResult`) lives in `agent/`, which `shared/` must not import (`skills/DESIGN.md` import-layer contract, enforced by import-linter cross-package contracts — merging would invert the boundary). No issue, manifest, ADR, or plan requests an action-routing layer, so wiring is speculative. The repository's recorded convention for this exact shape is deletion of module + test + baseline lines in one commit — the `agent/shared/enums.py`/`agent/shared/exceptions.py` signpost deletions (`mcprev010`); this is the `shared/` analogue.

## Implementation Intent
- Execute the Issue's five-bullet deletion list in one commit; rename and relocate nothing. (`Issue AI Implementation Instruction`: "Delete the module, its test file, the two baseline lines, the `shared_02_02` section 7, and the `ActionResult` name in `shared_02_01:32` in one commit. Do not rename or relocate the concept, and do not touch the `agent/services/` conversation action types.")

## Requirements
- `REQ-001`: `scripts/shared/action_result.py` and `tests/shared/test_action_result.py` are deleted; no replacement, move, or rename of `ActionResult`/`ActionType` is created, and nothing is added to `agent/services/enums.py` (Issue Implementation Intent bullets 1, 5).
- `REQ-002`: the rows `shared/action_result.py` (`tools/check_docstrings_baseline.txt:232` at HEAD) and `tests/shared/test_action_result.py` (`tools/test_taxonomy_baseline.txt:184`) are removed in the same commit as the file deletions, because both checkers fail on baseline entries naming gone modules (Issue Implementation Intent bullet 2, Constraints bullet 1).
- `REQ-003`: `shared_02_02` loses section 7 (`:32-36` region including its `---` separator) with surrounding separators balanced and no renumbering of `7a`/`7c`/`7d`/`7e`; `shared_02_01:32` loses only the `ActionResult` name and keeps the rest of the grouping row (Issue Implementation Intent bullets 3-4).
- `REQ-004`: untouched-file proof: `agent/services/models.py`, `agent/services/enums.py`, `agent/services/conversation_service.py`, `tests/agent/services/test_conversation_service.py`, `shared/tool_spec.py`, `shared/transport_dto.py`, `shared/tool_registry.py`, `shared/runtime_tool.py` byte-identical; `git diff` shows exactly the six Scope paths (Issue Constraints bullets 2-3).
- `REQ-005`: acceptance statics: `rg -n "action_result" scripts tests tools docs registry` returns no match; `rg -n "ActionResult|ActionType" scripts tests docs` matches only `ConversationActionType`/`ConversationActionResult` symbols (nothing in `scripts/shared/`, `tests/shared/`, or `docs/40_shared/`); `uv run python tools/check_docstrings.py` reports no new failure; `uv run python tools/check_test_taxonomy.py` passes; `uv run python tools/check_module_size.py` ALL OK (Issue Required Changes, Acceptance bullets).
- `REQ-006`: regression proof: `uv run pytest tests/shared -q` before/after (2082 -> 2067 collected, delta = the 15 deleted); `uv run pytest tests/agent/services/test_conversation_service.py` passes unchanged; full marker-filtered suite passes; static gates `uv run ruff check scripts tests`, `uv run mypy scripts` clean (Issue Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/action_result.py` | Delete | Zero-consumer action vocabulary; six literal values never entered the codebase | REQ-001, REQ-005 | Sweep: self + test + baselines + 2 docs only | post-deletion suite runs | Verified |
| `tests/shared/test_action_result.py` | Delete | Only consumer of the deleted module | REQ-001, REQ-006 | 15 collected at `:9` import; 3 classes | n/a (file itself is the test) | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the one row at `:225` (revalidation HEAD; `:232` at the original HEAD) | Checker fails on baseline entries naming missing modules | REQ-002, REQ-005 | `tools/check_docstrings_baseline.txt:225` row `missing separator` | `tools/check_docstrings.py`, `tests/tools` docstrings-checker tests | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify: remove the one row at `:184` | Checker reports baseline modules that have become classified or gone | REQ-002, REQ-005 | `tools/test_taxonomy_baseline.txt:184` row + header rule `:1-5` | `tools/check_test_taxonomy.py` | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: delete section 7 (`:32-36` region + its separator) | Documents a phantom "agent action routing" responsibility | REQ-003, REQ-005 | §7 at `:32-34`, separator `:36`, `## 7a` at `:38` | docs gates (`check_docs_structure.py` separator balance, `check_docs_content_policy.py`) | Verified |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify: remove `ActionResult` from the `:32` grouping row | Groups a deleted type under live-consumer vocabulary | REQ-003, REQ-005 | `:32` verified verbatim | docs gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/models.py` | Live pair `ConversationActionResult` (`:184`, field `:187`); must stay byte-identical | REQ-004 |
| `scripts/agent/services/enums.py` | Live `ConversationActionType` (`:33`); must stay byte-identical; explicitly not a move target | REQ-004, Assumptions Q1 |
| `scripts/agent/services/conversation_service.py` | The only real action-result consumer (`:14-15/:28/:40/:51`) — proves the shared module is not it | Background, REQ-004 |
| `tests/agent/services/test_conversation_service.py` | Proves the live pair is independent of the deletion; runs unchanged as the regression witness | REQ-006 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated rows `:160/:164/:217` name only the Conversation pair; confirms no generated-table regeneration is needed | Background, REQ-005 |
| `tools/test_taxonomy_baseline.txt` | Header `:1-5` states the baseline rule this Plan's row deletion follows | REQ-002 |
| `deploy/deploy.sh` | `:76` scripts rsync `--delete`; `:212` docs rsync — deployed copies converge automatically | Operational verification |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-005): `rg -n "action_result" scripts tests tools docs registry` is empty; `rg -n "ActionResult|ActionType" scripts tests docs` matches only `ConversationActionType`/`ConversationActionResult` names; both deleted paths staged as deletions.
- AC-2 (REQ-002): `rg -n "action_result" tools/check_docstrings_baseline.txt tools/test_taxonomy_baseline.txt` is empty; `uv run python tools/check_docstrings.py` clean (docstrings baseline down by exactly 1 row: 245 rows at the revalidation HEAD after 017/005/006/007 removed theirs, 244 after this Plan); `tools/test_taxonomy_baseline.txt` down by exactly 1 row (244 rows at the revalidation HEAD, 243 after this Plan); `uv run python tools/check_test_taxonomy.py` passes; `uv run python tools/check_module_size.py` ALL OK.
- AC-3 (REQ-003): `docs/40_shared/shared_02_02` contains no `ActionResult` and no section-7 heading, `---` separators stay balanced around section 6/7a, `7a`/`7c`/`7d`/`7e` unchanged; `shared_02_01:32` reads "Agent action and tool metadata: `ToolSpec`, `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`."; docs gates pass on both edited documents.
- AC-4 (REQ-004, REQ-006): `git diff --stat` lists exactly the six Scope paths; the four `agent/services` files and four surviving `shared` DTO modules show empty diffs; `uv run pytest tests/shared -q` drops exactly 15 collected; `uv run pytest tests/agent/services/test_conversation_service.py` passes unchanged; `uv run pytest` (marker-filtered) passes; `uv run ruff check scripts tests` and `uv run mypy scripts` clean; `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No new tests (deleting unreachable vocabulary removes no reachable coverage — Issue Testing Expectations). Sequence: `uv run pytest tests/shared -q` before/after (2082 -> 2067 at the original HEAD; 2087 -> 2072 at the revalidation HEAD; assert the -15 delta, re-capture the absolute at execution time if earlier batch commits changed it), `uv run pytest tests/agent/services/test_conversation_service.py` (live-pair witness), then the full marker-filtered suite.
- Execution-order note: 005/006/007 land before 008 (memo1 order) but touch no `tests/` collection under `tests/shared`, so the 2082 -> 2067 delta is stable for this Plan.

## Documentation Impact
Two documents edited (the documentation half of this issue): `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` loses section 7; `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32` loses one name. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited documents per `rules/tool-gates.md` — the content-policy and consistency gates are what catch a document naming a module that no longer exists. No manifest or generated-table row names the module (`registry/manifests` and `agent_14` verified), so no regeneration; `generate_reference_table.py --check` must still be green.

## Assumptions
- Owner-confirmation items proceeded with the recommended option, recorded for override: (1) Issue Question 1 — the six `ActionType` values are not reserved vocabulary: no manifest, ADR, plan, or test describes an action-routing/planner layer, and `retrieve_more_context`/`ask_user` appear nowhere else in `scripts/`; recommended deletion (a future planner layer defines its vocabulary against its real design, as the Issue's Out-of-Scope says). (2) Issue Question 2 — `shared/` is not the home of cross-package action vocabulary: `skills/DESIGN.md` and the import-linter contracts keep `shared/` free of `agent/` imports, the live pair is agent-owned, and moving `ConversationActionResult` into `shared/` would invert the boundary; recommended no-move + deletion. (3) Issue Question 3 — no Needs-Confirmation marker left in `shared_02_02`: the Issue's Implementation Intent and AI Instruction both name section deletion, and a marker would have to be registered per `rules/tool-gates.md` for information a reader cannot act on; deletion keeps the docs matching the code, and the vocabulary stays recoverable from git history.
- Verification corrections recorded against the Issue: docstrings baseline row is at `:232` (not `:238`); the test import is at `:9` (not `:8`); the module is 30 lines (not 31); the live-pair anchors are `models.py:184/:187`, `conversation_service.py:14-15/:28/:40`, `test_conversation_service.py:67/:105/:208`, and `agent_14` rows `:160/:164/:217` (the Issue's `:172/:175`, `:15-16,27,39`, `:65/:100/:203`, `:168/:172/:223` are stale). All substantive claims (zero production importers, no re-export, dead literals, live-pair independence, baseline coupling, docs wording) re-verified and hold.
- Step 8b overlap judgment at freeze: `tools/check_docstrings_baseline.txt` shared with Frozen Plans `mcpsrvrev005` (`:156`), `mcpsrvrev006` (`:147`), `mcpsrvrev007` (`:157-160`), `crawlrev011` (two `rag/ingestion/` rows), `flowrev020` (two `agent/` rows) — this Plan removes the distant row `:232`; mutually distinct token-located rows, compatible, separate commits in memo1 order, later Plans re-deriving positions. `tools/test_taxonomy_baseline.txt` and both `docs/40_shared/` documents have no other Frozen-Plan target. Post-freeze run (2026-12-17): 1 finding — `tools/check_docstrings_baseline.txt` targeted by 6 Frozen Plans (crawlrev011, flowrev020, 005, 006, 007, and this Plan) — judged compatible as above (this Plan's row `:232` is distant from the github rows `:147`/`:156`/`:157-160`); no overlap reported for the other five target files.
- Revalidation at HEAD `632771286` (2026-12-17, Step 3a of this conversion): all substantive claims re-verified and hold (module 701 B / 30 lines; test 2637 B / 85 lines / 15 collected with the import at `:9`; sweeps name only self/test/two baselines/two docs; dead literals `retrieve_more_context`/`ask_user` match only `action_result.py:14-15`; live pair `models.py:184/:187`, `enums.py:33`, `agent_14:160/:164/:217` unchanged; docs section 7 at `shared_02_02:32-36` verbatim with separator `:36` and `## 7a` at `:38`; `shared_02_01:32` verbatim). Anchor shifts: the landed Plans 017/005/006/007 removed six rows above this Plan's, moving `shared/action_result.py` from `:232` to `:225` (file 245 rows at this HEAD, 244 after this Plan); the taxonomy row `:184` is unmoved but its file grew to 244 rows via remote commits (243 after this Plan); `tests/shared` collects 2087 at this HEAD (2072 after deletion, -15 delta unchanged).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the six `ActionType` values were reserved for a planned action-routing/planner layer (Issue Question 1) | No maintainer statement; no manifest/ADR/plan/test | Proceed with deletion per recommendation; a future layer designs its own vocabulary | False |
| UNK-02 | Whether `shared/` should host cross-package action vocabulary (Issue Question 2) | No maintainer statement; DESIGN.md/import-linter keep shared free of agent imports | Proceed with deletion, no move; relocating `ConversationActionResult` would invert the boundary | False |
| UNK-03 | Whether docs should carry a Needs-Confirmation marker instead of deleting section 7 (Issue Question 3) | No maintainer statement | Proceed with deletion per the Issue's Implementation Intent; a marker would need `rules/tool-gates.md` registration | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/action_result.py` | Delete | Low: zero production importers (verified sweep) | 0 | High (75% single author) | not applicable (rsynced) |
| `tests/shared/test_action_result.py` | Delete | Low: removes 15 tests of an unreachable module | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: one row removal in lockstep with the module deletion | 12 | High (100% single author) | not applicable (not rsynced) |
| `tools/test_taxonomy_baseline.txt` | Modify | Low: one row removal in lockstep with the test deletion | 4 | High (100% single author) | not applicable (not rsynced) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low: one section removal, docs gates verify | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` | Modify | Low: one name removed from a grouping row | 3 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): six files, deletion-only plus two baseline rows and two surgical doc edits, zero behavior change, no live symbol touched. Path B machinery is unnecessary — every claim is greppable and the surviving concept (`ConversationActionResult`) is an explicitly untouched neighbor, not a merge target.

Key design decisions:
1. **Delete, do not consolidate or wire**: no consumer to merge into; merging with `ConversationActionResult` would invert the `shared`-is-a-leaf import contract (`skills/DESIGN.md`, import-linter); wiring a routing layer is out of scope because no artifact requests one (Issue Reason for Change; UNK-01).
2. **Naming-trap prevention**: the deletion also forbids re-creating `ActionResult`/`ActionType` in `agent/services/enums.py` — the agent's decision vocabulary is `ConversationActionType`, and the Issue's Implementation Intent bullet 5 makes a second vocabulary an explicit defect, not a style choice.
3. **Atomicity rule**: module + test + both baseline rows land in one commit: `tools/check_docstrings.py` fails on baseline entries naming missing modules and `tools/check_test_taxonomy.py` reports baseline modules gone/classified (`test_taxonomy_baseline.txt:1-5` header) — any split ships a checker-breaking intermediate state.
4. **Docs deletions are contract corrections, not cleanup**: §7 and the grouping name are the only artifacts making the phantom contract readable; deleting the module while keeping them would leave docs naming a non-existent module — a failure mode the docs content-policy/consistency gates catch (Documentation Impact). Section-number non-contiguity (`7a`, `7c`) means no renumbering churn.
5. **Two baseline files, same rule**: this is the only Plan in the batch so far touching `tools/test_taxonomy_baseline.txt`; the token-located-row rule from 005/006/007 applies unchanged to `tools/check_docstrings_baseline.txt:232`.

Historical analysis: the module arrived with the cliplc012 characterization-test split era (its taxonomy-baseline row names `issues/done/20261119-145310_cliplc012_characterization-test-split.md`) and was characterized, never wired — the same signpost pattern `mcprev010` deleted for `agent/shared/enums.py`/`agent/shared/exceptions.py`. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: the deletion removes 15 tests that cover only the deleted dataclass. The reachable action-result behavior (`ConversationActionResult` in the conversation service) is covered by `tests/agent/services/test_conversation_service.py` and stays intact — that suite's unchanged pass is the independence proof. No coverage gap.

Operational dependency inspection: `deploy/deploy.sh:76` (`scripts/ --delete`) and `:212` (`docs/`) remove/propagate the deployed copies automatically; tests/tools paths are not deployed; no config key, manifest, migration, or service behavior change. No user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: Delete module, test, baseline rows, docs section/name in one commit**
   - [ ] Delete `scripts/shared/action_result.py` and `tests/shared/test_action_result.py`; remove the row `shared/action_result.py` from `tools/check_docstrings_baseline.txt` (revalidation HEAD `:225`; locate by token) and the row `tests/shared/test_action_result.py` from `tools/test_taxonomy_baseline.txt` (HEAD `:184`; locate by token); delete section 7 of `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` (`## 7. ...` heading through its `---` separator, HEAD `:32-36`) leaving one balanced separator before `## 7a`; remove `ActionResult`, from the grouping row at `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` (`:32`). Run `rg -n "action_result" scripts tests tools docs registry` (empty), `rg -n "ActionResult|ActionType" scripts tests docs` (Conversation pair only), `uv run python tools/check_docstrings.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_module_size.py`, `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run pytest tests/shared -q` (delta -15), `uv run pytest tests/agent/services/test_conversation_service.py`, and the four docs gates; stage the six paths and commit as one change. (REQ-001 to REQ-005)
2. **Phase 2: Full validation and report**
   - [ ] Run the full marker-filtered suite, AC-1 to AC-4 checks (`git diff --stat` = exactly six paths; baseline deltas -1 each; `generate_reference_table.py --check` green), then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02/UNK-03 dispositions. (REQ-006)

### Release units
**Unit**: module + test + two baseline rows + two docs edits | **Phases**: 1 | **Reason**: both checkers fail on baseline entries naming gone modules, and the docs would name a deleted module if edited later — the six paths are only consistent together. Phase 2 is validation/report only. Separate commit from 005/006/007 (shared `tools/check_docstrings_baseline.txt`).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Absence proof | Static | `rg -n "action_result" scripts tests tools docs registry`; `rg -n "ActionResult\|ActionType" scripts tests docs` | First empty; second shows only `Conversation*` names (AC-1) |
| Docstrings checker | Static | `uv run python tools/check_docstrings.py` | Clean — no baseline entry naming a missing module (AC-2) |
| Taxonomy checker | Static | `uv run python tools/check_test_taxonomy.py` | Pass — no baseline entry naming a gone test module (AC-2) |
| Baseline integrity | Static | `wc -l tools/check_docstrings_baseline.txt`; `wc -l tools/test_taxonomy_baseline.txt` before/after | Each down by exactly 1 (AC-2) |
| Docs gates | Static | `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain agent` on the edited docs; `generate_reference_table.py --check` | Pass / green; separator balance intact (AC-3) |
| Diff scope | Static | `git diff --stat`; diffs of the eight Out-of-Scope files | Exactly six Scope paths; others empty (AC-4) |
| Shared-suite delta | Unit | `uv run pytest tests/shared -q` before/after | 2087 -> 2072 collected (revalidation HEAD), all pass (AC-4) |
| Live-pair independence | Unit | `uv run pytest tests/agent/services/test_conversation_service.py -q` | Pass unchanged (AC-4) |
| Whole suite | Unit | `uv run pytest` (marker-filtered) | Execution-time baseline green (AC-4) |
| Static gates | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run vulture scripts/ --min-confidence 80` | Clean / ALL OK / no new finding |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: a hidden dynamic reference (string import, config) to `shared.action_result`. **Mitigation**: six-tree sweep (`scripts tests docs tools registry` + `shared/__init__` re-export check) found only the documented matches; `tests/shared` and the agent suites execute every real import at collection.
- **Risk**: the `shared_02_02` section deletion breaks docs structure gates (separator imbalance). **Mitigation**: delete heading-through-separator so exactly one `---` remains between section 6 and `## 7a` (structure verified in Background); `check_docs_structure.py` runs in Phase 1.
- **Risk**: a future contributor re-adds `ActionResult` thinking it is the agent vocabulary. **Mitigation**: the agent vocabulary is named in `shared_02_01:32`'s neighbors and `agent_14`; the deletion boundary is recoverable from git history (`git log --follow -- scripts/shared/action_result.py`), and UNK-01/UNK-02 dispositions are recorded here.
- **Risk**: baseline row positions shifted by earlier batch commits (005/006/007). **Mitigation**: token-located lookups; AC-2 asserts exact -1 deltas on both baseline files.
- **Residual**: UNK-01/UNK-02/UNK-03 proceed on deletion / no-move / no-marker; owner can revisit any without invalidating this Plan's mechanics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete module + test + 2 baseline rows + 2 docs edits (one commit) | Completed | — | 20261217-180626 | REQ-001 to REQ-005 |
| 2 | Full validation and report | Completed | — | 20261217-180517 | REQ-006 Full validation 2026-12-17: AC-1 sweeps clean (only the unrelated test-method name), AC-2 docstrings baseline 244 rows clean / taxonomy baseline 243 rows no findings / module-size ALL OK, AC-3 both docs match AC wording and docs gates Pass, AC-4 tests/shared 2072 passed (delta -15) and test_conversation_service 17 passed unchanged, AC-5 ruff/mypy clean, AC-6 full suite 20014 passed + 10 skipped and run_validation_gates.py --full exit 0 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-171516_01_scripts_shared_action_result.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-171516_02_tests_shared_test_action_result.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-171516_03_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-171516_04_tools_test_taxonomy_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-171516_05_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-171516_06_docs_40_shared_shared_02_01_types_and_protocols-core-types.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174008_mcpsrvrev008_delete-unwired-action-result.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-080758
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/shared/action_result.py`, `tests/shared/test_action_result.py`, `tools/check_docstrings_baseline.txt`, `tools/test_taxonomy_baseline.txt`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent bullets 1, 5 | `scripts/shared/action_result.py`, `tests/shared/test_action_result.py` | 1 | AC-1 | Absence proof row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 2, Constraints bullet 1 | `tools/check_docstrings_baseline.txt`, `tools/test_taxonomy_baseline.txt` | 1 | AC-2 | Checkers / baseline integrity rows | Explicit in issue (row anchor corrected `:238` -> `:232`) |
| REQ-003 | Issue Implementation Intent bullets 3-4 | both `docs/40_shared/` documents | 1 | AC-3 | Docs gates row | Explicit in issue |
| REQ-004 | Issue Constraints bullets 2-3 | N/A: no edit — preservation rows in Reference Files | 1, 2 | AC-4 | Diff scope row | Explicit in issue |
| REQ-005 | Issue Required Changes, Acceptance bullets | all targets | 1, 2 | AC-1, AC-2 | Static rows | Explicit in issue |
| REQ-006 | Issue Testing Expectations | N/A: existing tests | 1, 2 | AC-4 | Shared-suite delta / independence rows | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-171516 -->

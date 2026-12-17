# Delete shared/action_result.py and the document section that presents it as agent action routing

## Priority
Medium

## Summary
`scripts/shared/action_result.py` (701 B) defines an `ActionType` literal and a frozen `ActionResult` dataclass described by `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` as "for agent action routing". No production module and no agent code imports either name: the only code that touches them is the module's own unit test. Delete the module and its test, remove their two baseline entries, and delete the document section plus the one name-list row that reference them.

## Background
Module content (`scripts/shared/action_result.py`, 701 B, 31 lines, in full):

```python
"""scripts/shared/action_result.py

Universal action/result contract for all machine-interpreted outputs.
"""

ActionType = Literal["continue", "call_tool", "retrieve_more_context", "ask_user", "fail", "retry"]


@dataclass(frozen=True)
class ActionResult:
    """Schema-driven result for any machine decision path."""

    action: ActionType
    reason: str = ""
    required_context: list[str] = field(default_factory=list)
    payload: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    confidence: float = 1.0
```

References across the repository (`rg -n "action_result|ActionResult|ActionType" scripts tests docs tools registry`):
- production importers: zero. No `from shared.action_result import` exists anywhere in `scripts/`, and `scripts/shared/__init__.py` does not re-export the names.
- test importer: `tests/shared/test_action_result.py:8` `from shared.action_result import ActionResult` (2637 B, the module's only consumer).
- baseline entries: `tools/check_docstrings_baseline.txt:238` `shared/action_result.py	missing separator` and `tools/test_taxonomy_baseline.txt:184` `tests/shared/test_action_result.py	issues/done/20261119-145310_cliplc012_characterization-test-split.md`.
- manifest entries: none (`rg -n "action_result" registry/manifests` is empty).
- documents: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:32-34` (`## 7. ActionResult (shared/action_result.py)`, "A generic machine-decidable schema (an `ActionType` enum plus a frozen dataclass) for agent action routing.") and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32` (grouping list: "Agent action and tool metadata: `ActionResult`, `ToolSpec`, `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`.").
- generated reference tables: no row. The only `ActionResult`-like rows in `docs/23_agent/agent_14_reference-api-subpackages-generated.md:168,172,223` are `ConversationActionResult` and `ConversationActionType`, which are a different, live pair.

The live "action result" concept in the agent is a different type: `scripts/agent/services/models.py:172` `class ConversationActionResult` with `action: ConversationActionType` at `:175`, consumed by `scripts/agent/services/conversation_service.py:15-16,27,39` and asserted by `tests/agent/services/test_conversation_service.py:65,100,203`. Nothing connects that pair to `shared/action_result.py`: the agent pair is an enum in `agent/services/enums.py` and a dataclass in `agent/services/models.py`, while the shared module is a `Literal` and a dataclass no one constructs.
(Explicit in code, Confidence: High.)

## Problem
A module whose docstring claims a universal role ("Universal action/result contract for all machine-interpreted outputs") with zero consumers is a trap for the next contributor: the name is the obvious one for "what did the agent decide to do", and a contributor building a decision path will import `ActionResult` and `ActionType` and add a fourth parallel vocabulary beside `ConversationActionType` (`agent/services/enums.py`), the tool-call state vocabulary (`agent/shared/tool_models.py`), and the dispatch outcome strings the MCP servers already return. The repository already has this failure mode documented as something to remove - the `agent/shared/enums.py` and `agent/shared/exceptions.py` signpost modules were deleted for the same reason in `issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`.

The document is the more damaging half. `shared_02_02` §7 asserts a responsibility ("for agent action routing") and `shared_02_01:32` lists `ActionResult` among the types grouped by consumer ("Agent action and tool metadata"). Both tell a reader the agent has a shared action schema. The agent does not: its action result is `ConversationActionResult`, and the shared module's six action values (`continue`, `call_tool`, `retrieve_more_context`, `ask_user`, `fail`, `retry`) do not appear as strings anywhere in `scripts/agent` as a decision vocabulary.

Six of the seven `ActionType` values have no counterpart in code at all: `rg -n "retrieve_more_context" scripts` and `rg -n "ask_user" scripts` return no match outside this module, so the literal names a routing model that was never implemented.

## Reason for Change
Deletion, not consolidation. The 2 KB merge review for this batch considered the small `shared/` modules and found no viable merge target here: `ActionResult` has no consumer to merge into, and the nearest same-concept code (`ConversationActionResult` in `agent/services/models.py`) lives in the `agent` package, which `shared/` must not import (`skills/DESIGN.md` import-layer contract, enforced by the `.importlinter` cross-package contracts). Merging the two would invert that boundary. So the only two defensible outcomes are deletion or wiring, and wiring is out of scope because no issue, manifest, or document requests an action-routing layer.

The repository's recorded convention for this shape is deletion with its tests and baseline lines in the same commit (`issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`), and this module is the direct analogue: a `shared/` signpost vocabulary with no consumer and a document asserting it is used.

## Implementation Intent
- Delete `scripts/shared/action_result.py` and `tests/shared/test_action_result.py`.
- Delete `tools/check_docstrings_baseline.txt:238` and `tools/test_taxonomy_baseline.txt:184` in the same commit.
- Delete `## 7. ActionResult (shared/action_result.py)` (`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:32-36`, including its separator) and leave the remaining sections numbered as they are (`7a`, `7c`, `7d`, `7e`, `8`, `9` are already non-contiguous, so no renumbering is required).
- Remove `ActionResult` from the grouping list in `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32`, leaving "`ToolSpec`, `ToolCallResult`/`TransportErrorInfo`, `ToolDefinition`" in that row.
- Do not move `ActionType` into `agent/services/enums.py`: the agent's action vocabulary is `ConversationActionType`, and adding a second one is the outcome this issue prevents.

## Target Files or Areas
- `scripts/shared/action_result.py` (delete)
- `tests/shared/test_action_result.py` (delete)
- `tools/check_docstrings_baseline.txt` (remove line `:238`)
- `tools/test_taxonomy_baseline.txt` (remove line `:184`)
- `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` (`:32-36`)
- `docs/40_shared/shared_02_01_types_and_protocols-core-types.md` (`:32`)

## Required Changes
- `rg -n "action_result" scripts tests tools docs registry` reports no match.
- Neither baseline file names a deleted module (both checkers report baseline entries whose target no longer exists).
- Neither `docs/40_shared/` document names `ActionResult`.

## Constraints
- File deletion and both baseline line deletions must land in the same commit: `tools/check_docstrings.py` fails on a baseline entry naming a missing module, and `tools/check_test_taxonomy.py` reports a baseline module that has become classified or gone (the header of `tools/test_taxonomy_baseline.txt:1-5` states the baseline "cannot grow silently").
- Do not delete or edit `scripts/agent/services/models.py:172` (`ConversationActionResult`), `agent/services/enums.py` (`ConversationActionType`), or `agent/services/conversation_service.py`: they are the live pair and are named only similarly.
- Do not touch `shared/tool_spec.py`, `shared/transport_dto.py`, or `shared/tool_registry.py`, which share the `shared_02_02` document with `action_result.py`; only section 7 and the one name in `shared_02_01:32` change.
- `tools/test_taxonomy_baseline.txt:184` names the owning issue as `issues/done/20261119-145310_cliplc012_characterization-test-split.md`; removing the line is correct because the module itself disappears, so the entry cannot become "classified".
- `docs/40_shared/shared_02_02` is a section-numbered document; deleting section 7 must leave the surrounding `---` separators balanced so `check_docs_structure.py` still passes.
- No registry manifest or generated reference table row names the module (Background), so no regeneration is expected; if a generated table changes, regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` and then `--check`.

## Acceptance Criteria
- `rg -n "ActionResult|ActionType" scripts tests docs` reports no match in `scripts/shared/`, `tests/shared/`, or `docs/40_shared/` (the `ConversationActionResult` / `ConversationActionType` matches are expected to remain).
- `rg -n "action_result" tools/check_docstrings_baseline.txt tools/test_taxonomy_baseline.txt` returns no match.
- `uv run python tools/check_docstrings.py` reports no new failure, and `uv run python tools/check_test_taxonomy.py` passes.
- `uv run python tools/check_module_size.py` reports ALL OK (removal only shrinks).

## Testing Expectations
- `uv run pytest tests/shared -q` before and after: the only difference is the removed file (`test_action_result.py` contributes the `TestActionResultDefaults` cases: `test_action_is_required`, `test_defaults_are_empty`, `test_frozen_immutable`, plus the remaining cases in the same file).
- `uv run pytest tests/agent/services/test_conversation_service.py` must pass unchanged, proving the live action-result pair is independent.
- Then `uv run pytest` for the full suite. No new test is required: no reachable behavior is removed.
- Static gates: `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_test_taxonomy.py`.

## Documentation Impact
Two documents are edited, which is the documentation half of this issue: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` loses section 7, and `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:32` loses one name from a grouping list. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited documents, per `rules/tool-gates.md`, because `check_docs_content_policy.py` and the consistency gate are what catch a document naming a module that no longer exists.

## Out of Scope
- Designing an agent action-routing vocabulary or replacing `ConversationActionResult`.
- The other small `shared/` modules reviewed in this batch that have real consumers (`shared/tool_spec.py` 1540 B, `shared/tool_lifecycle.py` 815 B), which the 2 KB merge review kept.
- Any change to `ConversationActionType` / `ConversationActionResult` or the conversation service.
- Renumbering the remaining sections of `shared_02_02` (`7a`, `7c`, `7d`, `7e`).

## Dependencies
- Independent of other `mcpsrvrev` items: it touches `scripts/shared/action_result.py`, which no other item in this batch edits.
- It shares `tools/check_docstrings_baseline.txt` with `mcpsrvrev005`, `mcpsrvrev006`, and `mcpsrvrev007`; if those land together, delete only the intended lines (`:238` here, `:159`, `:150`, `:160-163` there) and confirm no unrelated line is removed.

## Unresolved Questions
- Needs confirmation: whether `ActionType`'s six values were reserved for a planned action-routing or planner layer. No manifest, ADR, plan, or test describes such a layer, and `retrieve_more_context` / `ask_user` appear nowhere else (`不明` whether a consumer is planned; if it is, the module should stay and the documents should state that it is not yet wired).
- Needs confirmation: whether `shared/` is meant to be the home of cross-package action vocabulary even when only `agent/` consumes it, which would make `agent/services/models.py:172` the thing that should move instead (`不明` intended boundary; `skills/DESIGN.md` and `.importlinter` currently keep `shared/` free of `agent/` imports).
- Needs confirmation: whether the repository wants a Needs-Confirmation marker left in `shared_02_02` recording the deletion rather than removing the section. `rules/tool-gates.md` requires any such marker to be registered, so the choice has a gate consequence (`不明` preferred documentation form).

## AI Implementation Instruction
Delete the module, its test file, the two baseline lines, the `shared_02_02` section 7, and the `ActionResult` name in `shared_02_01:32` in one commit. Do not rename or relocate the concept, and do not touch the `agent/services/` conversation action types.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174008
- **Related target files**: `scripts/shared/action_result.py`, `tests/shared/test_action_result.py`, `tools/check_docstrings_baseline.txt`, `tools/test_taxonomy_baseline.txt`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`

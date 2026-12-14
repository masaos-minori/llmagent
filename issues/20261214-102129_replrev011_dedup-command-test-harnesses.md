# Deduplicate the duplicated command-test classes and stub harnesses

## Priority
Low

## Summary
Two pairs of test classes with identical names and overlapping assertions live in two pairs of files under `tests/agent/commands/`, and two files define their own `_Ctx` / `_Mcp` stub harnesses for the same mixin. Consolidate the duplicate classes and extract the stub harnesses into a shared helper module, following the existing `tests/agent/_config_test_defaults.py` precedent.

## Background
Duplicate class names (Explicit in code, Confidence: High):
- `TestTokenSourceLabel` — `tests/agent/commands/test_agent_cmd_context.py:557-569` and `tests/agent/commands/test_cmd_context_refactor.py:57-66`. Both assert exactly three cases of `_token_source_label`: `(True, False) == "LLM usage"`, `(False, True) == "/tokenize (next turn)"`, `(False, False) == "category-aware estimate"`. The bodies are identical modulo test-method names: a true duplicate.
- `TestPrintConfigValues` — `tests/agent/commands/test_agent_cmd_config.py:215-...` (with a `_make_cfg_ctx` helper setting 25 config fields, asserting the SSE/section content) and `tests/agent/commands/test_cmd_config_char.py:74-...` (a characterization class asserting the full output: `lines[0] == "Settings:"`, `len(lines) > 30`, `plan_mode` states, and the agentcfg003 REQ-011 `risk_rules` absence). Both call `_print_config_values()` under `capsys` and both assert the SSE settings section, with different harness classes (`_FakeCmd(_ConfigMixin)` at `test_agent_cmd_config.py:32` versus `_Config` in the characterization file).

Duplicate stub harnesses (Explicit in code, Confidence: High):
- `_Ctx` — `tests/agent/commands/test_cmd_mcp.py:26-55` (parameterized stub over `MagicMock` for `cfg`, `services`, `services_required`, `stats`, with `runtime_tools = None`, `health_registry = None`, lifecycle return values) and `tests/agent/commands/test_cmd_registry_note_removal.py:16-35` (a `SimpleNamespace`-based stub covering `cfg.tool.tool_definitions`, `cfg.mcp.mcp_servers`, `cfg.approval.tool_safety_tiers`, `services.stdio_procs`, `services.health_registry`, `services_required`, `stats.stat_serialization_events`, `session.session_id`). Same purpose, structurally different: the drift signature of a copied fixture.
- `_Mcp(_McpMixin)` — `test_cmd_mcp.py:57-59` (sets `_ctx` only) and `test_cmd_registry_note_removal.py:37-45` (sets `_ctx` plus a `SimpleNamespace` `_out` with `write` / `write_success` lambdas).
- File sizes: `test_cmd_registry_note_removal.py` is 5824 B, `test_cmd_mcp.py` is 48435 B, `test_cmd_context_refactor.py` is 10599 B, `test_agent_cmd_context.py` is 32914 B, `test_cmd_config_char.py` is 9351 B, `test_agent_cmd_config.py` is 36445 B.

Existing shared-helper precedent (Explicit in code): `tests/` is a package (`tests/__init__.py`), and shared test helpers are already imported by path — `from tests.agent._config_test_defaults import MIN_DB_CONFIG` (`tests/agent/test_startup.py:35`, `tests/agent/memory/test_memory_retriever.py:38` and others) and `from tests.agent._producer_registry import PRODUCER_TIERS` (`tests/agent/test_tool_approval_paths.py:42`).

Not duplicates (Explicit in code, recorded to prevent over-consolidation): `_FakeCmd(_ConfigMixin)` (`test_agent_cmd_config.py:32`) and `_FakeCmd(_ContextMixin)` (`test_agent_cmd_context.py:26`) subclass different mixins, and `_CtxMixin(_ContextMixin)` (`test_cmd_context_refactor.py:21`) is a third distinct harness.

## Problem
- `TestTokenSourceLabel` exists twice with the same three assertions, so the same behavior is guarded in two files and neither file is the obvious owner (Explicit in code, Confidence: High).
- `TestPrintConfigValues` splits one handler's coverage across two classes with two harness builders that must stay in sync as `AgentConfig` gains fields; `test_agent_cmd_config.py`'s helper already hand-sets 25 config attributes, which is the maintenance cost a shared harness is meant to remove (Explicit in code).
- The two `_Ctx` stubs disagree about which context members exist (`session` is present in one and absent in the other; `runtime_tools` is pinned in one). A mixin change touching a member missing from a stub fails in one file only, which makes such failures look localized (Strongly implied by code).
- pytest reports the same class name in two files, so a search for "who tests `_token_source_label`" has two answers with no authority marker (Explicit in code).

## Reason for Change
`tests/agent/commands/` holds 19 files with several per-handler "agent_*", "*_char", "*_refactor", and "*_removal" files that grew around one characterization pass. Keeping one owner per behavior is what makes the next command change produce one failing test instead of two ambiguous ones.

## Implementation Intent
- Diff the two `TestTokenSourceLabel` classes test by test; delete one (keep the copy in the file whose module scope owns `_token_source_label`, i.e. `test_agent_cmd_context.py`) and keep the surviving three assertions.
- Diff the two `TestPrintConfigValues` classes assertion by assertion; keep the characterization file (`test_cmd_config_char.py`) as the owner of full-output assertions, move only the section-specific assertions that the characterization file does not already make into it, and delete the duplicate class from `test_agent_cmd_config.py`.
- Extract the MCP stub pair into `tests/agent/commands/_mcp_stubs.py` exporting `_Ctx` and `_Mcp` (superset of both current shapes: keep the parameterized `MagicMock` variant and add `session`), imported as `from tests.agent.commands._mcp_stubs import _Ctx, _Mcp`, and delete the local copies from `test_cmd_mcp.py` and `test_cmd_registry_note_removal.py`.

## Target Files or Areas
- `tests/agent/commands/test_agent_cmd_context.py` (lines 552-569 region)
- `tests/agent/commands/test_cmd_context_refactor.py` (lines 57-66)
- `tests/agent/commands/test_agent_cmd_config.py` (lines 213-... region, `_make_cfg_ctx`)
- `tests/agent/commands/test_cmd_config_char.py` (lines 74-...)
- `tests/agent/commands/test_cmd_mcp.py` (lines 26-59)
- `tests/agent/commands/test_cmd_registry_note_removal.py` (lines 16-45)
- `tests/agent/commands/_mcp_stubs.py` (new shared helper)

## Required Changes
- One `TestTokenSourceLabel` and one `TestPrintConfigValues` remain in `tests/agent/commands/`.
- One `_Ctx` / `_Mcp` harness pair remains, imported from the shared helper.
- Consolidated classes keep the union of today's assertions (no assertion may be dropped without a recorded reason).

## Constraints
- Characterization rule: `test_cmd_config_char.py`'s full-output assertions (including the agentcfg003 REQ-011 `risk_rules` absence assertion and the `lines[0] == "Settings:"` ordering check) must survive; the consolidation may not weaken them into section-level checks.
- `test_cmd_registry_note_removal.py` is a regression guard for the removed `/note` command and the retired `/memory` name; its `UnknownSubcommandError` behavior assertions must stay, only the harness is shared.
- The shared `_Ctx` must satisfy both files' member expectations; do not remove `session.session_id` or `services_required.runtime_tools` pinning.
- Tests-only change: no production file may be edited.
- Keep the existing pytest node naming stable enough to compare before/after (`uv run pytest tests/agent/commands -v` node lists).

## Acceptance Criteria
- `rg "class TestTokenSourceLabel" tests` and `rg "class TestPrintConfigValues" tests` each match exactly one file.
- `rg "class _Ctx" tests/agent/commands` matches exactly `tests/agent/commands/_mcp_stubs.py`, and both consumer files import it.
- Total test-node count across `tests/agent/commands` after consolidation is not lower than before, minus only the explicitly recorded duplicate nodes (the three `TestTokenSourceLabel` methods and any assertion-identical `TestPrintConfigValues` pairs).
- Full suite passes.

## Testing Expectations
- Capture `uv run pytest tests/agent/commands -v` node lists before and after, and pair every removed node with the surviving node that covers the same assertion; include that pairing in the change description.
- Because no production code changes, no additional lint/type gates are required beyond the suite and `uv run ruff check` on the new helper module.

## Documentation Impact
None required. Confirm no document cites the removed duplicate classes by name (`rg "TestTokenSourceLabel|TestPrintConfigValues" docs` should stay empty).

## Out of Scope
- Splitting the oversized command test files (`test_agent_cmd_session.py`, `test_cmd_mcp.py`) into smaller files.
- The test files' docstrings that still name pre-move paths (`tests/test_*.py` in files that now live under `tests/agent/`); that is a repo-wide pattern across hundreds of test files and not a command-layer finding.
- `tests/test_cli_view.py` and `tests/test_output_port.py` living at the `tests/` root rather than `tests/agent/` (placement decision, tracked separately from duplication).

## Dependencies
- Independent of the production-side REPL issues. Pairs with `issues/20261214-092817_startuprev011_dedup-startup-severity-tests.md`, which applies the same consolidation rule to the startup-path tests; the shared-helper convention should match whichever lands first.

## Unresolved Questions
- Which `TestPrintConfigValues` assertions in `test_agent_cmd_config.py` are genuinely section-specific rather than duplicated by the characterization file (`不明` until the assertion-by-assertion diff is recorded in the implementation).

## AI Implementation Instruction
Tests-only consolidation. Diff before deleting; every removed test must map to a surviving assertion. Do not create a new conftest, use the existing `tests.agent._*` shared-helper import convention.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102129
- **Related target files**: `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/commands/test_cmd_registry_note_removal.py`

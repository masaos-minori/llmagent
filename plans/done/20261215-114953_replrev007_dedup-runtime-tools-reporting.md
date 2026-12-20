## Goal
- Give the LLM-visible tool count and the tool diagnostics table one owner each in `scripts/agent/commands/cmd_mcp.py`, have `/help` in `scripts/agent/commands/registry.py` use the shared count, and keep every observable output of `/help`, `/mcp status`, and `/mcp tools` byte-identical.

## Priority
Low

## Scope
- **In-Scope**: a module-level count helper and a table-writing helper in `cmd_mcp.py`; their use in `_write_tool_summary`, `_write_tool_diagnostics`, `_cmd_mcp_tools`, and `_cmd_help`; a unit test for the count helper.
- **Out-of-Scope**: unifying the three fallback strings, removing any `None` guard, `McpStatusService.probe_all` and the health sections, the startup-side MCP duplication, moving `diagnostics()` or `excluded_tools()`, and a registry-accessor helper (rejected below).
- **Dependencies**: N/A: none. Sequencing-only: the pass-through initializer, reserved-command, and dispatch-lookup Plans also edit `registry.py`, and the pass-through Plan edits `cmd_mcp.py`; land one at a time and rebase.

## Background
`registry.py:99-107` counts rows with `row.get("enabled_for_llm")` for the `Tools:` footer; `cmd_mcp.py:281-297` counts the same predicate in `_write_tool_summary`; `cmd_mcp.py:373-400` and `:435-449` both call `write_table(_TOOL_DIAGNOSTIC_HEADERS, _format_tool_diagnostic_rows(diag_rows))`.

## Problem
Verification against the tree confirmed the duplicated count and the two table calls, and narrowed the Issue's scope in three places. (1) The accessor helper the Issue proposes would not remove anything: the four sites do not share handling (status passes the registry on, tools prints a message, help prints `N/A`, the diagnostics writer returns silently), each is a one-line `services_required.runtime_tools` read, and two tests pin two different fallback strings (`tests/agent/commands/test_cmd_mcp.py:152` and `:1280`), so only the count and the table call are extracted. (2) The table helper removes a two-line duplicate, not a rendering routine: `_format_tool_diagnostic_rows` already is the shared formatter; the helper is still added because the Issue's acceptance criterion asks for one rendering call site. (3) The count helper must consume `diagnostics()` rows, not `llm_tool_definitions()`: `tests/agent/commands/test_command_def_sync.py:99-110` stubs only `diagnostics`, and the Issue's acceptance pattern is adjusted because `cmd_mcp.py:199` reads the same key with a display default (`row.get("enabled_for_llm", "-")`) for a different purpose.

## Reason for Change
The MCP command surface is the operator's diagnostic view; a visibility count derived twice drifts silently.

## Implementation Intent
Add `llm_visible_tool_count(diag_rows)` (public name, because `registry.py` imports it) and a private `_write_tool_table(self, diag_rows)` to `cmd_mcp.py`; use them at the four sites; keep each site's wording and `None` handling untouched. Decision for the Issue's open question (recorded here): the per-context fallback strings stay as they are.

## Requirements
- `REQ-001`: `cmd_mcp.py` defines one count helper, `llm_visible_tool_count`, taking diagnostics rows and returning the number with a truthy `enabled_for_llm`; `_write_tool_summary` and `registry.py::_cmd_help` use it and no other expression of that predicate remains in `scripts/agent`.
- `REQ-002`: `_write_tool_diagnostics` and `_cmd_mcp_tools` render the table through one helper; the headers constant is used by that helper only.
- `REQ-003`: `/help`, `/mcp status`, and `/mcp tools` produce byte-identical output for the initialized and the `runtime_tools is None` states, including the three fallback strings and `N/A`.
- `REQ-004`: A unit test pins the count helper (empty, none visible, mixed rows, rows lacking the key) and existing `None`-path tests stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Add the count-helper unit test | REQ-004; AC-3 | `tests/agent/commands/test_cmd_mcp.py:152,1280,1294` pin the fallback strings (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Add the count and table helpers and use them | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-4 | `scripts/agent/commands/cmd_mcp.py:187-200,281-297,373-400,435-449` (checked in Step 2) | `tests/agent/commands/test_cmd_mcp.py` | Verified |
| `scripts/agent/commands/registry.py` | Modify | Use the shared count in `_cmd_help` | REQ-001, REQ-003; AC-1, AC-4 | `scripts/agent/commands/registry.py:97-107` (checked in Step 2) | `tests/agent/commands/test_command_def_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_command_def_sync.py` | Pins `Tools: 2` and `Tools: N/A` through a stub that only provides `diagnostics()` (`:99-120`); must pass unchanged | REQ-003 |
| `scripts/shared/runtime_tool_registry.py` | Owner of `diagnostics()` and `excluded_tools()`; not edited | REQ-001 |
| `scripts/shared/runtime_tool.py` | Defines `enabled_for_llm` | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n 'get\("enabled_for_llm"\)' scripts/agent` matches exactly one line, inside `llm_visible_tool_count` (the display read with a default at `cmd_mcp.py:199` is a different expression) (REQ-001).
- AC-2: `rg -n "_TOOL_DIAGNOSTIC_HEADERS" scripts/agent/commands` shows the definition and one use, inside the table helper (REQ-002).
- AC-3: `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/commands/test_command_def_sync.py -q` passes with no existing assertion edited (REQ-003, REQ-004).
- AC-4: `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, and `PYTHONPATH=scripts uv run lint-imports` pass (REQ-001, REQ-002).

## Tests
- Add a unit test for `llm_visible_tool_count` (REQ-004).
- Keep the existing `None`-registry tests for `/mcp status` and `/mcp tools` and the `/help` footer tests unchanged (REQ-003).
- Run `tests/agent/commands` before and after and compare outcomes (REQ-003).

## Documentation Impact
None expected (REQ-003): outputs are byte-identical, so the samples in `agent_07_07` to `agent_07_10` stay valid; confirm with `rg -n "LLM-visible|RuntimeToolRegistry" docs/23_agent/agent_07_0*.md docs/23_agent/agent_07_1*.md`. Generated references regenerate through the documentation gates (`rules/tool-gates.md`); edits follow `skills/python-documentation/SKILL.md`.

## Assumptions
- The fallback strings stay per context because two existing tests pin them and unifying them is a user-visible change the Issue defers to a maintainer.
- `registry.py` already imports from `cmd_mcp.py` (`_McpMixin`), so importing the helper adds no new module edge.
- Overlap with the Plans that edit `registry.py` and `cmd_mcp.py` is sequencing only; `_cmd_help` is touched in disjoint hunks (the count at `:97-107` here, the reserved lines at `:119-125` in the reserved-command Plan).
- Overlap on `cmd_mcp.py`, `registry.py`, and `tests/agent/commands/test_cmd_mcp.py` with the pass-through initializer, reserved-command, dispatch-lookup, and vocabulary-deletion Plans was judged compatible in Step 8b: the hunks are disjoint (this Plan edits the tool summary, diagnostics, and tools methods, the `_cmd_help` count, and adds one test; the vocabulary Plan deletes a different test); land one at a time and rebase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the fallback strings should ever be unified | Needs a maintainer decision on user-visible wording | Out of scope; the Plan keeps today's strings | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Medium | 5 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | High | 3 | High (96% single author) | not applicable (rsynced) |

## Design
Path A (three targets; an extraction without behavior change).

Architecture: no new module edge (`registry.py` already imports `agent.commands.cmd_mcp`); `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "enabled_for_llm|_TOOL_DIAGNOSTIC_HEADERS|runtime_tools" scripts/agent` lists the four sites, one display read, and unrelated consumers (`startup_banner.py`, `startup_reporter.py`, `mcp_status.py`, `tool_approval.py`, `config_service_sync.py`) that read the registry for other purposes and are not duplicates of the count. Consumer scan (a new public helper, private signatures unchanged): every consumer is a row.

Predictable fallout check: pinned counts, generated blocks (a new public function appears in the generated reference; regenerate and review), module size (`cmd_mcp.py` stays below the limit; check with `check_module_size.py`), skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `mypy --no-namespace-packages scripts/agent/commands` is clean; the existing tests cover both fallback strings and the `/help` footer. diff-cover: the helper lines are covered by the new unit test and the existing output tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Test first**
   - [ ] Add the count-helper unit test (REQ-004; `tests/agent/commands/test_cmd_mcp.py`)
2. **Phase 2: Extraction**
   - [ ] Add `llm_visible_tool_count` and `_write_tool_table`; use them in `_write_tool_summary`, `_write_tool_diagnostics`, and `_cmd_mcp_tools` (REQ-001, REQ-002, REQ-003; `scripts/agent/commands/cmd_mcp.py`)
   - [ ] Use the shared count in `_cmd_help` (REQ-001, REQ-003; `scripts/agent/commands/registry.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q` | Pass; no existing assertion edited |
| `scripts/agent/commands/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken |
| repository | Claim sweep | `rg -n 'get\("enabled_for_llm"\)' scripts/agent`; `rg -n "_TOOL_DIAGNOSTIC_HEADERS" scripts/agent/commands` | One count expression; one table use |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: the count helper drifts from `diagnostics()` row keys → **Mitigation**: it reads the same key the stub-based `/help` test and the status test supply, and its unit test pins rows lacking the key.
- **Risk**: unifying text by accident changes a pinned string → **Mitigation**: the Plan forbids message edits and the two string tests stay unchanged.
- **Risk**: concurrent edits to `registry.py` and `cmd_mcp.py` by other Plans → **Mitigation**: land one at a time; hunks are disjoint.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: test first (row 1) | Completed | — | 20261215-180352 |  |
| 2 | Phase 2: extraction (rows 2-3) | Completed | — | 20261215-180352 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120947_02_scripts_agent_commands_cmd_mcp.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120947_03_scripts_agent_commands_registry.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114953
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/test_cmd_mcp.py`, `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/commands/registry.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Testing Expectations | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 located both derivations | `scripts/agent/commands/cmd_mcp.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `scripts/agent/commands/cmd_mcp.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints and Acceptance Criteria | `scripts/agent/commands/cmd_mcp.py` | 2 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_cmd_mcp.py` | Explicit in issue |
| REQ-001 | Issue Required Changes; Step 2 located both derivations | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-4 | `tests/agent/commands/test_command_def_sync.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints and Acceptance Criteria | `scripts/agent/commands/registry.py` | 2 | AC-1, AC-4 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120947 -->

## Goal
- Remove the genuinely duplicated command tests and harnesses under `tests/agent/commands/` (one `TestTokenSourceLabel`, one `TestPrintConfigValues`, one `_Ctx`/`_Mcp` stub pair) without dropping any assertion that is not provably covered elsewhere, and record the node accounting.

## Priority
Low

## Scope
- **In-Scope**: tests only: delete the duplicate `TestTokenSourceLabel` and two redundant config-display tests; move three unique display tests into the characterization class; share one MCP stub pair through `tests/agent/commands/_mcp_stubs.py`.
- **Out-of-Scope**: any production file, splitting the oversized test files, the stale path docstrings, the placement of `tests/test_cli_view.py` and `tests/test_output_port.py`, and the startup-test consolidation Issue.
- **Dependencies**: N/A: none. Sequencing-only: the vocabulary-deletion, runtime-tools, memory-counters, and dispatch-lookup Plans edit other regions of `test_cmd_mcp.py` and `test_agent_cmd_config.py`; land one at a time and rebase. The helper-module convention matches the startup-test consolidation Issue, whichever lands first.

## Background
`TestTokenSourceLabel` exists in `test_agent_cmd_context.py:557` and `test_cmd_context_refactor.py:57`; `TestPrintConfigValues` in `test_agent_cmd_config.py:215` and `test_cmd_config_char.py:74`; `_Ctx` and `_Mcp` stubs in `test_cmd_mcp.py:26-59` and `test_cmd_registry_note_removal.py:16-45`. Baseline: `uv run pytest tests/agent/commands --collect-only -q` collects 461 nodes (context 70, context-refactor 18, config 50, config-char 13, mcp 47, note-removal 10).

## Problem
The assertion-by-assertion diff the Issue leaves open shows that only part of the Issue holds. (1) `TestTokenSourceLabel` is a true duplicate (three identical assertions), but the Issue's owner rationale is wrong: `_token_source_label` lives in `scripts/agent/commands/token_display.py`, not in the context command module, and `test_agent_cmd_context.py` imports it only for this class. The surviving copy is therefore kept in `test_cmd_context_refactor.py`, the file that already tests the extracted token helpers (`TestPrintTokenLine`), and the other class and its now-unused import are deleted. (2) `TestPrintConfigValues` is not a duplicate class: of its five tests only two are redundant, `test_dry_run_tools_not_printed` and `test_risk_rules_not_printed`; the characterization test `test_with_risk_rules_empty` (`test_cmd_config_char.py:104-113`) already asserts that `risk_rules`, `dry_run_tools`, and `tool_safety_tiers` are absent against a real `ApprovalConfig`, and the two mock-based tests set `approval_risk_rules` and `approval_dry_run_tools` attributes that no longer exist in `scripts` (checked with `rg`), so they prove nothing the characterization test does not. The other three are unique: `test_sse_settings_section_is_printed` asserts the five SSE key names (the characterization test asserts only the section header), and the credential-redaction and protected-path tests are display-boundary guards. They are moved into the characterization class and rewritten against real dataclasses. (3) The Issue misses that `TestPrintConfigValues()._make_cfg_ctx()` is also called by three tests in `TestPrintMemorySettings` (`test_agent_cmd_config.py:912,921,929`), so the helper must survive as a module-level function. (4) The two `_Ctx` stubs differ in strictness: the note-removal one is a strict `SimpleNamespace` tree, the MCP one a permissive `MagicMock`; the note-removal tests only dispatch unknown commands and raise `UnknownSubcommandError` before any context read, so sharing the permissive stub is safe, and the note-removal `_Mcp` `_out` lambdas are never called. The shared `_Mcp` takes an optional `out`.

## Reason for Change
One owner per behavior makes the next command change fail one test, not two; the config helper that hand-sets 25 attributes is the maintenance cost the Issue names.

## Implementation Intent
Delete `TestTokenSourceLabel` from `test_agent_cmd_context.py`; delete the two redundant tests and move the three unique tests (against real `LLMConfig`, `ToolConfig`, and `ApprovalConfig` values) into `test_cmd_config_char.py::TestPrintConfigValues`; turn `_make_cfg_ctx` into a module-level helper in `test_agent_cmd_config.py` and repoint its three other callers; create `_mcp_stubs.py` with the parameterized `_Ctx` plus a `session` member and `_Mcp(ctx, out=None)`, and import it in both MCP test files.

## Requirements
- `REQ-001`: Exactly one `TestTokenSourceLabel` remains, in `test_cmd_context_refactor.py` with its three assertions, and `test_agent_cmd_context.py` loses the class and the unused import.
- `REQ-002`: Exactly one `TestPrintConfigValues` class remains, in `test_cmd_config_char.py`, holding the characterization tests plus the three moved unique tests with their assertions intact; the two redundant tests are deleted with the recorded reason.
- `REQ-003`: `_make_cfg_ctx` survives as a module-level helper in `test_agent_cmd_config.py` and the three `TestPrintMemorySettings` tests keep passing unchanged in behavior.
- `REQ-004`: One `_Ctx` and one `_Mcp` live in `tests/agent/commands/_mcp_stubs.py`; both consumer files import them; the shared context carries `session.session_id` and every member either file reads.
- `REQ-005`: The node count after the change equals 461 minus exactly the five recorded duplicates (three `TestTokenSourceLabel` methods, `test_dry_run_tools_not_printed`, `test_risk_rules_not_printed`), each paired with its surviving equivalent in the change description; no production file is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/_mcp_stubs.py` | Create | Create the shared MCP stub module | REQ-004; AC-3 | Precedent `tests/agent/_config_test_defaults.py` and `tests/agent/_producer_registry.py`; `tests` is a package and `tests/agent` is a namespace package (checked in Step 2) | N/A: helper module without test nodes | Verified |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Import the shared stubs and delete the local pair | REQ-004; AC-3, AC-5 | `tests/agent/commands/test_cmd_mcp.py:26-59`; 83 `_Ctx(`/`_Mcp(` uses (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_cmd_registry_note_removal.py` | Modify | Import the shared stubs and delete the local pair | REQ-004; AC-3, AC-5 | `tests/agent/commands/test_cmd_registry_note_removal.py:16-45`; 10 uses, one `_Mcp(ctx)` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Receive the three unique display tests | REQ-002; AC-2, AC-5 | `tests/agent/commands/test_cmd_config_char.py:74-175` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Delete the class, keep the helper at module level, repoint callers | REQ-002, REQ-003; AC-2, AC-5 | `tests/agent/commands/test_agent_cmd_config.py:215-300,905-935` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Delete the duplicate `TestTokenSourceLabel` and its import | REQ-001; AC-1, AC-5 | `tests/agent/commands/test_agent_cmd_context.py:16,554-569` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_cmd_context_refactor.py` | Owner of the surviving `TestTokenSourceLabel` (`:57-66`) and `TestPrintTokenLine`; not edited | REQ-001 |
| `scripts/agent/commands/token_display.py` | Defines `_token_source_label` | REQ-001 |
| `scripts/agent/commands/cmd_config_display.py` | `_print_config_values` output under test (credential and path redaction at `:93`) | REQ-002 |
| `scripts/agent/commands/cmd_mcp.py` | `_McpMixin` members the stubs must satisfy | REQ-004 |
| `tests/agent/_config_test_defaults.py` | Shared-helper precedent and `SHIPPED_MEMORY_EMBED_URL` | REQ-004 |

## Acceptance Criteria
- AC-1: `rg -n "class TestTokenSourceLabel" tests` matches exactly `tests/agent/commands/test_cmd_context_refactor.py` and `rg -n "_token_source_label" tests/agent/commands/test_agent_cmd_context.py` matches nothing (REQ-001).
- AC-2: `rg -n "class TestPrintConfigValues" tests` matches exactly `tests/agent/commands/test_cmd_config_char.py`, and `TestPrintMemorySettings` passes using the module-level helper (REQ-002, REQ-003).
- AC-3: `rg -n "class _Ctx\b|class _Mcp\b" tests/agent/commands` matches exactly `tests/agent/commands/_mcp_stubs.py` and both consumer files import from `tests.agent.commands._mcp_stubs` (REQ-004).
- AC-4: `git diff --stat` lists only files under `tests/agent/commands/` (REQ-005).
- AC-5: `uv run pytest tests/agent/commands --collect-only -q` reports 456 nodes, and `uv run pytest tests/agent/commands -q` passes; the node-list diff before and after shows exactly the five recorded removals (REQ-005).

## Tests
- Capture `uv run pytest tests/agent/commands -v` node lists before and after and include the pairing: the three `TestTokenSourceLabel` methods in `test_agent_cmd_context.py` pair with the same-assertion methods in `test_cmd_context_refactor.py`; `test_dry_run_tools_not_printed` and `test_risk_rules_not_printed` pair with `test_with_risk_rules_empty` (REQ-005).
- The three moved tests keep their assertions verbatim and run against real `LLMConfig`, `ToolConfig`, and `ApprovalConfig` values (REQ-002).
- The `UnknownSubcommandError` assertions and the `/note` and `/memory` `dispatch` assertions in the note-removal file stay unchanged (REQ-004).
- Run `uv run ruff check tests/agent/commands` on the new helper (REQ-004).

## Documentation Impact
None required (REQ-005): `rg -n "TestTokenSourceLabel|TestPrintConfigValues" docs registry tools skills rules` finds nothing.

## Assumptions
- The permissive `MagicMock` stub is acceptable for the note-removal file because its tests only dispatch unknown commands or raise before any context read; the guard value of those tests is the return value and the exception, not strict attribute access.
- The moved tests do not need the 25 hand-set attributes because the characterization harness builds real dataclasses with defaults; each moved test sets only the value it asserts.
- `tests/agent/commands/_mcp_stubs.py` is importable as `tests.agent.commands._mcp_stubs` the same way `tests.agent._config_test_defaults` is (namespace package under the `tests` package).
- Overlap with the other Plans that edit `test_cmd_mcp.py` and `test_agent_cmd_config.py` is sequencing only; the hunks are in other regions.
- Overlap on `tests/agent/commands/test_cmd_mcp.py` with the vocabulary-deletion and runtime-tools Plans was judged compatible in Step 8b: they delete one test and add one test at other lines, this Plan edits only the top-of-file stub definitions and imports; land one at a time and rebase. A pinned node-count search (`rg` over `tools` and `tests/tools`) found none.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the redaction tests behave identically against a real `LLMConfig` and `ApprovalConfig` | Not run; the display code reads attributes only | Verify in implementation by running the moved tests; stop and report if an assertion needs weakening | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/_mcp_stubs.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_registry_note_removal.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (six targets; tests only).

Architecture: no production import changes; the new helper is imported only by tests and follows the existing `tests.agent._*` convention, with no new conftest; `PYTHONPATH=scripts uv run lint-imports` is unaffected. Dependency graph: `rg -n "class TestTokenSourceLabel|class TestPrintConfigValues|class _Ctx\b|class _Mcp\b|_make_cfg_ctx" tests` lists the duplicates and the three extra `_make_cfg_ctx` callers. Consumer scan: the only consumers of the deleted classes and helpers are the rows above.

Node accounting: 461 before; the change removes five nodes (the three duplicate `TestTokenSourceLabel` methods and two redundant config-display tests) and adds none, so 456 after; the three moved tests keep their names.

Predictable fallout check: pinned test counts - none found in `tools` or docs for this directory (verify with `rg -n "461|collected" tools tests/tools`); generated blocks, module size, skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `tests/agent/commands` passes with 461 nodes; no production file changes, so diff-cover has no production lines to cover.

## Implementation steps
1. **Phase 1: Baseline**
   - [ ] Capture the 461-node list (REQ-005; `tests/agent/commands/`)
2. **Phase 2: Shared stubs**
   - [ ] Create `_mcp_stubs.py` (REQ-004; `tests/agent/commands/_mcp_stubs.py`)
   - [ ] Switch the two consumers and delete their local pairs (REQ-004; `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/commands/test_cmd_registry_note_removal.py`)
3. **Phase 3: Config display tests**
   - [ ] Move the three unique tests into the characterization class (REQ-002; `tests/agent/commands/test_cmd_config_char.py`)
   - [ ] Delete the class, keep the helper at module level, delete the two redundant tests, repoint the three memory-settings callers (REQ-002, REQ-003; `tests/agent/commands/test_agent_cmd_config.py`)
4. **Phase 4: Token label test**
   - [ ] Delete the duplicate class and its import (REQ-001; `tests/agent/commands/test_agent_cmd_context.py`)
5. **Phase 5: Verification**
   - [ ] Compare node lists, run the suite and ruff; tests are not deployed (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q`; `uv run pytest tests/agent/commands --collect-only -q` | Pass; 456 nodes |
| `tests/agent/commands/` | Static | `uv run ruff check tests/agent/commands` | Clean |
| repository | Claim sweep | `rg -n "class TestTokenSourceLabel|class TestPrintConfigValues" tests`; `rg -n "class _Ctx\b|class _Mcp\b" tests/agent/commands` | One match each, in the owning files |
| `tests/` | Suite | `uv run pytest tests` | Pass |

## Risks
- **Risk**: a moved test silently weakens when rewritten against real dataclasses → **Mitigation**: assertions are copied verbatim and the verification step runs them; stop and report if one must change.
- **Risk**: the permissive shared stub hides an unexpected context read in the note-removal tests → **Mitigation**: those tests assert return values and exceptions only; the dispatch path never reads the context for unknown commands.
- **Risk**: a pinned test count elsewhere breaks → **Mitigation**: the fallout check greps `tools` and `tests/tools` for pinned counts before implementation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: baseline (no target row) | In Progress | — | — |  |
| 2 | Phase 2: shared stubs (rows 1-3) | Completed | — | 20261215-191818 |  |
| 3 | Phase 3: config display tests (rows 4-5) | Completed | — | 20261215-191818 |  |
| 4 | Phase 4: token label test (row 6) | Completed | — | 20261215-191818 |  |
| 5 | Phase 5: verification (no target row) | Completed | — | — | tests are not deployed; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-121325_01_tests_agent_commands__mcp_stubs.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-121325_02_tests_agent_commands_test_cmd_mcp.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-121325_03_tests_agent_commands_test_cmd_registry_note_removal.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-121325_04_tests_agent_commands_test_cmd_config_char.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-121325_05_tests_agent_commands_test_agent_cmd_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-121325_06_tests_agent_commands_test_agent_cmd_context.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102129_replrev011_dedup-command-test-harnesses.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-115535
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/_mcp_stubs.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/commands/test_cmd_registry_note_removal.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Required Changes and Constraints | `tests/agent/commands/_mcp_stubs.py` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and Constraints | `tests/agent/commands/test_cmd_mcp.py` | 2 | AC-3, AC-5 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes and Constraints | `tests/agent/commands/test_cmd_registry_note_removal.py` | 2 | AC-3, AC-5 | `tests/agent/commands/test_cmd_registry_note_removal.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; Step 2 assertion diff | `tests/agent/commands/test_cmd_config_char.py` | 3 | AC-2, AC-5 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; Step 2 assertion diff | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-2, AC-5 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Step 2 found three other callers | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-2, AC-5 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 corrected the owner | `tests/agent/commands/test_agent_cmd_context.py` | 4 | AC-1, AC-5 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations | N/A: verification only, no file row | — | AC-4, AC-5 |  | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-121325 -->

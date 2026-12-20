## Goal
- Give the REPL-reserved command set (`/exit`) one owner, `scripts/agent/commands/command_defs_list.py`, and make `scripts/agent/repl.py`, the `/help` renderer in `scripts/agent/commands/registry.py`, and the docs checker consume it, with tests that enforce the parity.

## Priority
Low

## Scope
- **In-Scope**: add the owner to `command_defs_list.py`; consume it in `repl.py`, `registry.py`, and the docs checker (through `tools/_docs_consistency_lib.py`); add the parity and `/help` tests; adjust the checker-test fixture.
- **Out-of-Scope**: adding a second reserved command, the other docs-gate checks, the unreferenced copy in `repl_input_loop.py` (its own Plan), moving `_COMMANDS`, and any runtime import in `command_defs_list.py`.
- **Dependencies**: N/A: none. Sequencing-only: the input-loop residue Plan deletes the third copy; the registry lookup Plan edits `registry.py`; land one at a time and rebase.

## Background
`_REPL_RESERVED_COMMANDS = frozenset(["/exit"])` exists at `scripts/agent/repl.py:45` (live, returned by `reserved_repl_command_names()`), and the docs checker has its own copy at `tools/check_docs_consistency.py:224` used at `:256`; `registry.py:123` prints `/exit` as a literal help line. `command_defs_list.py` is the declared single source of `_COMMANDS` and imports only `agent.commands.command_defs`.

## Problem
Verification against the tree confirmed the duplication and corrected four details of the Issue that change the design. (1) `check_command_coverage` does not import `_COMMANDS`: it calls `extract_registered_command_names` in `tools/_docs_consistency_lib.py:435`, which regex-parses the source text of `command_defs_list.py` without importing it, and the checker tests (`tests/tools/test_check_docs_consistency_checks.py:92-96`) build a synthetic repository whose `command_defs_list.py` holds only a literal `_COMMANDS` list. The Issue's lazy import (the `:319` pattern) belongs to a different function, `_load_registered_commands`, so the shared constant must be read the same way, by source extraction, and the test fixture must write the constant. (2) The literal help line is not aligned with the loop format the Issue cites: it is `"  /exit"` followed by 23 spaces (name column 28), whereas the `_COMMANDS` loop uses `{name:<22} ` (column 23); byte-identical output therefore requires the width 28 for reserved lines. (3) No existing test asserts the `/exit` help line, so a `/help` regression test is added. (4) `repl.py` line numbers are `:45` and `:55-57`, one more than the Issue states.

## Reason for Change
Two constants that must agree with no test comparing them is the drift pattern `test_command_def_sync.py` exists to prevent, and a second reserved command would need four coordinated edits.

## Implementation Intent
Decision for the Issue's open question (recorded here): the owner is a name-to-help mapping `REPL_RESERVED_COMMAND_HELP` (`{"/exit": "Exit the REPL"}`) in `command_defs_list.py`, and `REPL_RESERVED_COMMANDS = frozenset(REPL_RESERVED_COMMAND_HELP)` is derived from it, so the names and the help text cannot disagree and a second reserved command is a one-line addition. `repl.py` returns the derived set, `registry.py` renders each reserved line with the legacy width, and `_docs_consistency_lib.py` gains `extract_reserved_command_names` that parses the mapping keys from source; `check_command_coverage` uses it and the local constant is deleted. `command_defs_list.py` gains no import.

## Requirements
- `REQ-001`: `command_defs_list.py` defines `REPL_RESERVED_COMMAND_HELP` (mapping) and the derived `REPL_RESERVED_COMMANDS` (frozenset) with a comment that reserved commands are handled by the REPL and absent from `_COMMANDS`, without any new import.
- `REQ-002`: `repl.py` deletes its local constant, imports the shared one, and `reserved_repl_command_names()` and `completion_command_names()` keep their semantics.
- `REQ-003`: `CommandRegistry._cmd_help` renders reserved commands from the shared mapping and `/help` output for the current command set is byte-identical, including the heading and the 28-character name column.
- `REQ-004`: `tools/_docs_consistency_lib.py` gains `extract_reserved_command_names(repo_root)` reading the mapping keys from the source text, `check_command_coverage` uses it, and the local constant in `tools/check_docs_consistency.py` is deleted; `--domain agent` reports the same result as before.
- `REQ-005`: Tests enforce the parity: the registry-consistency test asserts the `/help` reserved lines and that `reserved_repl_command_names()` equals the shared constant, and the checker tests assert that the extractor and the import agree and that the synthetic fixture exempts `/exit` through the extractor.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify | Add the shared reserved-command owner | REQ-001; AC-1 | `scripts/agent/commands/command_defs_list.py:25-30` imports only `agent.commands.command_defs` (checked in Step 2) | `tests/agent/commands/test_command_registry_consistency.py` | Verified |
| `scripts/agent/commands/registry.py` | Modify | Render reserved help lines from the shared mapping | REQ-003; AC-4 | `scripts/agent/commands/registry.py:119-125` (checked in Step 2) | `tests/agent/commands/test_command_registry_consistency.py` | Verified |
| `scripts/agent/repl.py` | Modify | Consume the shared constant | REQ-002; AC-2 | `scripts/agent/repl.py:45,55-62` (checked in Step 2) | `tests/agent/commands/test_command_registry_consistency.py` | Verified |
| `tests/agent/commands/test_command_registry_consistency.py` | Modify | Add the `/help` and parity assertions | REQ-003, REQ-005; AC-4, AC-6 | `tests/agent/commands/test_command_registry_consistency.py:150-165` (checked in Step 2) | itself | Verified |
| `tools/_docs_consistency_lib.py` | Modify | Add `extract_reserved_command_names` | REQ-004; AC-3 | `tools/_docs_consistency_lib.py:435-445` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tools/check_docs_consistency.py` | Modify | Use the extractor and delete the local constant | REQ-004; AC-3 | `tools/check_docs_consistency.py:224,256` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Write the constant in the fixture and add extractor tests | REQ-004, REQ-005; AC-3, AC-6 | `tests/tools/test_check_docs_consistency_checks.py:92-96,110-117` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/command_defs.py` | Defines `CommandDef`; the only import of the owner module, which must not grow | REQ-001 |
| `tests/agent/commands/test_command_def_sync.py` | Existing parity contract through `reserved_repl_command_names()` (`:296-297`) | REQ-002 |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Documents `/exit` as reserved at `:42`; wording stays valid | REQ-004 |
| `tools/TOOL_DESCRIPTIONS.md` | Row for `check_docs_consistency.py` (`:279`); behavior unchanged | REQ-004 |

## Acceptance Criteria
- AC-1: `command_defs_list.py` defines the mapping and the derived frozenset and has no new import (REQ-001).
- AC-2: `rg -n "_REPL_RESERVED_COMMANDS" scripts/agent/repl.py tools/check_docs_consistency.py` returns no match and `uv run pytest tests/agent/commands/test_command_def_sync.py tests/agent/commands/test_command_registry_consistency.py -q` passes (REQ-002).
- AC-3: `uv run python tools/check_docs_consistency.py --domain agent` prints the same result as before the change and `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` passes (REQ-004).
- AC-4: the `/help` lines under `REPL control commands:` are byte-identical to the legacy literal (REQ-003).
- AC-5: `uv run ruff check scripts tools tests`, `uv run mypy --no-namespace-packages scripts/agent/commands scripts/agent/repl.py`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` pass (REQ-001).
- AC-6: the new assertions fail when the mapping and the consumers are made to disagree (verified once by a temporary edit) (REQ-005).

## Tests
- Add a `/help` assertion that the output contains `"  /exit" + 23 spaces + "Exit the REPL"` under `REPL control commands:` (REQ-003, REQ-005).
- Add a test that `extract_reserved_command_names` on the real repository equals `REPL_RESERVED_COMMANDS`, and one on a synthetic repository with two reserved names (REQ-004, REQ-005).
- Update the synthetic-repository helper to write the mapping so `test_command_coverage_clean` keeps exempting `/exit` (REQ-005).

## Documentation Impact
No document change expected (REQ-004): `agent_07_03:42` and the `agent_07_07` to `agent_07_10` chapters already describe `/exit` as REPL-handled, and the `tools/TOOL_DESCRIPTIONS.md` row stays accurate because only the constant's owner moves; confirm with `rg -n "reserved" docs/23_agent`. The generated reference regenerates through the documentation gates; edits follow `skills/python-documentation/SKILL.md` and `rules/tool-gates.md`.

## Assumptions
- The checker keeps its no-import design: `extract_registered_command_names` is source-based and a lazy import in `check_command_coverage` would break the synthetic-repository tests.
- The mapping literal stays a flat `{"/name": "help"}` dictionary so the regex extraction in the tools library stays valid; a comment in `command_defs_list.py` says so.
- Overlap with the other Plans that edit `registry.py` or the tests is sequencing only; the hunks are disjoint.
- Overlap on `scripts/agent/commands/registry.py` with the pass-through initializer Plan (`plans/20261214-203040_replrev001_remove-mixin-passthrough-inits.md`) was judged compatible in Step 8b: that Plan edits mixin constructors, this one edits only `_cmd_help`; land one at a time and rebase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a future reserved command needs per-command help beyond one line | No second reserved command exists | Decided: the mapping carries one help line per name; extend then | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify | High | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | High | 3 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/repl.py` | Modify | High | 6 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_registry_consistency.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/_docs_consistency_lib.py` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_docs_consistency.py` | Modify | Medium | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (seven targets across `scripts/`, `tools/`, and `tests/`).

Architecture: the owner module stays a leaf (no runtime import), `registry.py` and `repl.py` import from it, the checker reads it as text; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "_REPL_RESERVED_COMMANDS|reserved_repl_command_names|REPL control" scripts tools tests docs` lists the two constants, the accessor and its two test users, and the help literal. Consumer scan (a constant moves and a helper is added): every consumer is a row.

Predictable fallout check: pinned counts and tool inventory are unaffected (no tool is added; `tools/TOOL_DESCRIPTIONS.md` row unchanged); generated blocks: the generated reference lists the new module constants and the removed `repl.py` private constant is not listed (regenerate and review); module size: `command_defs_list.py` and `_docs_consistency_lib.py` stay below the limit (checked with `check_module_size.py`); skill size: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: none.

Validation quality baseline (HEAD `655b82704`): `check_docs_consistency.py --domain agent` reports "No issues found."; `ruff` clean for the touched files. diff-cover: new helper lines are covered by the new tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Owner and tests first**
   - [ ] Add the mapping and the derived frozenset (REQ-001; `scripts/agent/commands/command_defs_list.py`)
   - [ ] Add the `/help`, parity, and extractor tests; update the fixture helper (REQ-005; `tests/agent/commands/test_command_registry_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`)
2. **Phase 2: Consumers**
   - [ ] Consume the constant in `repl.py` and render help from the mapping with the legacy width (REQ-002, REQ-003; `scripts/agent/repl.py`, `scripts/agent/commands/registry.py`)
   - [ ] Add the extractor, use it in `check_command_coverage`, delete the local constant (REQ-004; `tools/_docs_consistency_lib.py`, `tools/check_docs_consistency.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan and the before/after docs-gate comparison; the scripts are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/`, `scripts/agent/repl.py` | Unit | `uv run pytest tests/agent/commands/test_command_def_sync.py tests/agent/commands/test_command_registry_consistency.py -q` | Pass |
| `tools/` | Unit and gate | `uv run pytest tests/tools/test_check_docs_consistency_checks.py tests/tools/test_check_agent_docs_consistency.py -q`; `uv run python tools/check_docs_consistency.py --domain agent` | Pass; same result as before |
| `scripts/`, `tools/`, `tests/` | Static and contract | `uv run ruff check scripts tools tests`; `uv run mypy --no-namespace-packages scripts/agent/commands scripts/agent/repl.py`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken |
| `docs/` | Doc gates | `uv run python tools/run_validation_gates.py` | Pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: the checker's regex fails to find the mapping and the exemption silently disappears → **Mitigation**: the extractor test runs against the real file and the synthetic repository, and `--domain agent` is compared before and after.
- **Risk**: `/help` output shifts by a column → **Mitigation**: the new test pins the legacy line byte for byte.
- **Risk**: a future edit reformats the mapping into a form the regex cannot read → **Mitigation**: the comment in `command_defs_list.py` states the flat-literal rule and the real-file test fails on a mismatch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: owner and tests (rows 1, 4, 7) | Completed | — | 20261215-173847 |  |
| 2 | Phase 2: consumers (rows 2, 3, 5, 6) | Completed | — | 20261215-173847 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120642_01_scripts_agent_commands_command_defs_list.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120642_02_scripts_agent_commands_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120642_03_scripts_agent_repl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120642_04_tests_agent_commands_test_command_registry_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120642_05_tools__docs_consistency_lib.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120642_06_tools_check_docs_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120642_07_tests_tools_test_check_docs_consistency_checks.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102123_replrev005_single-source-reserved-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114648
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/registry.py`, `scripts/agent/repl.py`, `tests/agent/commands/test_command_registry_consistency.py`, `tools/_docs_consistency_lib.py`, `tools/check_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; decision recorded in Plan Intent | `scripts/agent/commands/command_defs_list.py` | 1 | AC-1 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints; Step 2 measured the literal width | `scripts/agent/commands/registry.py` | 2 | AC-4 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; `repl.py:45-62` | `scripts/agent/repl.py` | 2 | AC-2 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints; Step 2 measured the literal width | `tests/agent/commands/test_command_registry_consistency.py` | 1 | AC-4, AC-6 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations | `tests/agent/commands/test_command_registry_consistency.py` | 1 | AC-4, AC-6 | `tests/agent/commands/test_command_registry_consistency.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 2 found the regex-extraction design | `tools/_docs_consistency_lib.py` | 2 | AC-3 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 2 found the regex-extraction design | `tools/check_docs_consistency.py` | 2 | AC-3 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 2 found the regex-extraction design | `tests/tools/test_check_docs_consistency_checks.py` | 1 | AC-3, AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations | `tests/tools/test_check_docs_consistency_checks.py` | 1 | AC-3, AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120642 -->

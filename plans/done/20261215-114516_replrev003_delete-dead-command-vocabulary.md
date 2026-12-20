## Goal
- Delete the dead command vocabulary: the four unused enums in `scripts/agent/commands/enums.py` (the whole module) and the unused `MaskedArgs` DTO in `scripts/agent/commands/models.py`, remove the one test that asserted against the enum, and regenerate the manifest and generated reference.

## Priority
Low

## Scope
- **In-Scope**: delete `commands/enums.py`; delete `MaskedArgs` from `commands/models.py` and fix the module docstring if needed; delete `test_mcp_action_no_install`; regenerate the manifest and `agent_14`.
- **Out-of-Scope**: the `/mcp` subcommand validation logic, the pass-through constructors, the exception vocabulary, merging `models.py` into `cmd_config_stats.py`, the `StatsViewModel` field changes owned by the counters and stats-typing Plans, and new registry-derived constants.
- **Dependencies**: N/A: none. Sequencing-only: the memory counters Plan and the stats typing Plan edit `StatsViewModel` in the same `models.py`; the exception-trim Plan regenerates the same references. Land one at a time and regenerate once per commit.

## Background
`scripts/agent/commands/enums.py` (998 B) defines `CommandKind`, `DbAction`, `McpAction`, and `SessionAction`; the only importer is one test (`tests/agent/commands/test_cmd_mcp.py:1317-1319`). `MaskedArgs` (`scripts/agent/commands/models.py:20`) has no reference outside its definition. `_COMMANDS` in `command_defs_list.py` is the single source of the live command set.

## Problem
Two unsynchronized descriptions of the command set exist, and the test `test_mcp_action_no_install` asserts against an enum production never consults, so it appears to guard `/mcp install` rejection while the real guard is `test_invalid_subcommand_shows_usage` (`test_cmd_mcp.py:630-640`). Verification against the tree confirmed the Issue and corrected two details: the generated references that list the names are `agent_14_reference-api-subpackages-generated.md:46-49,61` and the manifest entries at `registry/manifests/agent_api.yaml:81-97,156-157`; `agent_13` carries none of them, so only `agent_14` and the manifest are regenerated; and `McpAction` lists `PROBE`, which `/mcp` does not accept, confirming the drift.

## Reason for Change
Dead enums imply a command contract the handlers do not use, and the sub-2KB consolidation review for `commands/` ends with this deletion.

## Implementation Intent
Delete, do not replace. Keep `LatencySnapshot` and `StatsViewModel` untouched. The consolidation review outcome is recorded in this Plan's Design: only `enums.py` is dead; `__init__.py`, `models.py`, `cmd_tooling.py`, `token_display.py`, `mixin_base.py`, and `exceptions.py` stay as separate modules for the reasons in the Issue.

## Requirements
- `REQ-001`: Delete `scripts/agent/commands/enums.py`; `rg -n "commands\.enums" scripts tests docs` returns no match outside historical documents.
- `REQ-002`: Delete `class MaskedArgs` from `models.py`, keeping `LatencySnapshot` and `StatsViewModel` and an accurate module docstring (and the `Any` import only if still used).
- `REQ-003`: Delete `test_mcp_action_no_install` and keep the `/mcp install` rejection assertion `test_invalid_subcommand_shows_usage` intact.
- `REQ-004`: Regenerate `registry/manifests/agent_api.yaml` and `agent_14` so `CommandKind`, `DbAction`, `McpAction`, `SessionAction`, and `MaskedArgs` disappear and no other row changes.
- `REQ-005`: No replacement constants are introduced and no behavior changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Delete `test_mcp_action_no_install` | REQ-003; AC-3 | `tests/agent/commands/test_cmd_mcp.py:1316-1319`; the live guard is at `:630-640` (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/enums.py` | Delete | Delete the module | REQ-001, REQ-005; AC-1 | `scripts/agent/commands/enums.py` (998 B); the only importer is the test above (checked in Step 3) | N/A: deleted file | Verified |
| `scripts/agent/commands/models.py` | Modify | Delete `MaskedArgs` | REQ-002; AC-2 | `scripts/agent/commands/models.py:20-24`; no reference elsewhere (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify | Regenerate with the manifest generator | REQ-004; AC-4 | `registry/manifests/agent_api.yaml:81-97,156-157` (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the guarded block | REQ-004; AC-4 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:46-49,61` (checked in Step 3) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | `_COMMANDS`, the single source of the live command set | REQ-005 |
| `scripts/agent/commands/cmd_mcp.py` | Raises `UnknownSubcommandError` at `:432`; the real guard | REQ-003 |
| `tests/agent/commands/test_command_def_sync.py` | Enforces `_COMMANDS` consistency; unaffected | REQ-005 |
| `tests/agent/commands/test_removed_commands.py` | Removed-command coverage that stays | REQ-003 |

## Acceptance Criteria
- AC-1: `scripts/agent/commands/enums.py` does not exist and `rg -n "commands\.enums|commands/enums" scripts tests docs` shows no match outside historical documents (REQ-001).
- AC-2: `rg -n "MaskedArgs" scripts tests registry docs` returns no match and `models.py` still defines `LatencySnapshot` and `StatsViewModel` (REQ-002).
- AC-3: `uv run pytest tests/agent/commands/test_cmd_mcp.py -q` passes and the only removed node is `test_mcp_action_no_install` (REQ-003).
- AC-4: after `uv run python tools/generate_reference_table.py --manifests`, only the five names disappear and `--check` reports no drift (REQ-004).
- AC-5: `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `uv run pytest tests/agent/commands -q`, and `PYTHONPATH=scripts uv run lint-imports` pass (REQ-005).

## Tests
- Run `uv run pytest tests/agent/commands -q` before and after and confirm the only removed node is `test_mcp_action_no_install` (REQ-003).
- The `/mcp install` rejection test stays and is not weakened (REQ-003).

## Documentation Impact
Generated only (REQ-004): the manifest and `agent_14`; no hand-written document describes the `/db` enum group or `MaskedArgs` (`rg` over `docs`). Edits follow the doc gates of `rules/tool-gates.md`.

## Assumptions
- The Issue's open question about merging `models.py` is answered by keeping the module: the view models are a display contract and the counters and stats-typing Plans edit them.
- Overlap with other Frozen Plans on `models.py` and the generated reference is sequencing only.
- The Issue's claim that `agent_13` lists the enums is not true in the current tree; only `agent_14` does.
- Overlap on `registry/manifests/agent_api.yaml` and `agent_14_reference-api-subpackages-generated.md` between the exception-trim Plan and the vocabulary-deletion Plan was judged compatible in Step 8b: they remove different manifest rows; land one at a time and regenerate once per commit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `models.py` should later merge into `cmd_config_stats.py` | Depends on whether other modules need the view models | Left as a separate decision; the Plan keeps the module | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/enums.py` | Delete | Low | 3 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/commands/models.py` | Modify | Medium | 0 | High (94% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 45 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 26 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (five targets; a module deletion and generated files).

Architecture: no import-layer change; `lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "commands\.enums|CommandKind|DbAction|McpAction|SessionAction|MaskedArgs" scripts tests docs registry tools` finds the definitions, one test import, the manifest rows, and `agent_14` rows. Consumer scan (module and DTO deletion): every candidate is a row.

Consolidation review of sub-2KB files in `scripts/agent/commands/` (sizes at HEAD `655b82704`): `__init__.py` (marker, not mergeable); `enums.py` (dead, deleted here); `models.py` (live view models, kept); `cmd_tooling.py` (a mixin in the registry MRO, kept); `token_display.py` (shared collaborator of the context mixin, kept); `mixin_base.py` and `exceptions.py` (most-imported modules, kept to avoid concentrating fan-in).

Predictable fallout check: generated blocks - five manifest entries and five generated rows disappear; pinned counts: none found for the enum count; module size, skill size, tool inventory: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: none.

Validation quality baseline: `vulture --min-confidence 60` flags the four enums and `MaskedArgs` as unused (live classes are raised dynamically); `bandit` has no finding for the touched files. diff-cover: deletions only; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Remove the enum test**
   - [ ] Delete `test_mcp_action_no_install` and run the file green (REQ-003; `tests/agent/commands/test_cmd_mcp.py`)
2. **Phase 2: Delete the dead code**
   - [ ] Delete `enums.py` and `MaskedArgs` (REQ-001, REQ-002, REQ-005; `scripts/agent/commands/enums.py`, `scripts/agent/commands/models.py`)
3. **Phase 3: Regenerate**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and `--check` and confirm only the five names changed (REQ-004; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q` | Pass; one node removed |
| `scripts/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests`; `--check` | Five entries removed; no drift |
| repository | Claim sweep | `rg -n "commands\.enums|MaskedArgs" scripts tests docs registry` | No match |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: deleting the enum test lowers coverage of the `/mcp install` rejection → **Mitigation**: `test_invalid_subcommand_shows_usage` asserts it with live code and stays.
- **Risk**: the generator rewrites more rows than the five → **Mitigation**: inspect the diff and stop on other changes.
- **Risk**: concurrent edits to `models.py` by the counters and typing Plans → **Mitigation**: land one at a time; the hunks are disjoint (`MaskedArgs` versus `StatsViewModel`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: remove the enum test (row 1) | Completed | — | 20261215-164218 |  |
| 2 | Phase 2: delete the dead code (rows 2-3) | Completed | — | 20261215-164218 |  |
| 3 | Phase 3: regenerate manifest and reference (rows 4-5) | Completed | — | 20261215-164218 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120426_01_tests_agent_commands_test_cmd_mcp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-120426_02_scripts_agent_commands_enums.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120426_03_scripts_agent_commands_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120426_04_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-120426_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102121_replrev003_delete-dead-command-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114516
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/test_cmd_mcp.py`, `scripts/agent/commands/enums.py`, `scripts/agent/commands/models.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Constraints; `test_cmd_mcp.py:1316-1319` and `:630-640` | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; sole importer is one test | `scripts/agent/commands/enums.py` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Constraints | `scripts/agent/commands/enums.py` | 2 | AC-1 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes; `models.py:20` | `scripts/agent/commands/models.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; Step 2 locations | `registry/manifests/agent_api.yaml` | 3 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; Step 2 locations | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120426 -->

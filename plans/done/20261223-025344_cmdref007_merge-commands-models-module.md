## Goal
- Move `StatsViewModel` into its only production importer and delete `scripts/agent/commands/models.py`.

## Priority
Low

## Scope
- **In-Scope**: Moving the dataclass into `cmd_config_stats.py`, deleting the module, removing its docstring baseline row and regenerating the manifest and reference table.
- **Out-of-Scope**: Changing fields or behavior, other ADR-019 candidates, and editing the dated ADR-019 inventory (ADR-019 records each merge by its own plan and procedure).
- **Dependencies**: Runs after the cmdref002 Plan, which removes a field of the dataclass in the same two files. The cmdref003 Plan regenerates the same manifest and generated table; regenerate again in whichever lands second.
  - **Depends on**: plans/20261223-021424_cmdref002_config-display-stale-sources.md | phase all | it removes `rag_db_configured` from the same two files

## Background
ADR-019 lists `scripts/agent/commands/models.py` as a candidate with `cmd_config_stats.py` as the target and requires an owner decision for each candidate.

## Problem
The module holds one view model, `StatsViewModel`, whose only production importer is `cmd_config_stats.py`.

## Reason for Change
The owner asked for small files to be considered for merging, and the candidate needs a final decision.

## Implementation Intent
Move the dataclass unchanged above the functions that build it and delete the module.

## Requirements
- `REQ-001`: `StatsViewModel` is defined in `cmd_config_stats.py` with unchanged fields and defaults, and `models.py` no longer exists.
- `REQ-002`: The manifest and the generated reference table are regenerated, not hand-edited, and the docstring baseline row is removed.
- `REQ-003`: `/stats` output is unchanged, and the import layer contracts and module size limit still pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config_stats.py` | Modify: define `StatsViewModel` in this module and drop its import. | It is the only production importer. | REQ-001, REQ-003 / AC-1, AC-3 | `from agent.commands.models import StatsViewModel` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/models.py` | Delete the module. | Its only content moves. | REQ-001 / AC-1 | `class StatsViewModel` is the only definition (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the row of the deleted module. | A row for a missing file is stale. | REQ-002 / AC-2 | Row `agent/commands/models.py` with `missing separator` (checked in Step 2) | N/A: the checker is the test | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | It lists symbols under the removed path. | REQ-002 / AC-2 | `name: StatsViewModel` under `scripts/agent/commands/models.py` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify the generated block by regenerating it. | It lists symbols under the removed path. | REQ-002 / AC-2 | Row for `StatsViewModel` (checked in Step 2) | N/A: the drift check is the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The candidate rule, the approval gate and the earlier verification of this candidate. | REQ-001 |
| `tests/agent/commands/test_agent_cmd_config.py` | Exercises `/stats` output, which must not change. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "commands\.models" scripts tests tools` prints nothing and `StatsViewModel` is defined in `cmd_config_stats.py`.
- `AC-2` (REQ-002): `tools/generate_reference_table.py --check` reports no drift and `tools/check_docstrings.py` passes.
- `AC-3` (REQ-003): The command tests, `lint-imports` (10 kept) and `tools/check_module_size.py` pass.

## Tests
- The existing command tests exercise `/stats` through the mixin; no test imports the module, so no test changes (REQ-001, REQ-003).

## Documentation Impact
Only the generated reference table changes, by regeneration (REQ-002).

## Assumptions
- The cmdref002 Plan lands first, so the moved class has no `rag_db_configured` field.
- Shared manifest, generated table and baseline edits with other Plans are compatible: regeneration is repeated and each Plan removes its own baseline rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/models.py` | Delete | Low | 3 | High (95% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision: merge approval for this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the module.
- Choice: A, approve.
- Reason: `StatsViewModel` is the return type of `_collect_stats` and is consumed only by the same mixin, so type and producer belong together. The name `commands/models.py` suggests a shared model module, which it is not. The merged file is about 7 KB, far below the 32768 B gate, and no test, tool or deploy script imports the module.
- Rejected option B: it would be worth keeping if a second command needed view models; none does.

### Analysis
Consumer scan (`rg`, checked in Step 3): the importer (target row), the manifest and generated rows (target rows), the baseline row (target row), the dated ADR-019 text: not affected. No symbol is renamed. Fallout check: no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Move the dataclass and delete the module**
   - [ ] Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-003; `scripts/agent/commands/cmd_config_stats.py`).
   - [ ] Move the class into `scripts/agent/commands/cmd_config_stats.py` (REQ-001).
   - [ ] Delete `scripts/agent/commands/models.py` (REQ-001).
   - [ ] Remove the row from `tools/check_docstrings_baseline.txt` (REQ-002).
2. **Phase 2: Regenerate and verify**
   - [ ] Run `tools/generate_reference_table.py --manifests` for `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-002).
   - [ ] Run the Validation plan for `scripts/agent/commands/cmd_config_stats.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/commands/cmd_config_stats.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: models-merge | **Phases**: 1, 2 | **Reason**: the drift check and baseline checker fail until both land

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/commands` | Unit | `uv run pytest tests/agent/commands` | All pass | 477 passed |
| `registry/`, `docs/` | Drift | `uv run python tools/generate_reference_table.py --check` | No drift | No drift found |
| `scripts/` | Size | `uv run python tools/check_module_size.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Regeneration pulls unrelated symbol changes from another unfinished cycle. → **Mitigation**: Regenerate on a tree that holds only this change and review the diff.
- **Risk**: The cmdref002 Plan has not landed. → **Mitigation**: The `Depends on` bullet orders this Plan after it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move StatsViewModel | Completed | — | 20261223-153445 |  |
| 2 | Regenerate and verify | Completed | — | 20261223-153445 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151656_01_scripts_agent_commands_cmd_config_stats.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-151656_02_scripts_agent_commands_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151656_03_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151656_04_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151656_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003827_cmdref007_merge-commands-models-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025344
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/models.py`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/commands/cmd_config_stats.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/commands/cmd_config_stats.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/commands/models.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-2 | `tools/generate_reference_table.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-2 | `tools/generate_reference_table.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-2 | `tools/generate_reference_table.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151656 -->

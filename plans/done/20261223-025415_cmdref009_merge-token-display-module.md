## Goal
- Move `TokenDisplay` and `_token_source_label()` into their only production importer and delete `scripts/agent/commands/token_display.py`.

## Priority
Low

## Scope
- **In-Scope**: Moving the class and the helper unchanged into `cmd_context.py`, deleting the module, repointing one test import and regenerating the manifest and reference table.
- **Out-of-Scope**: Inlining the method into `_ContextMixin`, any change to the printed lines, other ADR-019 candidates, and editing the dated ADR-019 inventory.
- **Dependencies**: Runs after the cmdref006 and cmdref003 Plans, which edit `cmd_context.py`; cmdref003 also regenerates the same manifest and table.
  - **Depends on**: plans/20261223-021505_cmdref006_unused-diff-header-regex.md | phase all | it removes unused code from the target module
  - **Depends on**: plans/20261223-014423_cmdref003_usage-from-command-defs.md | phase all | it edits the target module and the generated files

## Background
ADR-019 lists `scripts/agent/commands/token_display.py` as a candidate with `cmd_context.py` as the target and requires an owner decision for each candidate. An earlier consolidation made `TokenDisplay` inherit `MixinBase` and left the merge open.

## Problem
A small module holds display code that only the context mixin uses.

## Reason for Change
The owner asked for small files to be considered for merging, and the candidate needs a final decision.

## Implementation Intent
Move the two definitions above `_ContextMixin` as they are and delete the module.

## Requirements
- `REQ-001`: `TokenDisplay` and `_token_source_label` are defined in `cmd_context.py` with unchanged bodies, `_ContextMixin` keeps `TokenDisplay` as its first base, and `token_display.py` no longer exists.
- `REQ-002`: The one test import is repointed, and the manifest and generated table are regenerated.
- `REQ-003`: `/context` output is unchanged, and the import layer contracts and module size limit still pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_context_refactor.py` | Modify: import `_token_source_label` from `cmd_context`. | It imports the removed module. | REQ-002 / AC-2 | `from agent.commands.token_display import _token_source_label` (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify: define the helper and the class in this module, add the `ContextStateView` type-checking import, and drop the module import. | It is the only production importer. | REQ-001, REQ-003 / AC-1, AC-3 | `from agent.commands.token_display import TokenDisplay` and `class _ContextMixin(TokenDisplay, MixinBase)` (checked in Step 2) | `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `scripts/agent/commands/token_display.py` | Delete the module. | Its only content moves. | REQ-001 / AC-1 | Defines `_token_source_label` and `TokenDisplay` only (checked in Step 2) | `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | It lists symbols under the removed path. | REQ-002 / AC-2 | `name: TokenDisplay` under `scripts/agent/commands/token_display.py` (checked in Step 2) | N/A: the drift check is the test | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify the generated block by regenerating it. | It lists symbols under the removed path. | REQ-002 / AC-2 | Row for `TokenDisplay` (checked in Step 2) | N/A: the drift check is the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The candidate rule and the approval gate. | REQ-001 |
| `scripts/agent/commands/mixin_base.py` | The base class of both mixins. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n token_display scripts tests tools` prints nothing and `_ContextMixin` lists `TokenDisplay` before `MixinBase`.
- `AC-2` (REQ-002): The refactor tests pass and `tools/generate_reference_table.py --check` reports no drift.
- `AC-3` (REQ-003): The command tests, `lint-imports` (10 kept) and `tools/check_module_size.py` pass.

## Tests
- Existing label and context tests run unchanged apart from one import line (REQ-002, REQ-003).

## Documentation Impact
Only the generated reference table changes, by regeneration (REQ-002).

## Assumptions
- The two earlier Plans leave the `TokenDisplay` import and base list in place.
- Shared manifest and generated table edits with other Plans are compatible: regeneration is repeated.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_cmd_context_refactor.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low | 11 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/token_display.py` | Delete | Low | 2 | High (86% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |

## Design
### Owner decision: merge approval for this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge, keeping the class; (B) approve and inline the method into `_ContextMixin`; (C) reject.
- Choice: A.
- Reason: `TokenDisplay` renders one block of `/context` output, has no other consumer and no other mixin uses it, so it belongs with the context command. The merged file is about 11 KB, far below the 32768 B gate. Keeping the class preserves the earlier typing decision and the pinned mixin count, which counts only names ending in `Mixin`.
- Rejected: B changes structure beyond a move; C is reasonable only if another command needed the display, and none does.

### Analysis
Consumer scan (`rg`, checked in Step 3): the importer and one test (target rows), manifest and generated rows (target rows), the dated ADR-019 text: not affected. Fallout check: no baseline row exists for the removed module; no inventory changes.

## Implementation steps
1. **Phase 1: Move the definitions and delete the module**
   - [ ] Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-003; `scripts/agent/commands/cmd_context.py`).
   - [ ] Change the import in `tests/agent/commands/test_cmd_context_refactor.py` (REQ-002).
   - [ ] Move the helper and class into `scripts/agent/commands/cmd_context.py` (REQ-001).
   - [ ] Delete `scripts/agent/commands/token_display.py` (REQ-001).
2. **Phase 2: Regenerate and verify**
   - [ ] Run `tools/generate_reference_table.py --manifests` for `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-002).
   - [ ] Run the Validation plan for `scripts/agent/commands/cmd_context.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/commands/cmd_context.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: token-display-merge | **Phases**: 1, 2 | **Reason**: the drift check fails until both land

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
- **Risk**: An earlier Plan has not landed and its edits conflict with the moved block. → **Mitigation**: The `Depends on` bullets order this Plan after both.
- **Risk**: Regeneration pulls unrelated symbol changes. → **Mitigation**: Regenerate on a tree that holds only this change and review the diff.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move TokenDisplay | Completed | — | 20261223-153540 |  |
| 2 | Regenerate and verify | Completed | — | 20261223-153540 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151741_01_tests_agent_commands_test_cmd_context_refactor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151741_02_scripts_agent_commands_cmd_context.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-151741_03_scripts_agent_commands_token_display.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151741_04_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151741_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003829_cmdref009_merge-token-display-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025415
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/agent/commands/test_cmd_context_refactor.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/token_display.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes | `tests/agent/commands/test_cmd_context_refactor.py` | 1 | AC-2 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/commands/cmd_context.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/commands/cmd_context.py` | 1, 2 | AC-1, AC-3 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/commands/token_display.py` | 1 | AC-1 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-2 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-2 | `tests/agent/commands/test_cmd_context_refactor.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151741 -->

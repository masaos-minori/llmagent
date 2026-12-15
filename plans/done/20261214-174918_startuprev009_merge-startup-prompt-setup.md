## Goal
- Fold `PromptSetup` from the 1,023 B module `scripts/agent/startup_prompt_setup.py` into `scripts/agent/startup.py`, delete the module, and repoint its importers, test file, docstring reference and baseline row, with no behavior change in prompt resolution.

## Priority
Low

## Scope
- **In-Scope**: moving the class verbatim into `scripts/agent/startup.py`; deleting `scripts/agent/startup_prompt_setup.py`; the docstring cross-reference in `scripts/agent/prompt_source.py`; the import in `tests/agent/test_startup_prompt_setup.py`; the stale `tools/check_docstrings_baseline.txt` row of the deleted module; regenerating the generated reference row in `docs/23_agent/agent_13_reference-api-generated.md`.
- **Out-of-Scope**: merging `output_tags.py`, `shared/enums.py`, `shared/exceptions.py`, `__init__.py`, `__main__.py` (the Issue's consolidation review gives the reasons); typing `ctx` of `PromptSetup` (sibling Plan startuprev010); any change to prompt resolution or the memory-injection boundary; folding the test file into `tests/agent/test_startup.py`.
- **Dependencies**: The wrapper-removal Plan (startuprev002) edits `scripts/agent/startup.py` first, and this Plan rebases onto it (the Issue allows either order). The typing Plan (startuprev010) is cleaner after this one.
  - **Depends on**: plans/20261214-174830_startuprev002_remove-startup-wrapper-methods.md | phase all | edits `startup.py` call sites of `PromptSetup`; this Plan rebases onto it

## Background
`PromptSetup` was extracted into its own module during the startup separation. The module is one class with `__init__(ctx, view)` and `setup_prompt()`, which resolves the initial prompt through `agent.prompt_source`.

## Problem
Confirmed in Step 3: the only production importer is `scripts/agent/startup.py:23` (constructed at `:70`); the module is 1,023 B. A one-class module with a single client adds a file, an import and a test-file indirection without a boundary benefit. Step 2 found fallout the Issue omits: (a) `tools/check_docstrings_baseline.txt:77` holds a row for `agent/startup_prompt_setup.py` that would go stale after deletion; (b) `docs/23_agent/agent_13_reference-api-generated.md:174` lists the class under the old path; (c) `scripts/llmagent.egg-info/SOURCES.txt:56` lists the file but is git-ignored build output, so it is not a target. The Issue's consolidation review of the other sub-2KB files (package markers, entry point, leaf constants, shared vocabulary) was re-read and holds.

## Reason for Change
The consolidation review for files of 2 KB or less found this module the only net-positive merge.

## Implementation Intent
Copy `PromptSetup` into `startup.py` unchanged (keep `ctx: Any`; its imports follow `startup.py`'s style, with `load_prompt_source` imported at module level and `Any` added to the existing `typing` import), delete the module and its import, repoint the test import and the docstring, remove the stale docstring-baseline row, and regenerate the reference.

## Requirements
- `REQ-001`: `PromptSetup` lives in `scripts/agent/startup.py` with identical behavior; `scripts/agent/startup_prompt_setup.py` no longer exists.
- `REQ-002`: No live reference to `agent.startup_prompt_setup` remains in `scripts/`, `tests/`, `tools/` or `docs/` (archived `issues/done/`, `plans/done/`, `implementations/done/` text and git-ignored build output excepted).
- `REQ-003`: All three tests of `tests/agent/test_startup_prompt_setup.py` still exist and pass, importing from `agent.startup`.
- `REQ-004`: The checker baselines and the generated reference are consistent with the deletion.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-14 (fallout): added registry/manifests/agent_api.yaml — generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists PromptSetup under the deleted module

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Add `PromptSetup`; remove the import of the deleted module | `REQ-001` | `REQ-001` / AC-1 | Import at `:23`, construction at `:70`; module is 9,666 B so the merge stays far below the 32,768 B gate (checked in Step 3) | `tests/agent/test_startup_prompt_setup.py`, `tests/agent/test_startup.py` | Verified |
| `scripts/agent/startup_prompt_setup.py` | Delete the module | `REQ-001`, `REQ-002` | `REQ-001`, `REQ-002` / AC-1, AC-2 | 1,023 B; one class; one importer (checked in Step 3) | `tests/agent/test_startup_prompt_setup.py` | Verified |
| `scripts/agent/prompt_source.py` | Update the docstring cross-reference at `:6` to `agent.startup` | `REQ-002` | `REQ-002` / AC-2 | `(agent.startup_prompt_setup)` at `:6` (checked in Step 3) | `tests/agent/test_startup_prompt_setup.py` | Verified |
| `tests/agent/test_startup_prompt_setup.py` | Import `PromptSetup` from `agent.startup`; update the module docstring path | `REQ-003` | `REQ-003` / AC-3 | Import at `:20`; 101 lines, 3 test functions (checked in Step 3) | itself | Verified |
| `tools/check_docstrings_baseline.txt` | Remove the row of the deleted module | `REQ-004` | `REQ-004` / AC-4 | Row at `:77` (`agent/startup_prompt_setup.py	missing separator`) (checked in Step 3) | N/A: baseline data file, checked by `tools/run_validation_gates.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate; the `PromptSetup` row moves under `scripts/agent/startup.py` | `REQ-004` | `REQ-004` / AC-4 | Row at `:174` lists the old path (checked in Step 3) | N/A: generated file, checked by the docs gate | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate the agent API manifest: the PromptSetup entry moves from scripts/agent/startup_prompt_setup.py to scripts/agent/startup.py; it is the source of the generated reference table | generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists PromptSetup under the deleted module | REQ-004 / AC-4 | registry/manifests/agent_api.yaml:1903-1907 lists PromptSetup under scripts/agent/startup_prompt_setup.py (checked in Step 3c) | N/A: generated manifest, checked by generate_reference_table.py --check | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_startup.py` | Mentions `tests/agent/test_startup_prompt_setup.py` in a historical docstring at `:573`; the file name stays valid because the test file is kept | `REQ-003` |
| `docs/23_agent/agent_02_runtime-architecture.md` | Describes the stage by name; confirm no module path is quoted | `REQ-002` |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Same confirmation for the startup and health page | `REQ-002` |
| `tools/test_taxonomy_baseline.txt` | Holds a row for the test file at `:139`; the file is kept, so the row stays | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `scripts/agent/startup_prompt_setup.py` does not exist and `rg "class PromptSetup" scripts` matches only `scripts/agent/startup.py`.
- AC-2 (`REQ-002`): `rg "startup_prompt_setup" scripts tests tools docs` matches nothing except the test file name and its own path mentions in `tests/agent/test_startup_prompt_setup.py` and `tests/agent/test_startup.py:573`, and `tools/test_taxonomy_baseline.txt`.
- AC-3 (`REQ-003`): `tests/agent/test_startup_prompt_setup.py` collects the same 3 tests as before and they pass.
- AC-4 (`REQ-004`): `uv run python tools/run_validation_gates.py` passes with the docstring baseline row removed and the reference regenerated.

## Tests
- T-001 (`REQ-001`, `REQ-003`): `tests/agent/test_startup_prompt_setup.py` (3 tests) and `tests/agent/test_startup.py` pass; node ids compared before and after.
- T-002 (`REQ-002`, `REQ-004`): the AC-2 scan, `uv run ruff check`, `uv run mypy --no-namespace-packages`, and the docs gate.

## Documentation Impact
`docs/23_agent/agent_13_reference-api-generated.md` must be regenerated (REQ-004) via the docs gate; `docs/23_agent/agent_02_runtime-architecture.md` and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` quote no module path (`rg` found none in Step 3), so no hand edit.

## Assumptions
- Further overlap judgment (Step 8b): compatible overlap on `docs/23_agent/agent_13_reference-api-generated.md` with the startuprev007 and startuprev008 Plans (generated; regenerated at each implementation).
- The test file stays separate (the Issue's lower-risk default), so `tools/test_taxonomy_baseline.txt` needs no change.
- `ctx: Any` is carried over unchanged; the typing Plan (startuprev010) then edits the merged class in `scripts/agent/startup.py`.
- Overlap judgment (Step 8b): sequencing dependency with the startuprev002 Plan and compatible overlaps with the startuprev001, startuprev010 and startuprev011 Plans on `scripts/agent/startup.py` and `tests/agent/test_startup.py`; they edit imports, call sites or other regions; the order is declared in Scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the removed baseline row of `tools/check_docstrings_baseline.txt` is the only checker row naming the deleted module | The full gate run happens in implementation | Run `uv run python tools/run_validation_gates.py` after the deletion and remove any further row it names | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Modify | Medium: startup orchestrator | 2 | High (99% single author) | not applicable (rsynced) |
| `scripts/agent/startup_prompt_setup.py` | Delete | Low: one importer | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/prompt_source.py` | Modify | Low: docstring only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_prompt_setup.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Delete | Low | 6 | High (100% single author) | not applicable (not rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 30 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated manifest | N/A | N/A | not applicable (not rsynced) |

## Design
**Dependency graph** (Step 3): `rg "startup_prompt_setup|PromptSetup"` over `scripts/` and `tests/` lists `scripts/agent/startup.py:23,70`, `scripts/agent/prompt_source.py:6` (docstring), `tests/agent/test_startup_prompt_setup.py` and a historical comment in `tests/agent/test_startup.py:573`. **Architecture**: `agent.prompt_source` becomes a direct import of `agent.startup`; `agent.prompt_source` does not import `agent.startup` (imports stdlib and the shared resolver only, per its docstring), so no cycle appears. **Alternatives**: fold the test file into `tests/agent/test_startup.py` (rejected: renames nodes and touches a taxonomy-baselined 800-line file); keep the module (rejected, Issue goal). **Consumer scan**: a symbol relocation; the consumers are the rows above. **Predictable fallout**: module size `scripts/agent/startup.py` 9,666 B plus about 1,000 B, no gate; docstring baseline row removed; generated reference regenerated; no pinned count, inventory or skill text.

## Implementation steps
1. **Phase 1: Move the class**
   - [ ] Add `PromptSetup` to `startup.py` and drop the module import (`REQ-001`; `scripts/agent/startup.py`)
   - [ ] Delete the module (`REQ-001`, `REQ-002`; `scripts/agent/startup_prompt_setup.py`)
   - [ ] Update the docstring reference (`REQ-002`; `scripts/agent/prompt_source.py`)
2. **Phase 2: Repoint the test**
   - [ ] Import from `agent.startup` and fix the module docstring (`REQ-003`; `tests/agent/test_startup_prompt_setup.py`)
3. **Phase 3: Baseline and reference**
   - [ ] Remove the stale docstring-baseline row (`REQ-004`; `tools/check_docstrings_baseline.txt`)
   - [ ] Regenerate the reference table (`REQ-004`; `docs/23_agent/agent_13_reference-api-generated.md`)
   - [ ] Regenerate the agent API manifest: the PromptSetup entry moves from `scripts/agent/startup_prompt_setup.py` to `scripts/agent/startup.py`; it is the source of the generated reference table (REQ-004; `registry/manifests/agent_api.yaml`) — amendment 2026-12-14
4. **Phase 4: Validation and deployment hand-off**
   - [ ] Run the validation commands; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-004`)

### Release units
**Unit**: merge | **Phases**: 1, 2 | **Reason**: deleting the module breaks the test import until the test is repointed, so phases 1 and 2 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup.py`, `scripts/agent/prompt_source.py` | Static | `uv run ruff check scripts/agent && uv run mypy --no-namespace-packages && lint-imports` | No findings |
| `tests/agent/test_startup_prompt_setup.py` | Unit | `uv run pytest tests/agent/test_startup_prompt_setup.py tests/agent/test_startup.py tests/agent/test_startup_rollback.py` | 3 + existing tests pass |
| Docs and baselines | Static | `uv run python tools/run_validation_gates.py` | All gates pass; reference regenerated |
| Reference scan | Static | `rg "startup_prompt_setup" scripts tests tools docs` | Only the allowed mentions of AC-2 |

## Risks
- **Risk**: A hidden importer of `agent.startup_prompt_setup` (dynamic import) breaks → **Mitigation**: The scan covers `scripts/`, `tests/`, `tools/`, `docs/`; the full suite runs in phase 4
- **Risk**: Merging adds an import of `agent.prompt_source` to `startup.py` and raises a cycle → **Mitigation**: `agent.prompt_source` imports stdlib and shared only; `lint-imports` and the suite confirm
- **Risk**: The generated reference and baseline row are forgotten → **Mitigation**: They are target rows and the docs gate fails without them

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move `PromptSetup` into `scripts/agent/startup.py`, delete the module, fix the docstring | Completed | — | 20261215-135505 | REQ-001, REQ-002 |
| 2 | Repoint `tests/agent/test_startup_prompt_setup.py` | Completed | — | 20261215-135505 | REQ-003 |
| 3 | Remove the baseline row and regenerate the reference | Completed | — | 20261215-135505 | REQ-004 |
| 4 | Validate and hand off deploy | Completed | — | — | REQ-001..004 validation per procedure: targeted pytest 228 passed, ruff, mypy 731 files, import-linter 10 kept, bandit 0, gates pass; full filtered suite 19,731 passed 1 skipped, one clock-bound flaky first occurrence recorded in procedure 01 Notes only. Deploy handoff: no deploy executed in the memo3 cycle; the scripts/ change is committed for the next deploy sync. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-192011_01_scripts_agent_startup.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261214-192011_02_scripts_agent_startup_prompt_setup.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261214-192011_03_scripts_agent_prompt_source.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-192011_04_tests_agent_test_startup_prompt_setup.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-192011_05_tools_check_docstrings_baseline.txt.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-192011_06_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-192011_07_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174918
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/startup.py`, `scripts/agent/startup_prompt_setup.py`, `scripts/agent/prompt_source.py`, `tests/agent/test_startup_prompt_setup.py`, `tools/check_docstrings_baseline.txt`, `docs/23_agent/agent_13_reference-api-generated.md`, `registry/manifests/agent_api.yaml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` rows 1, 3 | `scripts/agent/startup.py` | 1 | AC-1 | `tests/agent/test_startup_prompt_setup.py`, `tests/agent/test_startup.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` rows 1, 3 | `scripts/agent/startup_prompt_setup.py` | 1 | AC-1, AC-2 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` row 4, `Acceptance Criteria` row 1 | `scripts/agent/startup_prompt_setup.py` | 1 | AC-1, AC-2 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` row 4, `Acceptance Criteria` row 1 | `scripts/agent/prompt_source.py` | 1 | AC-2 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 3, `Acceptance Criteria` row 2 | `tests/agent/test_startup_prompt_setup.py` | 2 | AC-3 | N/A | Explicit in issue |
| REQ-004 | Issue `Documentation Impact`; Step 2 found the stale baseline row | `tools/check_docstrings_baseline.txt` | 3 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Issue `Documentation Impact`; Step 2 found the stale baseline row | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-004 | Amendment 2026-12-14: generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists PromptSetup under the deleted module | registry/manifests/agent_api.yaml | Phase 3 | AC-4 | N/A: generated manifest, checked by generate_reference_table.py --check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-192011 -->

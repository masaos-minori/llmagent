## Goal
- Delete the unused `ErrorInjectionService` module, whose docstring falsely claims a production caller.

## Priority
Low

## Scope
- **In-Scope**: Delete the module and its unit test, rename the chaos section header, remove the two baseline entries, regenerate the reference, and add a dated note to ADR-019.
- **Out-of-Scope**: Other ADR-019 candidates and dead-code flags, and the diagnostic writing in the turn runner.
- **Dependencies**: N/A: none

## Background
ADR-019 lists the module as a dead-code review case with zero production importers, not a merge candidate. Verification confirmed that only its own unit test imports it.

## Problem
No module under `scripts/` imports it, while its docstring says `llm_turn_runner.py` calls it.

## Reason for Change
The false production claim has already misled an earlier plan into treating it as live.

## Implementation Intent
Delete the module and its test, then update the files that name them.

## Requirements
- `REQ-001`: The module and its unit test no longer exist.
- `REQ-002`: No script, test, tool baseline, or registry file names the module or the class.
- `REQ-003`: The generated reference and manifest are regenerated.
- `REQ-004`: ADR-019 records that this dead-code flag was resolved by deletion, without changing the decision.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/error_injection_service.py` | Delete the module file. | It has no production importer. | `REQ-001` / `AC-1` | `scripts/agent/error_injection_service.py` `class ErrorInjectionService`; `rg` finds no importer under `scripts/`, `tools/`, `deploy/` (checked in Step 2) | `tests/agent/test_error_injection_service.py` | Verified |
| `tests/agent/test_error_injection_service.py` | Delete the unit test file. | It tests only the deleted class. | `REQ-001` / `AC-1` | `tests/agent/test_error_injection_service.py` `from agent.error_injection_service import ErrorInjectionService` (checked in Step 2) | itself | Verified |
| `tests/integration/test_robustness_chaos.py` | Modify the section 3B header comment so it names transport error injection, not the class. | The section does not use the class. | `REQ-002` / `AC-2` | `tests/integration/test_robustness_chaos.py` `# 3B. ErrorInjectionService Chaos` (checked in Step 2) | itself | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify the baseline by removing the row of the deleted test. | The row would name a missing file. | `REQ-002` / `AC-2` | `tools/test_taxonomy_baseline.txt` `tests/agent/test_error_injection_service.py` (checked in Step 3) | N/A: baseline | Verified |
| `tools/check_docstrings_baseline.txt` | Modify the baseline by removing the row of the deleted module. | The row would name a missing file. | `REQ-002` / `AC-2` | `tools/check_docstrings_baseline.txt` `agent/error_injection_service.py` (checked in Step 3) | N/A: baseline | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public class is removed. | `REQ-003` / `AC-3` | `registry/manifests/agent_api.yaml` `scripts/agent/error_injection_service.py` (checked in Step 2) | N/A: generated | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify the generated block by regenerating it. | A public class is removed. | `REQ-003` / `AC-3` | `docs/23_agent/agent_13_reference-api-generated.md` `ErrorInjectionService` row (checked in Step 2) | N/A: generated | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify the inventory section by appending a dated re-verification note after the dead-code flags table, naming the module by path. | The inventory would otherwise present a deleted file as an open review case. | `REQ-004` / `AC-4` | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` `\| `agent/error_injection_service.py` \| 0 \| \|` and the existing `Re-verified 2026-12-22 at HEAD` notes (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/llm_turn_runner.py` | `_handle_llm_error` writes the mid-turn diagnostic itself. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The two files are absent, and `mypy` and `lint-imports` pass.
- `AC-2` (`REQ-002`): `rg -w ErrorInjectionService scripts tests tools registry docs` prints nothing and `tools/check_test_taxonomy.py` passes.
- `AC-3` (`REQ-003`): `tools/generate_reference_table.py --manifests --check` passes.
- `AC-4` (`REQ-004`): The ADR note states the deletion, the decision text is unchanged, and `tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`, `REQ-002`: The chaos tests pass; the deleted unit test leaves no other coverage gap because the class has no production path.
- `REQ-003`, `REQ-004`: Reference and ADR gates.

## Documentation Impact
Required: regenerate the API reference (`REQ-003`) and append the ADR-019 note (`REQ-004`).

## Assumptions
- The ADR-019 note decision was adopted under the standing instruction quoted in Design; it is not an individually given approval.
- Deleting a zero-importer module is dead-code removal, not a merge, so ADR-019 requires no per-candidate merge approval.
- Overlaps on the regenerated files with other Plans are compatible; baseline overlaps are compatible because each Plan removes its own row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/error_injection_service.py` | Delete | Low | 0 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_error_injection_service.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_robustness_chaos.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/test_taxonomy_baseline.txt` | Modify | Low | 5 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: a public class is removed and more than three files change.
- **Owner decision** (Issue Documentation Impact: update the ADR-019 inventory note "if the owner wants it"). Adopted under the owner's written instruction: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" This is not an individually given approval.
  - Append a dated re-verification note: **chosen**. The ADR already records later re-verifications this way, the recorded table and decision stay as they were, and readers do not chase a deleted file.
  - Leave the ADR unchanged: rejected. Its inventory would keep an open review case for a file that no longer exists.
  - Edit the table or decision item 3 in place: rejected. It rewrites a dated scan record.
- Consumer scan by `rg` over the tree outside work items: only the target rows.

## Implementation steps
1. **Phase 1: Deletion**
   - [ ] Delete the two files (`REQ-001`; `scripts/agent/error_injection_service.py`, `tests/agent/test_error_injection_service.py`)
2. **Phase 2: References**
   - [ ] Rename the header (`REQ-002`; `tests/integration/test_robustness_chaos.py`)
   - [ ] Remove the baseline rows (`REQ-002`; `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`)
   - [ ] Run `python tools/generate_reference_table.py --manifests` (`REQ-003`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)
   - [ ] Append the note (`REQ-004`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
3. **Phase 3: Verification**
   - [ ] Run the validation plan; check that `deploy.sh` leaves no stale copy of the deleted module (rsync behavior per `skills/deploy/SKILL.md`), and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/error_injection_service.py`)

### Release units
**Unit**: removal | **Phases**: 1, 2 | **Reason**: the baselines and references name the deleted files

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Chaos tests | Integration | `uv run pytest tests/integration/test_robustness_chaos.py` | All pass | 19 passed (with the unit test to be deleted) |
| Gates | Checker | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A string-based reference loads the module at runtime. → **Mitigation**: `rg` over `scripts/`, `tools/`, `deploy/`, and `config/` for the module name found none.
- **Risk**: The deployed copy of the module remains under `/opt/llm`. → **Mitigation**: The deploy hand-off step checks it; nothing imports it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the module and its test | Completed | — | 20261223-121322 |  |
| 2 | Update the header, baselines, and derived files | Completed | — | 20261223-121322 |  |
| 3 | Run validation and deployment check | Completed | — | 20261223-121322 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093840_01_scripts_agent_error_injection_service.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-093840_03_tests_integration_test_robustness_chaos.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093840_04_tools_test_taxonomy_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093840_05_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093840_06_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093840_07_docs_23_agent_agent_13_reference-api-generated.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093840_08_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002437_replref003_dead-error-injection-service.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015524
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/error_injection_service.py`, `tests/agent/test_error_injection_service.py`, `tests/integration/test_robustness_chaos.py`, `tools/test_taxonomy_baseline.txt`, `tools/check_docstrings_baseline.txt`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/error_injection_service.py` | 1, 3 | AC-1 | `tests/agent/test_error_injection_service.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `tests/agent/test_error_injection_service.py` | 1 | AC-1 | `tests/agent/test_error_injection_service.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/integration/test_robustness_chaos.py` | 2 | AC-2 | `tests/integration/test_robustness_chaos.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tools/test_taxonomy_baseline.txt` | 2 | AC-2 | rg, taxonomy check | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tools/check_docstrings_baseline.txt` | 2 | AC-2 | rg, taxonomy check | Explicit in issue |
| REQ-003 | Issue Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-3 | reference check | Explicit in issue |
| REQ-003 | Issue Required Changes | `docs/23_agent/agent_13_reference-api-generated.md` | 2 | AC-3 | reference check | Explicit in issue |
| REQ-004 | Issue Documentation Impact | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-4 | ADR gates | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093840 -->

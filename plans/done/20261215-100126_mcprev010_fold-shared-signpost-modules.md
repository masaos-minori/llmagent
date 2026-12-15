## Goal
- Fold the code-free `scripts/agent/shared/enums.py` pointer docstring into the `scripts/agent/shared/__init__.py` package docstring, delete the stub, and remove its `tools/check_docstrings_baseline.txt` line; `scripts/agent/shared/exceptions.py` stays because it now defines `StartupInterrupted`.

## Priority
Low

## Scope
- **In-Scope**: move the enum canonical-source pointers into the package docstring, delete `scripts/agent/shared/enums.py`, and remove its one baseline line.
- **Out-of-Scope**: `scripts/agent/shared/exceptions.py` (no longer a stub), the real-declaration sub-2KB modules the Issue rejects, `.importlinter` enforcement of the `agent/shared/` import rules, the memory vocabulary deletion, and any change of the package's `Import rules` block or first docstring line.
- **Dependencies**: Sequencing-only: the Issue for the unused memory vocabulary (`memrev010`) deletes `ExtractionDecision` and `RetrievalMode`, which the pointer text names, and expects to edit the pointer where it lives; if this Plan lands first, that edit targets the `scripts/agent/shared/__init__.py` docstring instead. The memory module-merge Issue (`memrev009`) refers to the same pointers. No blocking dependency.

## Background
`scripts/agent/shared/enums.py` (192 B) holds only the docstring `No public enums. Canonical sources: ExtractionDecision, RetrievalMode -> agent.memory.enums; RiskLevel, ApprovalDecisionType -> agent.tool_enums`. `scripts/agent/shared/__init__.py` (266 B) carries the package's purpose and `Import rules`. The baseline `tools/check_docstrings_baseline.txt:69` grandfathers the stub as `missing separator`.

## Problem
A file whose entire content is a pointer occupies a naming-convention slot and a baseline line. Verification against the tree found one correction that narrows the Issue: the Issue treats both stubs as code-free, but `scripts/agent/shared/exceptions.py` is no longer a stub. The Plan that moved `StartupInterrupted` there has landed (its Issue and Plan are archived), the module now defines `class StartupInterrupted(BaseException)`, nine modules and tests import it, and `registry/manifests/agent_api.yaml:1781` lists it. The Issue's own rule applies: keep `exceptions.py`, fold only `enums.py`. Consequences: its claim that "nothing imports either module" is true only of `enums.py`, and the baseline shrinks by one line (`:69`), not two (`:70` stays because `exceptions.py` remains and still lacks the separator).

## Reason for Change
Removes the only code-free module in the package and keeps the canonical-home signpost where a reader of `agent.shared` opens it.

## Implementation Intent
Add the two enum pointers to the existing `__init__.py` docstring below the first paragraph, leaving the first line, the `Import rules` block, and the style (no em-dash separator) unchanged so the `__init__.py` baseline entry at `:68` stays accurate. Delete `enums.py` and baseline line `:69` in the same change.

## Requirements
- `REQ-001`: `scripts/agent/shared/__init__.py`'s docstring carries both enum pointers (`ExtractionDecision, RetrievalMode -> agent.memory.enums`; `RiskLevel, ApprovalDecisionType -> agent.tool_enums`) in a `Canonical sources` block, with the first line and the `Import rules` block unchanged.
- `REQ-002`: Delete `scripts/agent/shared/enums.py`; `rg -n "No public" scripts` returns no match.
- `REQ-003`: Remove exactly the line `agent/shared/enums.py	missing separator` from `tools/check_docstrings_baseline.txt`; keep the `exceptions.py` and `__init__.py` lines.
- `REQ-004`: No behavior change, import rewiring, `__all__`, or re-export: the change is a docstring move plus one file deletion.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/__init__.py` | Modify | Add the enum canonical-source pointers to the module docstring | REQ-001, REQ-004; AC-1, AC-4 | `scripts/agent/shared/__init__.py:1-8` holds the purpose line and the `Import rules` block; `tools/check_docstrings_baseline.txt:68` lists it as `missing separator` (checked in Step 3) | `tests/agent/test_retry_helper.py` | Verified |
| `scripts/agent/shared/enums.py` | Delete | Delete the docstring-only module | REQ-002, REQ-004; AC-2 | `scripts/agent/shared/enums.py` is 192 B of docstring only; a repository search for `agent.shared.enums` and `agent/shared/enums` over scripts, tests, docs, tools, and registry returns only the baseline line and issue or plan text (checked in Step 2) | N/A: no test imports it | Verified |
| `tools/check_docstrings_baseline.txt` | Modify | Remove the `agent/shared/enums.py` line | REQ-003; AC-3 | `tools/check_docstrings_baseline.txt:69` is the line; `tools/check_docstrings.py` fails on a stale entry (checked in Step 3) | `tests/tools/test_check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/exceptions.py` | Now defines `StartupInterrupted` with nine importers; it is the reason this Plan does not delete it | REQ-003 |
| `scripts/agent/memory/enums.py` | Home of `ExtractionDecision` and `RetrievalMode` named by the pointer | REQ-001 |
| `scripts/agent/tool_enums.py` | Home of `RiskLevel` and `ApprovalDecisionType` named by the pointer | REQ-001 |
| `tools/check_docstrings.py` | Defines the stale-baseline rule the baseline edit must satisfy | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "Canonical sources" scripts/agent/shared/__init__.py` matches, both pointer lines are present, and the first docstring line and the `Import rules` block are unchanged (REQ-001).
- AC-2: `scripts/agent/shared/enums.py` does not exist, `rg -n "No public" scripts` returns no match, and `scripts/agent/shared/exceptions.py` still exists (REQ-002).
- AC-3: `git diff tools/check_docstrings_baseline.txt` shows only the removal of `agent/shared/enums.py`, and `uv run python tools/check_docstrings.py` reports OK (REQ-003).
- AC-4: `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.shared.exceptions, agent.shared.retry_helper, agent.services.mcp_status, agent.tool_approval"` succeeds, `uv run pytest tests/agent` passes, `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept / 0 broken, and `uv run python tools/generate_reference_table.py --check` shows no drift (REQ-004).

## Tests
- No test targets the deleted stub; the proof is the gate sequence: run `uv run python tools/check_docstrings.py` after deleting the file and before editing the baseline to confirm it reports the stale entry, then after the edit expect OK (REQ-003).
- `uv run pytest tests/tools/test_check_docstrings.py tests/agent` pass unchanged, and the import sanity command of AC-4 succeeds (REQ-002, REQ-004).

## Documentation Impact
N/A: `rg -n "agent/shared/enums|agent\.shared\.enums" docs` returns no match; the generated subpackage index lists only real symbols (`scripts/agent/shared/exceptions.py`, `health_models.py`, `models.py`, `retry_helper.py`) and is unchanged. `uv run python tools/generate_reference_table.py --check` confirms no drift (REQ-002).

## Assumptions
- The docstring's first line keeps its current form, which the `missing separator` rule rejects, so the `__init__.py` baseline entry at `:68` stays valid and only the `enums.py` entry becomes stale.
- `exceptions.py` is kept deliberately: it contains code, has importers, and is a manifest entry, so the Issue's own conditional ("delete only if it still contains no code") selects keeping it.
- The pointer text keeps naming `ExtractionDecision` and `RetrievalMode` as the Issue requires; the separate Issue that deletes them rewrites the pointer afterwards, in `scripts/agent/shared/__init__.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants the canonical-source pointers kept at all | No document says why the stub existed beyond a previous review | Plan relocates rather than drops, as the Issue's Constraints require; stop and report if the maintainer objects | False |
| UNK-02 | Whether `agent/shared/enums.py` is reserved for a future cross-subsystem enum | No document or manifest says so | Plan assumes it is not; reversible by recreating the file | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/__init__.py` | Modify | Low | 0 | Low (67% top author) | not applicable (rsynced) |
| `scripts/agent/shared/enums.py` | Delete | Delete the docstring-only module | REQ-002, REQ-004; AC-2 | `scripts/agent/shared/enums.py` is 192 B of docstring only; a repository search for `agent.shared.enums` and `agent/shared/enums` over scripts, tests, docs, tools, and registry returns only the baseline line and issue or plan text (checked in Step 2) | N/A: no test imports it | Verified |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 6 | High (100% single author) | not applicable (not rsynced) |

## Design
Path A (3 files, no public interface, no schema change). Evidence from Step 3: the only references to `agent/shared/enums` are the baseline line and issue/plan text; no importer exists; `scripts/agent/shared/__init__.py` imports nothing and gains no import.

Deployment note for the deletion: `rules/skill-runtime.md` lists a deleted source file as a `deploy.sh` concern only if the deploy tool does not propagate deletions; the deploy step below records that check as a hand-off to the user.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): the docstring-only target has no executable code, so `radon cc`, `vulture`, and `bandit` have nothing to measure for `enums.py`; `uv run python tools/check_docstrings.py` reports OK with 258 grandfathered entries. diff-cover: no changed executable line; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Fold the pointers**
   - [ ] Add the `Canonical sources` block to the `scripts/agent/shared/__init__.py` docstring without touching its first line or `Import rules` (REQ-001, REQ-004; `scripts/agent/shared/__init__.py`)
2. **Phase 2: Delete the stub and its baseline line**
   - [ ] Delete `scripts/agent/shared/enums.py`, run `tools/check_docstrings.py` to see the stale entry, then remove the `agent/shared/enums.py` baseline line and re-run to OK (REQ-002, REQ-003, REQ-004; `scripts/agent/shared/enums.py`, `tools/check_docstrings_baseline.txt`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan and the import sanity command; the source change is rsynced by `deploy.sh`, so confirm whether the deploy tool removes the deleted file from `/opt/llm/`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
**Unit**: stub deletion and baseline | **Phases**: 2 | **Reason**: N/A: the file deletion and its baseline line sit in one phase because `tools/check_docstrings.py` fails on a stale entry; phase 1 passes alone and phase 2 is a single commit step.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_docstrings_baseline.txt` | Gate | `uv run python tools/check_docstrings.py` (stale failure after the deletion, OK after the baseline edit) | OK; 257 grandfathered entries |
| `scripts/agent/` | Import sanity and suite | `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.shared.exceptions, agent.shared.retry_helper, agent.tool_approval"`; `uv run pytest tests/agent tests/tools/test_check_docstrings.py` | Import succeeds; pass |
| `scripts/agent/shared/` | Contract and size | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |
| `tools/` | Aggregate gates | `uv run python tools/run_validation_gates.py` | All applicable gates pass |

## Risks
- **Risk**: a partial change (file deleted, baseline line kept) fails the stale-entry rule → **Mitigation**: both land in Phase 2 and the gate is run before and after.
- **Risk**: the pointer names symbols that the memory vocabulary Issue deletes → **Mitigation**: recorded in Dependencies and Assumptions; whichever lands second updates the docstring.
- **Risk**: the deployed tree keeps the deleted file → **Mitigation**: nothing imports it, so a leftover file is inert; the deploy hand-off asks the user to check the deploy tool's deletion handling.
- **Risk**: editing the `__init__.py` docstring accidentally satisfies the separator rule and stales its baseline entry → **Mitigation**: the first line is left untouched; the gate would report it and the entry would then be removed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: fold the enum pointers into the package docstring (row 1) | Completed | — | 20261215-220832 |  |
| 2 | Phase 2: delete the stub and its baseline line (rows 2-3) | Completed | — | 20261215-220832 | gate run before and after the baseline edit |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | 20261215-220832 | Verification Pass. Resolved the hand-off check: deploy.sh rsyncs scripts/ with -av --delete (deploy/deploy.sh:76), so the deleted enums.py is removed from /opt/llm/ on deploy. Deploy remains the user's decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-102040_01_scripts_agent_shared___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-102040_02_scripts_agent_shared_enums.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-102040_03_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-100126
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/shared/__init__.py`, `scripts/agent/shared/enums.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `enums.py:3-5`, `__init__.py:1-8` | `scripts/agent/shared/__init__.py` | 1 | AC-1, AC-4 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/shared/__init__.py` | 1 | AC-1, AC-4 | `tests/agent/test_retry_helper.py` | Explicit in issue |
| REQ-002 | Issue Implementation Intent; Step 2: no importer of `agent.shared.enums` exists | `scripts/agent/shared/enums.py` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/shared/enums.py` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Issue Required Changes; Step 2 found `exceptions.py` is no longer a stub | `tools/check_docstrings_baseline.txt` | 2 | AC-3 | `tests/tools/test_check_docstrings.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-102040 -->

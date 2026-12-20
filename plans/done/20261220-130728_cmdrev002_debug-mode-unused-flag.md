# Resolve the debug-mode flag that no pipeline step reads

## Goal
- Decide the `debug_mode` flag that no pipeline step reads: record the decision, execute the recommended keep-as-display-only branch, align the command documentation and the code comment with what the flag actually does, and leave the existing test pins unchanged because they already match the kept behavior.

## Priority
Medium

## Scope
- **In-Scope**: the toggle branch comment in `scripts/agent/commands/cmd_debug.py`, the `/debug` row in `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`, and the decision record for the flag's purpose.
- **Out-of-Scope**: making a pipeline step read the flag, which the Issue lists as the functional branch and which requires a consumer decision outside this work; removal of the flag, which is the alternative branch recorded pending owner confirmation; the `/stats` display itself, whose documentation row is already accurate; `ADR-019` merges in the commands package (`commands/models.py` remains a gated candidate per candidate); the placeholder reason rows removed by the preceding Plan in this batch.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the commands package merge policy; this Plan requests none and records that no candidate status changes. Within this Plan the decision record lands before the comment and documentation changes; the two file rows land in one commit because the comment and the documentation row state the same post-change purpose.

## Background
- `scripts/agent/context.py:111` declares `debug_mode: bool = False` on the conversation state (checked in Step 2).
- `scripts/agent/commands/cmd_debug.py:69-77` is the only writer: the no-subcommand branch flips the flag and prints ON or OFF; the branch comment at `:69` says the form toggles "RAG pipeline step debug output" (checked in Step 2). The Issue cited the comment at `:68`; at HEAD the comment is at `:69`, a citation drift reported here, not changed.
- The only consumers in `scripts/` are `scripts/agent/commands/cmd_config_stats.py:97`, which copies the flag into `StatsViewModel` (`scripts/agent/commands/models.py:38`), and `:143`, which prints it; no pipeline, retrieval, or workflow code reads the flag, confirmed by the consumer scan (checked in Step 2/3).
- `scripts/agent/commands/models.py` is 1046 B, fan-in 1 (`agent.commands.cmd_config_stats`), fan-out 0, `leaf under the Import Layer contract` (checked in Step 3). Under `ADR-019` it is an approved in-scope merge candidate gated per candidate (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231`); the keep branch does not touch the module, so its candidate status does not change. The Issue's note that removal would make the field the only consumer-shaped remnant is recorded in the Design section. The ADR file changed after the recorded revision by an unrelated `agent/memory/retrieval_helpers` re-verification row, which does not affect this row or this Plan's claim (re-verified 2026-12-20).
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` states that `/debug` "Toggles debug mode, which controls RAG pipeline step output" (checked in Step 2). This is the row the Issue identifies as inaccurate: no pipeline step reads the flag.
- The Issue's other documentation citations do not match HEAD: `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-workflow-stats.md` does not exist, the `/stats` row is in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:108` and already describes the flag as displayed state only, so that row needs no change; `docs/24_development/development_04_safety-and-governance_governance-mcp-approval-policy.md` and `docs/26_testing/` do not exist at HEAD. These are citation drift reported as observations, not changed (checked in Step 2).
- Test pins verified at HEAD in `tests/agent/commands/test_cmd_debug.py`: `:61-66` asserts an unknown subcommand does not toggle the flag, `:86-90` asserts the no-subcommand form toggles ON, `:92-97` asserts the second form toggles OFF (re-verified 2026-12-20; the Issue cited the assertion lines `:66,90,97`, which match HEAD, and this Plan's ranges were corrected to the whole test bodies). Pins in `tests/agent/commands/test_agent_cmd_context.py:36`, `tests/agent/commands/test_agent_cmd_config.py:49`, `tests/agent/commands/test_cmd_config_char.py:64`, `tests/agent/commands/test_agent_rag.py:22` set the flag to `False` as fixture initialization; they read no behavior beyond initialization and stay green under either branch (checked in Step 2, re-verified 2026-12-20).
- Graph at HEAD `7a1e0d968` (`tools/scan_import_graph.py`): `agent.commands.cmd_debug` fan-in 1, fan-out 2; `agent.commands.models` fan-in 1, fan-out 0; `agent.commands.cmd_config_stats` fan-in 1, fan-out 7; no cycle touches the three command modules (checked in Step 3, re-verified 2026-12-20 at HEAD `a333cd4d7` with the same counts).
- Consumer scan (`tools/scan_change_consumers.py --seed debug_mode`): 6 production candidates, all the writer, the two display reads, and the two declarations; 8 test candidates, all pins or fixture initialization; no other consumer (checked in Step 3).

## Problem
The documentation states the flag controls RAG pipeline step output, but no pipeline, retrieval, or workflow code reads it: the flag's only effect is the ON/OFF report at toggle time and its own display in `/stats`. The code comment repeats the documentation's claim, so an operator who toggles the flag expects pipeline behavior to change and nothing changes. Three descriptions disagree: the command documentation claims control, the code comment repeats the control claim, and the behavior is display-only.

## Reason for Change
The flag has exactly one consumer shape: display. It cannot stay described as a control input because no code path reads it as one. The disagreement is the finding; one description must change, and the choice needs an owner decision because the alternative branches (make it functional, or remove it) change observable behavior or test pins.

## Implementation Intent
Record the decision first, then act on the recommended branch: keep the flag as display-only state. Rewrite the `/debug` documentation row to state that the flag is reported at toggle time and displayed by `/stats` and that no pipeline step reads it, and rewrite the `scripts/agent/commands/cmd_debug.py:69` comment to the same fact. Do not change any test: the existing pins assert toggle and non-toggle behavior, which is exactly what the kept display-only flag does, and the Issue states that under the keep branch only wording changes. No functional consumer is introduced by this Plan. The removal alternative is recorded pending owner confirmation; it would require rewriting three toggle pins, four fixture lines, two field declarations, the display field, and the command documentation rows, so it is deferred rather than executed here.

## Requirements
- `REQ-001`: the decision on the flag is recorded before any file change; the recorded decision is keep-as-display-only, the recommended branch, because the flag's only consumer is the display path and no pipeline step reads it.
- `REQ-002`: `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` states what the flag does today: the no-subcommand form toggles it and reports ON or OFF, the flag is display-only state read by no pipeline step, and `/stats` displays it.
- `REQ-003`: `scripts/agent/commands/cmd_debug.py:69` comment states the same fact: the branch toggles the flag as display-only state; no functional claim remains in the comment.
- `REQ-004`: no test changes under the keep branch: the toggle pins (`tests/agent/commands/test_cmd_debug.py:61-66,86-90,92-97`), the fixture initialization lines, and the display-path tests stay green unchanged; no test asserts pipeline consumption, so no pin contradicts the decision.
- `REQ-005`: the decision record and the two wording rows land in one commit; the documentation row and the code comment state the same purpose.
- `REQ-006`: `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_cmd_config_char.py`, the commands-domain documentation consistency check, and the documentation gates pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Rewrite the `/debug` row (`:40`) to display-only behavior: toggle plus report, no pipeline step reads the flag, displayed by `/stats`. | `REQ-002` | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` the control claim (checked in Step 2). | commands-domain check | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify | Rewrite the `:69` toggle-branch comment to the display-only fact; no behavior change. | `REQ-003` | `scripts/agent/commands/cmd_debug.py:69-77` the comment and the toggle branch (checked in Step 2). | `tests/agent/commands/test_cmd_debug.py` (unchanged) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | Flag declaration (`:111`), read only; unchanged under the keep branch. | `REQ-001` |
| `scripts/agent/commands/models.py` | `StatsViewModel.debug_mode` (`:38`), the display field, read only; 1046 B leaf, `ADR-019` gated candidate, no status change. | `REQ-001` |
| `scripts/agent/commands/cmd_config_stats.py` | Display consumers (`:97`, `:143`), read only; the only functional consumers of the flag. | `REQ-001` |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | `/stats` row (`:108`), read only; already display-only in form, no change needed; confirms the Issue's stats-document citation drift. | `REQ-002` |
| `tests/agent/commands/test_cmd_debug.py` | Pins (`:61-66,86-90,92-97`), read only; must stay green unchanged per `REQ-004`. | `REQ-004` |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Commands package merge policy; no merge proposed, no candidate status change. | Constraints |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the decision recorded in this Plan's Design section is keep-as-display-only, and no functional consumer is introduced by this Plan.
- `AC-2` (`REQ-002`): the `/debug` documentation row states display-only behavior with no control claim; the `/stats` documentation row is unchanged because it already matches.
- `AC-3` (`REQ-003`): the `cmd_debug.py` comment states the display-only fact; the toggle behavior itself is unchanged.
- `AC-4` (`REQ-004`): all existing pins pass unchanged with no test file edited.
- `AC-5` (`REQ-005`): the documentation row and the comment state the same purpose in one commit.
- `AC-6` (`REQ-006`): `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_cmd_config_char.py`, the commands-domain documentation consistency check, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `T-1` (`REQ-004`): `tests/agent/commands/test_cmd_debug.py` re-run unchanged; the toggle pins and the non-toggle assertion pass with the kept flag.
- `T-2` (`REQ-006`): `uv run pytest tests/agent/commands/test_cmd_config_char.py` green; the display path is unchanged.
- `T-3` (`REQ-006`): commands-domain documentation consistency check and documentation gates for the changed row; no consumer of the flag outside the display path, confirmed by the consumer scan, so no other test changes.

## Documentation Impact
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` is a target row: it states the post-change behavior at behavior level, display-only, and the control claim is removed. The Responsibility Boundary row (`:54`) already names only the flag and log verbosity and stays accurate. No implementation-reference duplication and no historical note. The Issue's drifted documentation citations (`agent_07_08_...` stats file, `docs/24_development/...`, `docs/26_testing/`) are reported to the owner as observations; no file is edited for them because they do not exist at HEAD.

## Assumptions
- The decision record lands in this Plan's Design section before the file changes, per `REQ-001`; the Plan is the record the Issue requires, and the commit carries it.
- Keep is chosen over removal because the existing test pins already describe exactly the kept display behavior, so alignment needs no test rewrite, while removal is an observable command change requiring three pin rewrites, four fixture lines, two field removals, the display field, and the documentation rows; and the Issue itself permits the flag to stay as display-only state.
- The fixture initialization lines in the four test modules stay as-is: they initialize the flag for display-path tests and remain valid under the kept flag.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the flag should be made functional through a pipeline-step consumer or removed instead of kept as display-only state. | No repository record states an intended pipeline consumer; the consumer scan finds only display reads, and introducing a functional consumer is outside this work. | Recommended option recorded in Design: keep as display-only, align wording. The functional and removal branches remain open pending owner confirmation; the removal branch requires a separate Plan because it rewrites pins and field declarations. | False |
| UNK-02 | Whether the Issue's `docs/24_development/...` governance claim and `docs/26_testing/...` test documentation claims exist at HEAD. | None missing: verified at HEAD, neither path exists; the stats claim the Issue cites is in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:108` and already display-only in form. | Answered by evidence: citation drift reported as observations for a possible separate finding; no file changed. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Low: documentation row, no behavior change | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low: comment only, behavior unchanged | 5 | High (94% single author) | not applicable (rsynced) |

Module size notes:
- scripts/agent/commands/cmd_debug.py: 3608 B, headroom 29160 B

## Design
- Path B classification: decision-dependent classification trigger — the decision on the flag's purpose determines whether test pins must be rewritten; the recorded keep branch requires no pin rewrite, so the executed surface is two wording rows.
- Architecture analysis: no new module, no new import edge, no layer contract change; `uv run lint-imports` stays at 10 kept, 0 broken; the display path (`cmd_config_stats.py` reads `models.py`) is unchanged.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`, re-verified 2026-12-20 at HEAD `a333cd4d7`): `agent.commands.cmd_debug` fan-in 1, fan-out 2; `agent.commands.models` fan-in 1, fan-out 0, leaf, 1046 B, an `ADR-019` approved in-scope merge candidate gated per candidate; `agent.commands.cmd_config_stats` fan-in 1, fan-out 7; no cycle touches the command modules; the change adds no edge and removes none, so no module's candidate status changes, and `models.py` stays gated pending its own owner decision.
- Consumer scan (`tools/scan_change_consumers.py --seed debug_mode`, re-run 2026-12-20): 6 production candidates — the writer (`scripts/agent/commands/cmd_debug.py:71-72`), the two display reads (`scripts/agent/commands/cmd_config_stats.py:97,143`), the two declarations (`scripts/agent/context.py:111`, `scripts/agent/commands/models.py:38`); 8 test candidates, all pins or fixture initialization. If the alternative removal branch were executed instead, `scripts/agent/context.py:111`, `scripts/agent/commands/models.py:38`, `scripts/agent/commands/cmd_config_stats.py:97,143`, the toggle branch, and the documentation rows plus three pins and four fixture lines are the consumers that would need to change; recorded here per the workflow edge, not executed.
- Predictable fallout check: module size — `cmd_debug.py` 3608 B unchanged in meaning, no `ADR-019` baseline row change, `models.py` untouched; skill size — no covered instruction file changes; pinned counts — no test pins the flag's existence as a count; the pins assert toggle behavior that stays; the ADR-file-count pins are unaffected (no ADR file touched, no new file); tool inventory — no tool added or removed; generated blocks — no generated text quotes the `/debug` row outside the target documentation file; documentation consistency — commands-domain check re-run after the row rewrite; the stats-domain row already matches the decision, so no second finding appears.
- Design decision (`REQ-001`, `UNK-01`, alternatives): keep-as-display-only was chosen over the functional branch because no pipeline consumer exists and defining one is outside this work, and over removal because (1) the existing pins already assert exactly the kept behavior, so alignment costs no test rewrite, (2) removal deletes a pinned core command form (the no-subcommand toggle) and its documentation group, an observable behavior change with a wider blast radius, and (3) the display path is the flag's only honest purpose today. The alternatives remain open for the owner: functional (requires a consumer decision), removal (requires a separate Plan that rewrites pins and fields).

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the keep-as-display-only decision (`REQ-001`; decision recorded in this Plan's Design section), no file change.
2. **Phase 2: Core change**
   - [ ] Rewrite the `/debug` documentation row to display-only behavior (`REQ-002`; `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`).
   - [ ] Rewrite the toggle-branch comment to the display-only fact (`REQ-003`; `scripts/agent/commands/cmd_debug.py`).
3. **Phase 3: Test alignment**
   - [ ] No test change under the keep branch (`REQ-004`); confirm the pins pass unchanged.
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_cmd_config_char.py`, the commands-domain `uv run python tools/check_docs_consistency.py`, and `uv run python tools/run_validation_gates.py` (`REQ-005`, `REQ-006`, `AC-6`; the two target rows land in one commit with the decision record).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/commands/cmd_debug.py` comment change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-6`; `scripts/agent/commands/cmd_debug.py`).

### Release units
**Unit**: decision and the two wording rows | **Phases**: 1, 2, 3 | **Reason**: the documentation row and the code comment state the same post-change purpose; landing one without the other would leave two descriptions agreeing while the third still claims control, so both rows land in one commit. Tests are not edited, so they ride the same commit as verification only.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/cmd_debug.py` | Unit, toggle branch behavior unchanged | `uv run pytest tests/agent/commands/test_cmd_debug.py` | Green with no test edit. |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Documentation consistency, commands domain | `uv run python tools/check_docs_consistency.py` | Passes with the rewritten row. |
| `tests/agent/commands` | Display path regression | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Green. |
| `scripts/` | Static checks | `uv run ruff check scripts/agent/commands/cmd_debug.py` | No new findings. |
| `docs/` | Documentation quality gates | `uv run python tools/run_validation_gates.py` | Passes. |

## Risks
- **Risk**: the owner decides the flag must be functional or removed, which reopens the Plan's decision and requires pin rewrites under removal → **Mitigation**: `UNK-01` records the open decision with the recommended branch; the removal branch requires a separate Plan that rewrites the three pins, four fixture lines, two field declarations, and the display rows first, and the functional branch requires a consumer definition outside this work.
- **Risk**: an operator workflow relies on `/debug` changing pipeline behavior, which the documentation currently promises → **Mitigation**: the documentation row is rewritten to the display-only fact in the same commit as the decision; no code behavior changes, so no existing automation breaks, only the false promise is removed.
- **Risk**: a future `ADR-019` merge of `commands/models.py` into `cmd_config_stats.py` proceeds while the flag decision is open → **Mitigation**: `models.py` remains gated per candidate; the decision record states that the flag decision does not authorize any merge, so the merge and this decision stay independent.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the keep-as-display-only decision (`REQ-001`) | Completed | 20261220-214008 | 20261220-214008 | N/A: decision recorded in this Plan's Design section Keep-as-display-only decision recorded in this Plan's Design section (UNK-01 recommended option). |
| 2 | Rewrite the documentation row and the comment (`REQ-002`, `REQ-003`) | Completed | — | 20261220-214008 | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`, `scripts/agent/commands/cmd_debug.py` |
| 3 | Confirm pins pass unchanged (`REQ-004`) | Completed | 20261220-214008 | 20261220-214008 | `tests/agent/commands/test_cmd_debug.py` tests/agent/commands/test_cmd_debug.py pins pass unchanged: 16 passed, no test file edited. |
| 4 | Run tests, consistency check, gates, and deploy hand-off (`REQ-005`, `REQ-006`) | In Progress | 20261220-214008 | — | `scripts/agent/commands/cmd_debug.py` Targeted tests, docs consistency, and gates Pass; deploy hand-off awaits the user's request (Plan Phase 4 approval gate). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-191130_01_docs_23_agent_agent_07_09_cli-and-commands-slash-commands-workflow-debug.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-191130_02_scripts_agent_commands_cmd_debug.py.md | 2,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114227_cmdrev002_debug-mode-unused-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-130728
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`, `scripts/agent/commands/cmd_debug.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions and AI Implementation Instruction; decision recorded before file change, flag's only consumer is the display path (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` control claim (checked in Step 2) | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Phase 2 | AC-2 | T-3 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/commands/cmd_debug.py:69` comment (checked in Step 2) | `scripts/agent/commands/cmd_debug.py` | Phase 2 | AC-3 | T-1 | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; pins `tests/agent/commands/test_cmd_debug.py:61-66,86-90,92-97` stay green unchanged under the keep branch (checked in Step 2) | N/A: verification only, no file row | Phase 3 | AC-4 | T-1 | Confirmed by repository evidence |
| REQ-005 | Constraints; decision and wording rows land in one commit (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-5 | — | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; commands tests, consistency check, gates (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-6 | T-2, T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-191130 -->

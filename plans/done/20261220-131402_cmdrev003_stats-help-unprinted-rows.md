# Make the /stats help text and handler docstring name only rows the command prints

## Goal
- Correct the `/stats` help string and the handler docstring to name only rows the command prints, place the help-to-rows tie as a targeted test in the commands test suite (the recommended branch), and keep every printed row and its formatting unchanged.

## Priority
Medium

## Scope
- **In-Scope**: the `/stats` help string in `scripts/agent/commands/command_defs_list.py`, the `_cmd_stats` docstring in `scripts/agent/commands/cmd_config_stats.py`, and one targeted contract test added to `tests/agent/commands/test_cmd_config_char.py`.
- **Out-of-Scope**: extending GV-023 in `tools/check_docs_consistency.py`, the alternative branch of the open check-placement question; adding any statistics counter, including retrieval or cache counters; changing any printed row or its format; editing `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48`, which is already correct; the debug-mode flag and the `/debug verbose` reason rows tracked by earlier Issues in this batch; any `ADR-019` merge in the commands package (`commands/models.py` remains a gated candidate per candidate).
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the merge policy; this Plan requests none. GV-023 (`tools/check_docs_consistency.py`) must stay green; it covers the subcommand and `ArgSpec` contract, not the help string, so the new tie lives in a test. Within this Plan the decision on the check placement lands before the string changes, and the help string, the docstring, and the test land in one commit because the test asserts the post-change strings.

## Background
- `scripts/agent/commands/command_defs_list.py:51` defines the `/stats` help as "Session statistics (turns, tool calls, RAG hits, error counts)"; `/help` renders this string, so it is operator-visible (checked in Step 2).
- `scripts/agent/commands/cmd_config_stats.py:103` states the handler prints "turns, tool calls, cache hits, latency"; the method is `scripts/agent/commands/cmd_config_stats.py:102-158` and prints session id, turns, tool calls, tool errors, LLM reconnects, heartbeat timeouts, partial completions, parse errors, compression, fallback truncation, memory mode and embed skips, Repository Context aggregate state, input and output tokens, debug mode, a consistency hint, and latency through the latency block at `:154-158`; no row reports RAG hits or cache hits (checked in Step 2, ranges re-verified 2026-12-20; the Plan previously cited `:104-150`, which stopped before the latency block).
- `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` describes `/stats` as session statistics plus the memory embedding state and the Repository Context aggregate state, which matches the implementation; no documentation change is needed (checked in Step 2).
- `scripts/agent/commands/command_defs_list.py:3` declares itself the single source of truth for `_COMMANDS` (the `Owns:` block at `:6-9`), and `scripts/agent/commands/command_defs_list.py:14-16` records that the subcommand and argument contract is checked against the command docs by GV-023; the check does not compare help strings, confirmed against the tool source (checked in Step 2, ranges re-verified 2026-12-20; the Plan previously cited `:3-8` and `:15-18`).
- The statistics model `scripts/agent/commands/models.py:18-40` carries no cache-hit or RAG-hit field (checked in Step 2).
- No test pins the current help string content: `tests/agent/commands/test_command_defs.py` asserts every command's help string is non-empty (`test_all_help_non_empty`, `:61-63`) and pins help strings only for other commands' subcommand specs (`:104-106`), not the `/stats` row; `tests/agent/commands/test_command_def_sync.py` `test_help_output_mentions_all_command_names` (`:82-90`) asserts the `/help` output mentions command names, not help text content; the byte-for-byte help pin in `tests/agent/commands/test_command_registry_consistency.py:45` (`test_help_renders_the_reserved_lines_byte_for_byte`) covers the reserved-lines block only, not the `/stats` row, so changing the `/stats` help string does not break it (checked in Step 2, re-verified 2026-12-20 by a repository-wide search for the string content, which found the definition and the Issue only).
- `tests/agent/commands/test_cmd_config_char.py` already holds the `/stats` output characterization tests (`TestStatsRepositoryContextLine`, `:249-282`) and the `_make_stats_ctx` fixture at `:48-72` that the new contract test uses (checked in Step 2, ranges re-verified 2026-12-20; the Plan previously cited `:249-281` and `:48`, which stopped one line short of the class end and the fixture end). The fixture sets `ctx.services_required.memory = None`, so the memory degradation rows do not print with it as-is; the contract test must supply live `MemoryCounters` for its own run.
- Graph at HEAD `7a1e0d968` (`tools/scan_import_graph.py`): `agent.commands.command_defs_list` fan-in 2, fan-out 1 (`agent.commands.command_defs`); `agent.commands.models` fan-in 1, fan-out 0; `agent.commands.cmd_config_stats` fan-in 1, fan-out 7; no cycle touches the three modules (checked in Step 3, re-verified 2026-12-20 at HEAD `a333cd4d7` with the same counts).
- Module sizes: `scripts/agent/commands/command_defs_list.py` 7548 B, `scripts/agent/commands/cmd_config_stats.py` 6968 B, both outside the `ADR-019` 2 KB candidate rule; `scripts/agent/commands/models.py` 1046 B is a gated candidate (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231`) and is not touched here. The ADR file changed after the recorded revision by an unrelated `agent/memory/retrieval_helpers` re-verification row, which does not affect this Plan's claim (checked in Step 2/3, re-verified 2026-12-20).

## Problem
Two operator-facing descriptions promise values the command does not produce: the help string names "RAG hits" and the docstring names "cache hits", while the statistics model carries neither counter. An operator who reads the help string runs `/stats` expecting retrieval hit counts and receives none. Because GV-023 covers only the subcommand and `ArgSpec` contract, a wrong help string is not caught by any gate, so the mismatch can survive a change that fixes the docs.

## Reason for Change
The help string and the docstring are the command's contract for what it reports, and they name counters from a retired retrieval path. Correcting them makes the stated output equal the actual output, and adding the help-to-rows tie prevents the same drift on the next statistics change, which no current gate covers.

## Implementation Intent
Record the decision on the check placement first, then act on the recommended branch: a targeted contract test in the commands test suite, in `tests/agent/commands/test_cmd_config_char.py`, which already covers `/stats` output. Change the help string at `scripts/agent/commands/command_defs_list.py:51` to name only groups the handler prints, following the documentation's existing wording (memory embedding state, Repository Context aggregate state, token counts, plus the already-correct turns, tool calls, error counts), and change the `scripts/agent/commands/cmd_config_stats.py:103` docstring to the rows the method emits. No printed row or its format changes, no counter is added, and `tools/check_docs_consistency.py` is not modified: removing a claim is the fix, not implementing it. The test asserts that the help string and the docstring name no group without a corresponding printed row, so a future statistics change cannot reintroduce an unprinted claim.

## Requirements
- `REQ-001`: the decision on where the help-to-rows check lives is recorded before any file change; the recorded decision is the recommended branch, a targeted test in `tests/agent/commands/`, because the Testing Expectations of the Issue already name a commands-suite test and extending GV-023 would change a gate tool that governs only the subcommand and `ArgSpec` contract; the choice stays with the maintainer.
- `REQ-002`: the `/stats` help string at `scripts/agent/commands/command_defs_list.py:51` names only groups the handler prints, using the documentation's wording; the change lands in the single source of truth, not in a handler or in docs, and `/help` rendering behavior is unchanged.
- `REQ-003`: the `_cmd_stats` docstring at `scripts/agent/commands/cmd_config_stats.py:103` names only rows the method emits; no printed row or its format changes.
- `REQ-004`: a targeted contract test in `tests/agent/commands/test_cmd_config_char.py` ties the help string and the docstring to the printed rows: the help string must name only groups that have a corresponding printed row through the existing `/stats` fixture, and neither string may name a cache-hit or RAG-hit group.
- `REQ-005`: existing tests stay green without edit: the `/stats` output characterization tests, the help non-empty test, the command-name sync test, and the reserved-lines byte-for-byte help pin.
- `REQ-006`: `uv run pytest tests/agent/commands/`, `uv run python tools/check_docs_consistency.py` (GV-023, commands domain), and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify | Replace "RAG hits" in the `/stats` help string (`:51`) with the groups the handler prints, following the documentation's wording. | `REQ-002` | `scripts/agent/commands/command_defs_list.py:51` the help string, 7548 B outside the `ADR-019` rule (checked in Step 2). | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Replace "cache hits" in the `_cmd_stats` docstring (`:103`) with the rows the method emits. | `REQ-003` | `scripts/agent/commands/cmd_config_stats.py:103` the docstring and `:110-158` the printed rows, 6968 B outside the `ADR-019` rule (checked in Step 2, ranges re-verified 2026-12-20). | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Add the targeted contract test class tying the help string and the docstring to the printed rows, reusing the existing `_make_stats_ctx` fixture. | `REQ-004` | `tests/agent/commands/test_cmd_config_char.py` existing `/stats` characterization coverage and fixture (checked in Step 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/models.py` | Statistics model (`:18-40`), read only; confirms no cache-hit or RAG-hit field exists; `ADR-019` gated candidate, no status change. | `REQ-002` |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | `/stats` row (`:48`), read only; already correct and supplies the wording; not edited. | `REQ-002` |
| `scripts/agent/commands/registry.py` | `_cmd_help` rendering (`:87`), read only; `/help` behavior must not change. | `REQ-002` |
| `tests/agent/commands/test_command_registry_consistency.py` | Reserved-lines byte-for-byte help pin (`:45`), read only; must stay green unchanged. | `REQ-005` |
| `tools/check_docs_consistency.py` | GV-023, read only; covers the `ArgSpec`/subcommand contract, not help strings; the decision on extending it stays open, the recommended branch does not modify it. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the decision recorded in this Plan's Design section is the commands-suite test, and `tools/check_docs_consistency.py` is unchanged.
- `AC-2` (`REQ-002`): the `/stats` help string names only groups the handler prints; the changed string is in `command_defs_list.py`, the single source of truth; `/help` rendering behavior is unchanged.
- `AC-3` (`REQ-003`): the `_cmd_stats` docstring names only rows the method emits; no printed row or format changes.
- `AC-4` (`REQ-004`): the new contract test fails if the help string or the docstring names a group with no printed row, and passes with the corrected strings.
- `AC-5` (`REQ-005`): the existing `/stats` output tests, the help non-empty test, the command-name sync test, and the reserved-lines byte-for-byte pin pass with no test edit other than the added class.
- `AC-6` (`REQ-006`): `uv run pytest tests/agent/commands/`, `uv run python tools/check_docs_consistency.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `T-1` (`REQ-004`): new contract test class in `tests/agent/commands/test_cmd_config_char.py`: run `_cmd_stats` with the existing `_make_stats_ctx` fixture, map each group named in the help string to a printed row, assert every named group has a row and that no cache-hit or RAG-hit group is named by the help string or the docstring.
- `T-2` (`REQ-005`): existing `/stats` characterization tests and the help pins pass unchanged.
- `T-3` (`REQ-006`): commands-domain GV-023 check and documentation gates; the documentation row is already correct, so the check confirms no drift between the changed help wording and the command docs.

## Documentation Impact
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` is read only: it already states the behavior at behavior level, so no documentation change is expected, per the Issue. No implementation-reference duplication, no historical note, and no list of printed rows is added. The changed help string must be checked against the command docs in the same change (GV-023 stays green), which is the validation step, not an edit.

## Assumptions
- The decision record lands in this Plan's Design section before the file changes, per `REQ-001`; the Plan is the record the Issue requires, and the commit carries it.
- The commands-suite test is recommended over extending GV-023 because the Issue's Testing Expectations already name a targeted test in `tests/agent/commands/`, the gate tool governs only the subcommand and `ArgSpec` contract, and a tool change would require gate registration updates; the maintainer may still choose the tool branch, which would replace `T-1` with a checker extension.
- The new help string keeps the already-correct groups (turns, tool calls, error counts) and adds the documentation-wording groups (memory embedding state, Repository Context aggregate state, token counts), so help, docstring, and documentation agree without inventing values.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the help-to-rows check belongs in GV-023 (`tools/check_docs_consistency.py`) or in `tests/agent/commands/`. | No repository record assigns help-string validation to either place; GV-023's registered scope is the subcommand and `ArgSpec` contract, and no current test ties help strings to printed rows. | Recommended option recorded in Design: the commands-suite test (`T-1`), matching the Issue's Testing Expectations; the tool-extension branch remains open pending maintainer confirmation and would require a gate registration change. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Modify | Low: one operator-visible help string, no behavior change | 8 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low: docstring only, printed rows unchanged | 7 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low: added contract test class | 6 | High (100% single author) | not applicable (rsynced) |

Module size notes:
- scripts/agent/commands/command_defs_list.py: 7548 B, headroom 25220 B
- scripts/agent/commands/cmd_config_stats.py: 6968 B, headroom 25800 B

## Design
- Path B classification: the open question on where the check lives is the classification trigger; the recorded recommended branch changes one help string, one docstring, and adds one test class, no gate tool.
- Architecture analysis: no new module, no new import edge, no layer contract change; `uv run lint-imports` stays at 10 kept, 0 broken; `command_defs_list.py` remains the single source of truth for `_COMMANDS`, and the help string is read only through `/help` rendering and the new test.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.commands.command_defs_list` fan-in 2, fan-out 1; `agent.commands.models` fan-in 1, fan-out 0, leaf, 1046 B, an `ADR-019` gated candidate not touched here; `agent.commands.cmd_config_stats` fan-in 1, fan-out 7; no cycle touches the three modules; the change adds no edge, so no module's candidate status changes.
- Consumer scan: the `/stats` help string is consumed by `/help` rendering in `scripts/agent/commands/registry.py` generically, by `test_command_defs.py` as a non-empty check, and by `test_command_def_sync.py` for command names only; no test, docs page, tool, or manifest row quotes the string content, and the byte-for-byte help pin covers the reserved-lines block only, so the change surface is exactly the three target rows. `test_cmd_config_char.py` is a consumer of the printed rows through the existing fixture; the added class is its new tie.
- Predictable fallout check: module size — the two production targets stay outside the `ADR-019` rule, no baseline row change; skill size — no covered instruction file changes; pinned counts — no test pins the `/stats` help content or the docstring content, and the new test becomes the pin; the reserved-lines byte-for-byte pin and the ADR-file-count pins are unaffected (no ADR file touched, no new file); tool inventory — no tool added or removed under the recommended branch; the alternative tool branch would add a check to GV-023 and require gate registration, recorded in `UNK-01`; generated blocks — no generated text quotes the `/stats` help string outside the target test; documentation consistency — commands-domain check re-run, the already-correct documentation row is not edited.
- Design decision (`REQ-001`, `UNK-01`, alternatives): commands-suite test chosen over extending GV-023 because (1) the Issue's Testing Expectations already name a targeted commands test, (2) GV-023's documented contract scope is the subcommand and `ArgSpec` contract, and adding help-string validation would change the gate's registered scope and its tool tests, and (3) the tie needs handler-printed-row knowledge, which the existing fixture in `test_cmd_config_char.py` already carries. The alternative remains open: a GV-023 extension would catch help drift in CI for all commands, at the cost of a gate-scope change; the maintainer chooses.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the commands-suite-test decision (`REQ-001`; decision recorded in this Plan's Design section), no file change.
2. **Phase 2: Core change**
   - [ ] Replace "RAG hits" in the `/stats` help string with the printed groups following the documentation wording (`REQ-002`; `scripts/agent/commands/command_defs_list.py`).
   - [ ] Replace "cache hits" in the `_cmd_stats` docstring with the emitted rows (`REQ-003`; `scripts/agent/commands/cmd_config_stats.py`).
3. **Phase 3: Test and documentation alignment**
   - [ ] Add the targeted contract test class tying the help string and the docstring to the printed rows (`REQ-004`; `tests/agent/commands/test_cmd_config_char.py`).
   - [ ] No documentation edit (`Documentation Impact`); confirm the commands-domain check stays green against the unchanged documentation row (`REQ-003`, `REQ-005`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/commands/`, the commands-domain `uv run python tools/check_docs_consistency.py` (GV-023), and `uv run python tools/run_validation_gates.py` (`REQ-006`, `AC-6`; the three target rows land in one commit).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/commands/` changes; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-6`; `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_config_stats.py`).

### Release units
**Unit**: help string, docstring, and the tie test | **Phases**: 1, 2, 3 | **Reason**: the new test asserts the post-change strings; landing the test without the strings, or the strings without the test, leaves either a failing assertion or an untied contract, so all three rows land in one commit; the documentation row is unchanged.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/command_defs_list.py` | Contract, help names only printed groups | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Passes with the corrected help string. |
| `scripts/agent/commands/cmd_config_stats.py` | Characterization, printed rows unchanged | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Existing output tests green; no format change. |
| `tests/agent/commands/test_cmd_config_char.py` | Contract, help/docstring-to-row tie | `uv run pytest tests/agent/commands/` | Green; the new class fails on an unprinted group by construction. |
| `docs/` | Documentation consistency, commands domain (GV-023) | `uv run python tools/check_docs_consistency.py` | Passes with the documentation row unchanged. |
| `scripts/` | Static checks | `uv run ruff check scripts/agent/commands/command_defs_list.py scripts/agent/commands/cmd_config_stats.py` | No new findings. |

## Risks
- **Risk**: the maintainer chooses the GV-023 tool branch after the test lands, leaving two enforcement points for the same tie → **Mitigation**: `UNK-01` records the open choice; if the tool branch is chosen, the added test class becomes redundant by the tool extension, which supersedes it in a follow-up change; the Plan executes only the recommended branch until the maintainer confirms.
- **Risk**: the new help wording drifts from the already-correct documentation row on a future edit because no gate compares help strings to docs → **Mitigation**: the new test ties help to the handler's printed rows, and the documentation row is not edited; GV-023 re-run confirms the subcommand contract stays green in the same change.
- **Risk**: the byte-for-byte help pin in `test_command_registry_consistency.py` could be read as covering the `/stats` row → **Mitigation**: verified at HEAD, the pin covers only the reserved-lines block; the `/stats` help content has no byte pin, so the string change is safe.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the commands-suite-test decision (`REQ-001`) | Completed | 20261220-215122 | 20261220-215122 | N/A: decision recorded in this Plan's Design section Commands-suite-test decision recorded in this Plan's Design section (REQ-001). |
| 2 | Change the help string and the docstring (`REQ-002`, `REQ-003`) | Completed | — | 20261220-215122 | `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_config_stats.py` |
| 3 | Add the tie test, confirm documentation unchanged (`REQ-004`, `REQ-005`) | Completed | — | 20261220-215122 | `tests/agent/commands/test_cmd_config_char.py` |
| 4 | Run tests, consistency check, gates, and deploy hand-off (`REQ-006`) | In Progress | 20261220-215122 | — | `scripts/agent/commands/command_defs_list.py` Tests, consistency check, and gates Pass; documentation rows confirmed unchanged; deploy hand-off awaits the user's request (Plan Phase 4 approval gate). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-191925_01_scripts_agent_commands_command_defs_list.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-191925_02_scripts_agent_commands_cmd_config_stats.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-191925_03_tests_agent_commands_test_cmd_config_char.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114228_cmdrev003_stats-help-unprinted-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-131402
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/commands/test_cmd_config_char.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions and AI Implementation Instruction; decision recorded before file change, check placement recommended as commands-suite test (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/commands/command_defs_list.py:51` help string (checked in Step 2) | `scripts/agent/commands/command_defs_list.py` | Phase 2, 4 | AC-2 | T-1, T-3 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/commands/cmd_config_stats.py:103` docstring, no printed-row change (checked in Step 2) | `scripts/agent/commands/cmd_config_stats.py` | Phase 2, 4 | AC-3 | T-2, T-3 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations; targeted help-to-rows test in `tests/agent/commands/`, existing fixture `tests/agent/commands/test_cmd_config_char.py` (checked in Step 2) | `tests/agent/commands/test_cmd_config_char.py` | Phase 3 | AC-4 | T-1 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; existing tests stay green, reserved-lines byte-for-byte pin `tests/agent/commands/test_command_registry_consistency.py:45` unaffected (checked in Step 2) | N/A: verification only, no file row | Phase 3 | AC-5 | T-2 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; commands suite, GV-023, gates (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-6 | T-2, T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-191925 -->

## Goal
- Decide the four literal `"not tracked"` reason rows in `/debug verbose`: record the decision, execute the recommended removal, align the command documentation and the tests with what the command can actually report, and keep the aggregate-only rule enforced by a test.

## Priority
Medium

## Scope
- **In-Scope**: the verbose branch of `scripts/agent/commands/cmd_debug.py` (the four literal rows and their comment), the reason-group test class in `tests/agent/commands/test_cmd_debug.py`, and the `/debug verbose` documentation row in `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`.
- **Out-of-Scope**: the `debug_mode` flag and what it controls, tracked by the next issue in this batch; the `/stats` help text and docstring claims, tracked by a separate issue; any `ADR-019` merge in the commands package (`token_display.py`, `commands/models.py`, `cmd_tooling.py` remain gated per candidate); the `vec0` enablement condition that `SHARED-003` keeps open; introducing any new counter source, which the Issue forbids for this work.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the commands package merge policy; this Plan requests none. `docs/00_governance/governance_03_issue-and-uncertainty-management.md` `SHARED-003` is read to confirm the cross-reference question; no target row depends on it. Within this Plan the decision record lands before the code, test, and documentation changes, and all four land in one commit because the documentation row states the post-change behavior.

## Background
- `scripts/agent/commands/cmd_debug.py:56-62` prints one row per group with the literal value `"not tracked"` for `scope`, `duplicate`, `fallback`, and `budget`; the values are constants in the source, not read from any counter (re-verified 2026-12-20; the loop is `:56-62`, the four entries are `:57-60`).
- The block runs unconditionally in the verbose branch: the snapshot lines at `:41-47` are skipped before the first turn, but the four rows still print (re-verified 2026-12-20).
- The comment at `:48-55` states that a group with no aggregate source prints `"not tracked"` instead of an unmeasured zero, because a scope count, a dedup count, the last budget evaluation result, and the retrieval counters are not recorded anywhere, and that the fallback group lost its aggregate source when the memory service slot was removed (checked in Step 2).
- `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:41` describes `/debug verbose` as reporting "Repository Context source and section selection, exclusion, fallback, and budget diagnostics (not yet implemented, SHARED-003)" (checked in Step 2). The command prints candidate, selection, and exclusion lines plus the four placeholder labels; it prints no group named `source` or `section`, and the documentation's `fallback` and `budget` names match the placeholder labels only.
- `SHARED-003` is open on the `session` `vec0` enablement condition and the memory-model scope of `INV-21`, not on these diagnostics; the cross-reference does not name the decision the rows depend on (checked in Step 2, confirmed by the memory-package verification). No open uncertainty record covers the debug diagnostics question.
- `tests/agent/commands/test_cmd_debug.py:174-252` locks the four rows: the four values are asserted as `"not tracked"`, a value must not contain a zero, the rows print before the first turn, and no path, content string, or hash appears in the output (`:230-242`); `:217-228` pins the empty form `"none"` for `exclusion_reasons` (re-verified 2026-12-20; the class ends at `:252`, the file has 252 lines).
- No consumer reads the string `"not tracked"` outside `cmd_debug.py` itself: the string is found in the command and in the test assertions only; two unrelated test comments (in `tests/tools/test_select_cycle_tests.py` and `tests/eventbus/test_eventbus_broker.py`) use the phrase in prose and do not consume it; no `docs/` page, tool, or manifest row quotes it; the manifest entries for `/debug` in `registry/manifests/tool_ownership.yaml`, `registry/manifests/component_mandatoriness.yaml`, and `registry/manifests/mcp_endpoints.yaml` are tool-ownership records unrelated to the verbose output shape (checked in Step 3 consumer scan, re-verified 2026-12-20; the plan previously cited these manifests without their `registry/` paths).
- No requirement document defines `REQ-009` or `REQ-010` as searchable entries in `docs/`; the codes appear in the test class docstring and the code comment for this command (the same IDs also appear in unrelated `scripts/audit_store/` comments, which are different requirement records and do not define these rows), so no requirement document row needs updating (checked in Step 3, re-verified 2026-12-20).
- Graph: `agent.commands.cmd_debug` fan-in 1, fan-out 2 (`agent.commands.exceptions`, `agent.commands.mixin_base`), no cycle at HEAD `7a1e0d968`; the module is 3608 B, outside `ADR-019`'s 2 KB candidate rule (checked in Step 2/3).

## Problem
The rows report a fixed string for four groups, so the command output cannot change as the system behaves, and two labels (`scope`, `duplicate`) name groups the documentation does not list. Three descriptions of the same command disagree: the documentation says the diagnostics are not implemented, the code prints rows for them, and the tests lock the rows as stable output. An operator reading the documentation expects source and section diagnostics and receives rows that report nothing, under labels that do not appear in the documentation.

## Reason for Change
The placeholder behavior is what remains after the counter behind the fallback group was removed. Keeping the rows means the command keeps presenting constants as diagnostics, and the documentation keeps pointing at an uncertainty record that tracks a different question. The disagreement is the finding; one of the three descriptions must change, and the choice needs an owner decision because removal is an observable behavior change.

## Implementation Intent
Record the decision first, then act on the recommended branch: remove the four literal rows, so `/debug verbose` reports only the groups it can measure, through the existing read-only snapshot accessor. Update the test class to assert that no reason rows print, keep the no-content/path/hash assertion and the `"none"` empty form, and align the before-first-turn case with the removal. Update the documentation row to state what the command reports today, using the names the command prints, and remove the `SHARED-003` cross-reference because no open record covers this decision. The aggregate-only rule stays unchanged. The implementation branch (adding aggregate sources) closes unless the owner overrides; the Issue forbids introducing a new counter source here, so that branch cannot be executed in this Plan.

## Requirements
- `REQ-001`: the decision on the four rows is recorded before any code change; the recorded decision is removal, the recommended branch, because no aggregate source exists for the four groups and adding one is out of scope for this work.
- `REQ-002`: `scripts/agent/commands/cmd_debug.py` prints no row for a group it cannot measure: the four literal reason rows are removed, and the comment states only the aggregate-only rule that remains; the printed names are the lines the command can measure (`candidates`, `selected`, `exclusions`).
- `REQ-003`: the documentation row states what `/debug verbose` reports today, at behavior level, with the names the command prints; the `SHARED-003` cross-reference is removed and the record states no open item covers these diagnostics.
- `REQ-004`: `tests/agent/commands/test_cmd_debug.py` changes in the same commit as the decision: the four literal assertions are replaced by an assertion that no reason rows print, the `"none"` empty form stays pinned, and the before-first-turn case asserts the removal; the code, documentation, and tests use the same names.
- `REQ-005`: the aggregate-only rule stays enforced: a passing test passes content, a path, and a hash through the snapshot and asserts none of them appears in the output; the block reads aggregate counters through the read-only accessor and never reads configuration, the database, or content; no unmeasured zero is printed.
- `REQ-006`: `uv run pytest tests/agent/commands/test_cmd_debug.py`, the commands-domain documentation consistency check, and the documentation gates pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_debug.py` | Modify | Remove the four literal reason rows (`:56-62`) and rewrite the `:48-55` comment to state only the aggregate-only rule that remains. | `REQ-002`, `REQ-005` | `scripts/agent/commands/cmd_debug.py:41-62` verbose branch, 3608 B outside the `ADR-019` rule (checked in Step 2, re-verified 2026-12-20). | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `tests/agent/commands/test_cmd_debug.py` | Modify | Replace the four literal `"not tracked"` pins with a no-reason-row assertion; keep the no-content/path/hash assertion (`:230-242`), the `"none"` empty form (`:217-228`), and the before-first-turn case aligned to the removal. | `REQ-004`, `REQ-005` | `tests/agent/commands/test_cmd_debug.py:174-252` the locked output shape (checked in Step 2, re-verified 2026-12-20). | itself | Verified |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Rewrite the `/debug verbose` row (`:41`) to the current behavior with the names the command prints; remove the `SHARED-003` cross-reference. | `REQ-003` | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40-42` the row and its cross-reference (checked in Step 2). | commands-domain check | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_context.py` | `RepositoryContextSnapshot`, the read-only accessor the verbose block already uses; read only, unchanged. | `REQ-005` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `SHARED-003`, read only; confirms the cross-reference question is answered: the record tracks the `vec0` condition, not these diagnostics. | `REQ-003` |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Commands package merge policy; the module is outside the candidate rule, no merge proposed. | Constraints |
| `tools/check_docs_consistency.py` | Commands-domain consistency check (`GV-023`) run for the changed documentation row. | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the decision recorded in this Plan's Design section is removal, and no aggregate source is introduced by this Plan.
- `AC-2` (`REQ-002`): `/debug verbose` prints no `reason` row at all; the measured lines (candidates, selected, exclusions) are unchanged in form.
- `AC-3` (`REQ-003`): the documentation row names only what the command prints, contains no `SHARED-003` cross-reference, and states no open item covers these diagnostics.
- `AC-4` (`REQ-004`): the test class asserts the no-reason-row behavior, the `"none"` empty form stays pinned, the before-first-turn case passes with the removal, and code, tests, and documentation name the same groups.
- `AC-5` (`REQ-005`): the content/path/hash assertion passes through a snapshot carrying content, a path, and a hash, and none of them appears in the output.
- `AC-6` (`REQ-006`): `uv run pytest tests/agent/commands/test_cmd_debug.py`, the commands-domain documentation consistency check, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `T-1` (`REQ-004`): `tests/agent/commands/test_cmd_debug.py` reason-group class, updated: asserts no `reason` line appears, keeps the measured-line assertions, the `"none"` empty form, and the no-content/path/hash assertion (`REQ-005`), and the before-first-turn case asserts only the log-level message prints.
- `T-2` (`REQ-006`): `uv run pytest tests/agent/commands/test_cmd_debug.py` green; commands-domain `uv run python tools/check_docs_consistency.py` passes.
- `T-3` (`REQ-006`): documentation gates for the changed file; no test consumes the removed string, confirmed by the consumer scan, so no other test changes.

## Documentation Impact
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:41` is a target row: it states the post-change behavior at behavior level with the names the command prints, and the uncertainty cross-reference is removed because no open record covers this question. No implementation-reference duplication and no historical note. `SHARED-003` itself is not edited: its cross-reference lives in the command documentation, not in the record.

## Assumptions
- The decision record lands in this Plan's Design section before the code change, per `REQ-001`; the Plan is the record the Issue requires, and the commit carries it.
- Removal is chosen over the implementation branch because the Issue forbids introducing a new counter source within this work, and the four groups have no aggregate source anywhere in the repository (the code comment is the record of that fact).
- Before the first turn, `/debug verbose` will print only the log-level message after the removal; the `snapshot is not None` guard keeps the measured lines skipped, which the existing test case already asserts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the four groups are intended to have aggregate sources, which would mean implementing the rows instead of removing them. | No repository record states an intent to measure these groups; the code comment states the counts are not recorded anywhere, and a new source cannot be added within this work. | Recommended option recorded in Design: removal. The implementation branch closes unless the owner overrides; an override would require a separate Plan that defines each aggregate source first. | False |
| UNK-02 | Whether `SHARED-003` is the record that tracks this command's diagnostics. | None missing: verified at HEAD, `SHARED-003` tracks the `vec0` enablement condition and the `INV-21` memory-model scope, not these diagnostics. | Answered by evidence: no open item covers the diagnostics; the cross-reference is removed per `REQ-003`. If the owner wants a record for a future implementation, file one separately. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_debug.py` | Modify | Medium: observable command output change | 5 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_debug.py` | Modify | Low: test update in the same commit | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Modify | Low: documentation row | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: 3 target rows, an observable behavior change in command output, a pinned test contract rewritten, and a documentation row rewritten; the decision on the four rows is the classification trigger.
- Architecture analysis: no new module, no new import edge; the verbose block keeps reading `RepositoryContextSnapshot` through the read-only accessor (`REQ-005`); no layer contract changes, so `uv run lint-imports` stays at 10 kept, 0 broken.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.commands.cmd_debug` fan-in 1, fan-out 2, no cycle; the change removes no edge, so no module's `ADR-019` candidate status changes; the module stays outside the 2 KB rule after shrinking.
- Consumer scan (`grep "not tracked"`, `docs/`, `tools/`, `scripts/`): the only consumers are the command itself and the test assertions; no documentation page, tool, manifest row, or generated block quotes the string, so the change surface is exactly the three target rows. Manifest hits are tool-ownership records, `not affected: they do not describe the verbose output shape`.
- Predictable fallout check: module size — `cmd_debug.py` 3608 B, outside the `ADR-019` rule before and after, no baseline row change; skill size — no covered instruction file changes; pinned counts — the test pins the four values as a list (`["not tracked"] * 4`); that pin is itself a target row and is rewritten, not left stale, so no orphaned pin remains; the ADR-file-count pins in `tests/tools/test_check_adr_structure.py` are unaffected (no ADR file touched, no new file; the pins count 18 and 20 at the 2026-12-20 re-check, they had moved from 17 and 19 by an unrelated ADR addition, and this plan adds no ADR file); tool inventory — no tool added or removed; generated blocks — no generated text quotes the `/debug verbose` row outside the target documentation file; documentation consistency — commands-domain check re-run after the row rewrite, no other claim names the removed labels.
- Design decision (`REQ-001`, `UNK-01`, alternatives): removal was chosen over implementation because (1) the Issue forbids introducing a new counter source in this work, so the implementation branch cannot be executed here, (2) the documentation already treats the diagnostics as not implemented, so removal makes output and documentation agree, and (3) printing fixed constants as diagnostics is the misleading half of the three-way disagreement. The alternatives: implementation (needs aggregate sources, out of scope, owner decision), and leaving all three descriptions as-is (preserves the disagreement this Plan exists to remove). The safety rule is preserved under both branches, so it does not distinguish them.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the removal decision (`REQ-001`; decision recorded in this Plan's Design section), no file change.
2. **Phase 2: Core change**
   - [ ] Remove the four literal reason rows and rewrite the `:49-55` comment to the aggregate-only rule that remains (`REQ-002`, `REQ-005`; `scripts/agent/commands/cmd_debug.py`).
3. **Phase 3: Test and documentation alignment**
   - [ ] Replace the four literal pins with the no-reason-row assertion, keep the `"none"` empty form and the content/path/hash assertion, and align the before-first-turn case (`REQ-004`, `REQ-005`; `tests/agent/commands/test_cmd_debug.py`).
   - [ ] Rewrite the `/debug verbose` documentation row to the current behavior with the names the command prints and remove the `SHARED-003` cross-reference (`REQ-003`; `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/commands/test_cmd_debug.py`, the commands-domain `uv run python tools/check_docs_consistency.py`, and `uv run python tools/run_validation_gates.py` (`REQ-006`, `AC-6`; the three target rows).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/commands/cmd_debug.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-6`; `scripts/agent/commands/cmd_debug.py`).

### Release units
**Unit**: decision, rows, tests, and documentation row | **Phases**: 1, 2, 3 | **Reason**: the documentation row states the post-change behavior and the test class locks it; landing the code change alone would make the documentation and tests disagree again in the opposite direction, so all three rows land in one commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/cmd_debug.py` | Unit, verbose branch output | `uv run pytest tests/agent/commands/test_cmd_debug.py` | No `reason` row prints; measured lines unchanged in form. |
| `tests/agent/commands/test_cmd_debug.py` | Contract, content/path/hash never printed | `uv run pytest tests/agent/commands/test_cmd_debug.py` | Green; the `none` form and the before-first-turn case pass with the removal. |
| `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Documentation consistency, commands domain | `uv run python tools/check_docs_consistency.py` | Passes with the rewritten row and no cross-reference. |
| `scripts/` | Static checks | `uv run ruff check scripts/agent/commands/cmd_debug.py` | No new findings. |
| `docs/` | Documentation quality gates | `uv run python tools/run_validation_gates.py` | Passes. |

## Risks
- **Risk**: the owner decides the groups should be measured instead, which reopens the code and test rows → **Mitigation**: `UNK-01` records the open decision with the recommended branch; a measurement branch requires a separate Plan that defines each aggregate source first, which this Plan explicitly cannot execute.
- **Risk**: an operator workflow depends on the four rows as a stable output shape → **Mitigation**: the consumer scan found no consumer of the string outside the command and its own tests; the test rewrite is part of the same commit, so the locked contract moves with the behavior.
- **Risk**: the rewritten comment could read as a promise to implement the groups later → **Mitigation**: the comment states only the aggregate-only rule and that no row prints for an unmeasured group; no future-tense wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the removal decision (`REQ-001`) | Completed | 20261220-213055 | 20261220-213055 | N/A: decision recorded in this Plan's Design section Removal decision recorded in this Plan's Design section (Alternative path rejected: keep the rows with a source). |
| 2 | Remove the four rows and rewrite the comment (`REQ-002`, `REQ-005`) | Completed | — | 20261220-213100 | `scripts/agent/commands/cmd_debug.py` |
| 3 | Rewrite the test class and the documentation row (`REQ-003`, `REQ-004`, `REQ-005`) | Completed | — | 20261220-213100 | `tests/agent/commands/test_cmd_debug.py`, `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` |
| 4 | Run tests, consistency check, gates, and deploy hand-off (`REQ-006`) | In Progress | 20261220-213055 | — | `scripts/agent/commands/cmd_debug.py` Tests, consistency check, and gates Pass; deploy hand-off awaits the user's request (Plan Phase 4 approval gate). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-185823_01_scripts_agent_commands_cmd_debug.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-185823_03_docs_23_agent_agent_07_09_cli-and-commands-slash-commands-workflow-debug.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114226_cmdrev001_debug-placeholder-reason-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-125947
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_cmd_debug.py`, `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions and AI Implementation Instruction; no aggregate source exists for the four groups, decision recorded before code (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/commands/cmd_debug.py:56-62` literal rows (checked in Step 2, re-verified 2026-12-20) | `scripts/agent/commands/cmd_debug.py` | Phase 2 | AC-2 | T-1 | Confirmed by repository evidence |
| REQ-003 | Required Changes and Documentation Impact; documentation row `:41` and cross-reference (`SHARED-003` tracks the `vec0` condition, not these diagnostics) (checked in Step 2) | `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Phase 3 | AC-3 | T-2 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations; `tests/agent/commands/test_cmd_debug.py:174-252` (checked in Step 2, re-verified 2026-12-20) | `tests/agent/commands/test_cmd_debug.py` | Phase 3 | AC-4 | T-1 | Confirmed by repository evidence |
| REQ-005 | Constraints; aggregate-only rule, `tests/agent/commands/test_cmd_debug.py:230-242` (checked in Step 2, re-verified 2026-12-20) | `tests/agent/commands/test_cmd_debug.py` | Phase 2, 3 | AC-5 | T-1 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; commands test module, consistency check, gates (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-6 | T-2, T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-185823 -->

## Goal
- Make the single startup-recovery summary log line in `scripts/agent/workflow/state_store.py` the documented, always-emitted record of every completed `recover_stale_attempts()` pass (emitted outside the `if stale:` block), and delete the claims in the ADR and three narrative docs that name the unread attribute `StateStore.last_recovery_report` as the place operators see the counts, keeping the attribute only as a documented test observation seam.

## Priority
Medium

## Scope
- **In-Scope**: Moving the `"startup recovery: recovered=%s still_live=%s unparseable=%s tasks_reconciled=%s"` log call out of the `if stale:` block so it runs once per completed pass; documenting `last_recovery_report` as a test observation seam in `state_store.py` docstrings; new tests for a pass that recovers nothing (one live row, one unparseable row) plus a mutation check; rewording the sentences in `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` (Decision Details item 11), `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (two sentences) and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (one sentence) so none names `StateStore.last_recovery_report` or presents "the recovery report" as an operator surface.
- **Out-of-Scope**: Wiring the counts to `/stats`, `RuntimeStats` or the workflow diagnostics surface (Implementation Intent option 1, rejected by the owner on 2026-12-16, so `scripts/agent/context.py`, `scripts/agent/commands/cmd_config_stats.py` and `scripts/agent/orchestrator.py` are not targets); renaming or removing `RecoveryReport` or `last_recovery_report`; changing recovery behavior, lease semantics, the compare-and-swap UPDATE shape, the `processed_events` pair deletion, the `commit=False` reconciliation transaction, or the return value; adding a lease heartbeat; `purge_finished_workflow_events()` retention logging; `db/session_consistency.py`; the per-attempt unparseable log in `_classify_running_attempts()` (already correct).
- **Dependencies**: The Issue builds on the archived `wfaudit007` task-reconciliation change (closed, its Constraints are carried into this Plan). Its option 1 overlap with the session and memory stats findings no longer applies because option 1 was rejected. This Plan lands after the flowrev012 Plan, because the summary-log change sits next to the loop that reads the classified rows. The Plans for flowrev001, flowrev002, flowrev005, flowrev015, flowrev003 and flowrev014 also touch `state_store.py` or the same docs in other regions; the overlaps are compatible and need no ordering (see Assumptions).
  - **Depends on**: `plans/20261216-210252_flowrev012_type-recovery-classification-rows.md` | phase all | that Plan types the rows returned by `_classify_running_attempts()` and annotates the lines of `recover_stale_attempts()` that count them; this Plan edits the same function body and must be written against the typed state.

## Background
- `scripts/agent/workflow/state_store.py` declares `RecoveryReport` (fields `recovered`, `still_live`, `unparseable`, `tasks_reconciled`), initialises `self.last_recovery_report = RecoveryReport()` in `StateStore.__init__`, and writes the populated report at the end of `recover_stale_attempts()`. The docstring says the counts "land in `last_recovery_report`".
- `rg "last_recovery_report|RecoveryReport" scripts` finds only the definition, the two writes and the docstring: nothing in `scripts/` reads it. `Orchestrator.__init__` calls `recover_stale_attempts()` and uses only its effect on rows. Readers exist only in tests (`tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`), and `tests/agent/test_orchestrator.py` defines a fake store carrying the attribute.
- The only log summary of the counts is inside `if stale:`. With zero stale rows nothing is logged, although `still_live` and the aggregate `unparseable` count can be non-zero.
- CORRECTION carried from the Issue and re-verified against current source (checked in Step 2): unparseable rows are already logged per row with the attempt id and raw value inside `_classify_running_attempts()` (`"unparseable workflow attempt timestamp: attempt_id=%s value=%s"`, once for `started_at` and once for `lease_expires_at`), before and independently of the `if stale:` block, and are classified `unparseable` and left `running`. `tests/agent/workflow/test_state_store.py` pins this with zero stale rows. So `agent_03_03` "logged with the attempt id, and left `running`" is accurate; the remaining gaps are only (a) the aggregate summary line is skipped when nothing is stale and (b) four documents name an attribute nothing reads.
- Docs naming the attribute: ADR `adr_02_02_001` Decision Details item 11 (the INV-07 sentence "counted in `StateStore.last_recovery_report.tasks_reconciled`"); `agent_03_03` in "Startup Recovery" (the intro paragraph and the "Unparseable timestamps are reported, not touched" bullet); `db_07` section 9.7 ("the recovery report counts gain a reconciled-task count `tasks_reconciled` (new)"; this one does not name the attribute but presents a report as the operator record). `agent_14` publishes `RecoveryReport` from `registry/manifests/agent_api.yaml` using the first docstring line only.

## Problem
Four documents present the report attribute as the place the reconciliation and unparseable counts are observed, but nothing reads it, so the only operator-visible record is a log line that is skipped whenever no row was recovered. That is the case in which an operator most needs `still_live` and `unparseable`: the pass ran against lease-live or corrupt rows and changed nothing. The attribute is also process-lifetime state on a reused store, so a future reader would present startup counts as current ones.

## Reason for Change
`wfaudit007` introduced `tasks_reconciled` and recorded it in the docs as an operator-consultable count. The owner decided on 2026-12-16 that startup recovery is log-only: the docs are narrowed to the summary log line, the line is made unconditional for a completed pass, and the attribute stays only as a test seam. Doing it now prevents the next diagnostics feature from treating the attribute as the source of truth.

## Implementation Intent
Option 2 of the Issue (narrow the docs), recorded as the owner decision. In `recover_stale_attempts()` place the existing `logger.info(...)` summary call after the `if stale:` block (next to the `self.last_recovery_report = RecoveryReport(...)` assignment) so it runs exactly once per completed pass; `db.commit()` and the guarded reconciliation loop stay inside the block. Add the test-seam wording to the `recover_stale_attempts()` docstring and a one-line comment at the `__init__` assignment, keep the first docstring line of `RecoveryReport` unchanged so the generated reference and manifest do not drift. Reword the four doc sentences to name the log line instead of the attribute.

## Requirements
- `REQ-001`: In `StateStore.recover_stale_attempts()` the `startup recovery: recovered=%s still_live=%s unparseable=%s tasks_reconciled=%s` summary is logged exactly once per completed pass, outside the `if stale:` block, with the same message text and the same four values; a pass with no stale rows (all live, only unparseable, or no running rows) emits it too. The compare-and-swap UPDATE, the `processed_events` pair deletion, the `commit=False` reconciliation transaction, the `db.commit()` placement and the returned `recovered` count are unchanged.
- `REQ-002`: `state_store.py` documents `last_recovery_report` as a test observation seam (read only by tests, startup-scoped, not an operator surface) and names the summary log line as the operator-visible record, without renaming the attribute or changing the first docstring line of `RecoveryReport`.
- `REQ-003`: A new test in `tests/agent/workflow/test_state_store.py` proves the summary line appears with the right counts for a pass that recovered nothing: one live-leased row (`still_live=1`), one unparseable row (`unparseable=1`), and the existing stale-row case stays asserted; the new live-row test fails when the log call is moved back inside `if stale:`.
- `REQ-004`: The ADR Decision Details item 11 sentence that names `StateStore.last_recovery_report.tasks_reconciled` is reworded to name the startup recovery summary log line (`tasks_reconciled` count) instead; the normative behavior (only lease-expired rows recovered, guarded reconciliation, terminal-status tasks never reconciled) and the `INV-07` line in `## Invariants` are unchanged.
- `REQ-005`: `agent_03_03` "Startup Recovery" no longer names `StateStore.last_recovery_report`: the intro paragraph points the `tasks_reconciled` count at the summary log line, and the unparseable bullet says the rows are logged with the attempt id, counted in the same summary line (`unparseable`), and left `running`; the doc states that the summary line is emitted once for every completed pass.
- `REQ-006`: `db_07` section 9.7 no longer presents "the recovery report counts" as an operator surface: the sentence names the startup recovery summary log line carrying `tasks_reconciled` alongside the attempt-recovery counts; the section heading and anchor used by `db_02` stay unchanged.
- `REQ-007`: No other behavior or contract changes: the three existing `last_recovery_report` readers in `tests/agent/workflow/` and the fake store in `tests/agent/test_orchestrator.py` stay green unmodified, and no `rg "last_recovery_report" docs` match remains.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Move the summary `logger.info(...)` call out of the `if stale:` block in `recover_stale_attempts()` to run once per completed pass; add the test-seam wording to the `recover_stale_attempts()` docstring and a comment at the `last_recovery_report` assignment in `__init__`; keep the first line of the `RecoveryReport` docstring | The summary is skipped when no row is stale, and the docstring says the counts land in an attribute with no reader | REQ-001, REQ-002, REQ-007 / AC-1, AC-2, AC-7 | The summary call sits inside `if stale:` with `db.commit()`; the `RecoveryReport(...)` assignment and `return recovered` follow the block; `rg "last_recovery_report" scripts` shows only definition, two writes and the docstring (checked in Step 2 and Step 3) | `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Verified |
| `tests/agent/workflow/test_state_store.py` | Add tests next to `test_recover_unparseable_lease_is_reported_not_skipped` that capture INFO records of `agent.workflow.state_store` with `caplog` and assert the summary line with `still_live=1` for one live row and `unparseable=1` for one unparseable row, both with `recovered=0` | No test asserts the summary line when nothing is stale; the only existing assertion is in the stale reconciliation test | REQ-003, REQ-007 / AC-3 | Existing log assertion at the `recovered=1` and `tasks_reconciled=1` check in the reconciliation test; unparseable tests use `caplog.at_level(logging.WARNING, ...)` and `_seed_attempt` (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Reword the last clause of Decision Details item 11 so the reconciled-task count is reported in the startup recovery summary log line, replacing the attribute reference; leave `INV-07` in `## Invariants`, the test matrix row and every other line untouched | The ADR names an attribute with no reader as the place the count is observed | REQ-004 / AC-4 | Item 11 reads "counted in `StateStore.last_recovery_report.tasks_reconciled`"; `## Invariants` `INV-07` and the matrix row mention `tasks_reconciled` without the attribute; `tools/check_adr_preservation.py` treats a Decision-section change as WARNING and an `INV-NN` line change as ERROR; `docs/00_governance` ADR Change Protocol says a wording edit does not reopen approval and an ADR holds no Amendment section (checked in Step 3) | N/A: documentation, validated by the ADR and docs gates in the Validation plan | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Reword the "Startup Recovery" intro sentence and the "Unparseable timestamps are reported, not touched" bullet to name the summary log line instead of the attribute, and add one sentence that the line is emitted once for every completed pass | Both sentences name `StateStore.last_recovery_report` as the reporting destination | REQ-005 / AC-5 | The intro paragraph and the unparseable bullet both contain `StateStore.last_recovery_report`; the per-row log wording in the bullet matches `_classify_running_attempts()` (checked in Step 3) | N/A: documentation, validated by the docs gates in the Validation plan | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Reword the section 9.7 clause "the recovery report counts gain a reconciled-task count `tasks_reconciled` (new) alongside the attempt-recovery counts" to name the startup recovery summary log line; change no heading | The clause presents a report as the operator record while no such surface exists | REQ-006 / AC-6 | The clause sits in the "physical policy is distinct from ... logical recovery" paragraph of section 9.7; `db_02` links to the section 9.7 anchor and its heading is unchanged (checked in Step 3) | N/A: documentation, validated by the docs gates in the Validation plan | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/workflow/test_workflow_state_store.py` | Reads `last_recovery_report` directly; must stay green unmodified | REQ-007 |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Reads `last_recovery_report` directly; named for INV-07 in the ADR test matrix | REQ-007 |
| `tests/agent/test_orchestrator.py` | Defines a fake store that carries `last_recovery_report`; must stay green | REQ-007 |
| `scripts/agent/orchestrator.py` | Production call site of `recover_stale_attempts()` that discards the report; not a change target after the owner decision | REQ-001 |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Links to the db_07 section 9.7 anchor; its text must keep resolving | REQ-006 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated reference that publishes `RecoveryReport` from its first docstring line; must not drift | REQ-002 |
| `registry/manifests/agent_api.yaml` | Source of the generated row for `RecoveryReport` (summary is the first docstring line) | REQ-002 |
| `docs/10_adr/adr_01_index.md` | ADR invariant matrix that cites the INV-07 tests; must keep resolving | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `recover_stale_attempts()` logs the `startup recovery:` summary once per completed pass, including a pass with zero stale rows and a pass over no running rows; the call is no longer inside `if stale:`; the SQL, the pair deletion, the reconciliation transaction and the returned count are unchanged.
- AC-2 (REQ-002): `state_store.py` states that `last_recovery_report` is a test observation seam and that the summary log line is the operator-visible record; `RecoveryReport`'s first docstring line is byte-identical, and `uv run python tools/generate_reference_table.py --check` reports no drift.
- AC-3 (REQ-003): A live-only pass logs `still_live=1` and `recovered=0`, an unparseable-only pass logs `unparseable=1` and `recovered=0`; the live-only test fails when the log call is moved back inside `if stale:`.
- AC-4 (REQ-004): ADR Decision Details item 11 no longer contains `last_recovery_report`; the `INV-07` line, the test matrix and the approval record are unchanged; `check_adr_invariant_matrix.py`, `check_adr_reference.py`, `check_adr_structure.py` and `check_adr_preservation.py` pass (a Decision-section WARNING is mapped in the change report).
- AC-5 (REQ-005): `agent_03_03` has no `last_recovery_report` text and says the summary line is emitted for every completed pass; the per-row attempt-id logging claim remains.
- AC-6 (REQ-006): `db_07` has no "recovery report counts" wording; the section 9.7 heading is unchanged and `uv run python tools/check_docs_links.py` passes for the `db_02` links.
- AC-7 (REQ-007): `rg "last_recovery_report" docs` returns nothing; `rg "last_recovery_report" scripts` still shows the definition, the two writes and the documentation only; the existing recovery tests, the orchestrator fake and `uv run pytest tests/agent` pass unmodified.

## Tests
- REQ-001, REQ-003: add a live-only test (one live-leased running attempt, zero stale) asserting `recovered=0`, `still_live=1`, `unparseable=0` in an INFO record of `agent.workflow.state_store`, and an unparseable-only test asserting `unparseable=1`; keep the existing stale-row test that asserts `recovered=1` and `tasks_reconciled=1` in the log.
- REQ-001: mutation check: move the log call back inside `if stale:` and confirm the new live-only and unparseable-only tests fail; revert.
- REQ-002, REQ-007: existing readers of `last_recovery_report` in `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_stale_recovery_lease.py` and the fake store in `tests/agent/test_orchestrator.py` pass unmodified; no assertion is deleted or retargeted because the attribute is kept.
- REQ-004 to REQ-006: doc gates, ADR gates and the `rg "last_recovery_report" docs` absence check (Validation plan).

## Documentation Impact
- Update required: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` (Decision Details item 11, REQ-004), `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (REQ-005) and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 9.7 (REQ-006). Documentation target selection follows `docs/00_index.md`.
- Not edited: `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `registry/manifests/agent_api.yaml` (generated from the unchanged first docstring line), `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (link anchor unchanged).
- ADR wording policy (resolved with repository evidence): the ADR Change Protocol in the documentation policy says an edit that does not change the decision (wording, evidence, references) does not reopen approval, and an ADR holds no Amendment section (history stays in version control), so no revision entry is added. The edit is in Decision Details item 11, not in an `INV-NN` line, so `tools/check_adr_preservation.py` reports at most a Decision-section WARNING that needs a sentence-level mapping in the change report: the removed clause "counted in `StateStore.last_recovery_report.tasks_reconciled`" maps to "reported as `tasks_reconciled` in the startup recovery summary log line".

## Assumptions
- The owner decision of 2026-12-16 (option 2) is Explicit in the Issue; option 1 and its files (`scripts/agent/context.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/orchestrator.py`) are not targets. Falsifiable: a later instruction choosing option 1 reopens the Plan.
- The summary line is logged at INFO level and also for a pass that classified zero rows (one line per process start, all zeros). Falsifiable: if the owner wants a silent empty pass, REQ-001 and AC-1 change to "emitted when at least one running row was classified" and the docs sentence changes with it.
- The attribute `last_recovery_report` is kept as a test seam and is documented in `state_store.py` source docstrings, not in `docs/`; the Issue's "documented test observation seam" is read as source documentation. Falsifiable: if a docs location is wanted, add a row for it.
- The `last_recovery_report` question of intent (test seam versus unfinished outlet) is settled by the owner decision, so it needs no Unknown.
- The per-row unparseable log and its existing tests stay as they are (re-verified); no change to `_classify_running_attempts()`.
- Overlap judgments (workflow-edge.md Step 8b), each against a Frozen Plan: flowrev012 edits `state_store.py` type annotations in `_classify_running_attempts()` and the lines that count its rows; sequencing dependency, recorded as the `Depends on` bullet. flowrev001 (inlines `record_artifact`, import block), flowrev002 (import block and `begin_stage_if_new` docstring), flowrev005 (`purge_finished_workflow_events()` cutoff expression) edit other regions of `state_store.py`: compatible, no ordering. flowrev002 also edits `tests/agent/workflow/test_state_store.py` (the function-local import in `test_resumed_stage_reexecutes_after_recovery`) while this Plan adds tests in another class region: compatible. flowrev015 edits `agent_03_03` stage-table row and the "Turn-End and Teardown Ownership" sentence, flowrev002 edits the stamping bullet at the idempotency_ops path, flowrev014 only cites lines 153-154 for reference; this Plan edits the Startup Recovery intro and the unparseable bullet: different sentences, compatible. flowrev002 edits the Implementation References entry of the ADR, flowrev015 only checks it; this Plan edits Decision Details item 11: compatible. flowrev002 edits `db_02` and `agent_14`, neither of which this Plan edits: no overlap. flowrev001, flowrev002 and flowrev008 regenerate `agent_14`; this Plan does not edit it.
- The sessrev009 Issue named in the Issue's Dependencies is archived and concerned stats wiring only for option 1, which was rejected; it is not an open dependency.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Ordering after the flowrev012 Plan: that Plan's rows are all `Pending`, so this Plan's edit of `recover_stale_attempts()` may be implemented before or after it | Not a technical blocker: the two edits touch different statements, and the order only avoids a rebase of the same function body | `plans/20261216-210252_flowrev012_type-recovery-classification-rows.md` (implement it first, enforced by the `Depends on` bullet) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Modify | Low: one log call moves, docstring text changes; callers use only the return value and the per-process log | 6 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_state_store.py` | Modify | Low: tests only, new test methods added | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify | Low: one Decision Details sentence; ADR gates apply | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low: two sentences in Startup Recovery | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low: one clause in section 9.7; db_02 links to the heading | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (five target files, one of them a runtime log contract), rationale: more than three files change and the summary log line is the runtime-facing record operators read. No new module, no schema change.
- Architecture check (`lint-imports` not needed): the change adds no import and moves one call inside one method; `uv run radon cc` baseline for `scripts/agent/workflow/state_store.py` is `recover_stale_attempts` C (14), unchanged by moving a call; `vulture` at 80 percent and `bandit` on the file report nothing (run in Step 5).
- Placement: the summary call goes after the `if stale:` block and before the `RecoveryReport(...)` assignment (or immediately after it), using the already computed `recovered`, `still_live`, `unparseable`, `tasks_reconciled` locals. `tasks_reconciled` is initialised to `0` before the block, so a no-stale pass logs `tasks_reconciled=0` with no new variable. `db.commit()` stays inside the block because only a stale pass wrote anything.
- Logging level: INFO is kept (same as today); the message text is not changed, so the existing stale-row assertion and any operator log filter continue to match.
- Consumer scan (`tools/scan_change_consumers.py --seed last_recovery_report`): scripts candidates are the definition, the docstring and the write only; tests candidates are `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/workflow/test_workflow_state_store.py` (kept unmodified, not affected: the attribute stays) and `tests/agent/test_orchestrator.py` fake store (not affected: attribute stays); docs candidates are the ADR, `agent_03_03` (two sentences) which are target rows; `db_07` has no attribute match but the same claim and is a target row; the ADR test-citation candidates are not affected: no cited test changes.
- Predictable fallout check: module size of `scripts/agent/workflow/state_store.py` is 19095 B against the 32768 B gate and changes by a few lines (not affected); no covered instruction file changes; no pinned count on the summary line exists in `tests/` (`rg "startup recovery" tests` finds no assertion on the old placement); no tool added or removed; generated block not affected because the first docstring line of `RecoveryReport` is unchanged (verify with `generate_reference_table.py --check`).
- ADR handling: Decision Details item 11 is the only ADR line edited; `## Invariants` `INV-07`, the Automated Tests matrix row (names the three test files and `tasks_reconciled`), the Approval Record and `Implementation References` stay byte-identical.
- Validation baseline: `uv run radon cc scripts/agent/workflow/state_store.py -s` (`recover_stale_attempts` C 14), `uv run vulture scripts/agent/workflow/state_store.py --min-confidence 80` (no findings), `uv run bandit -r scripts/agent/workflow/state_store.py -c pyproject.toml` (no findings); diff-cover baseline is recorded at implementation time per `rules/toolchain.md` section 7, and the Plan requires at least 90 percent on changed lines.

## Implementation steps
1. **Phase 1: Move the summary log and document the seam**
   - [ ] Move the `startup recovery:` `logger.info(...)` call out of the `if stale:` block so it runs once per completed pass; leave `db.commit()`, the guarded reconciliation, the UPDATE and the return value untouched (REQ-001; `scripts/agent/workflow/state_store.py`)
   - [ ] Add the test-seam wording to the `recover_stale_attempts()` docstring sentence about `last_recovery_report` and a comment at the `__init__` assignment; keep `RecoveryReport`'s first docstring line (REQ-002; `scripts/agent/workflow/state_store.py`)
2. **Phase 2: Pin the new behavior with tests**
   - [ ] Add the live-only and unparseable-only summary-line tests; run the three targeted test files, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` (REQ-003, REQ-007; `tests/agent/workflow/test_state_store.py`)
   - [ ] Mutation check: move the log call back inside `if stale:`, confirm the new live-only test fails, revert (REQ-001, REQ-003; `scripts/agent/workflow/state_store.py`)
3. **Phase 3: Narrow the documents**
   - [ ] Reword ADR Decision Details item 11 (REQ-004; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`)
   - [ ] Reword the Startup Recovery intro sentence and the unparseable bullet, and state that the line is emitted once per completed pass (REQ-005; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`)
   - [ ] Reword the section 9.7 clause without touching the heading (REQ-006; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`)
   - [ ] Run the doc and ADR gates of the Validation plan and `rg "last_recovery_report" docs` (REQ-004, REQ-005, REQ-006, REQ-007; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` and the diff-cover sequence of `rules/toolchain.md` section 7 with `--fail-under=90`; hand off to `skills/deploy/SKILL.md` for the `scripts/` change, whose prerequisite is that the change is committed and pushed first, and whose execution is the user's decision (REQ-001, REQ-007; `scripts/agent/workflow/state_store.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/workflow/test_state_store.py` | Unit: new no-stale summary tests plus existing recovery tests | `uv run pytest tests/agent/workflow/test_state_store.py tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_stale_recovery_lease.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass; existing assertions unmodified |
| `scripts/agent/workflow/state_store.py` | Mutation: log call moved back inside `if stale:` | Temporarily move the call, run `uv run pytest tests/agent/workflow/test_state_store.py -k "summary"`, then revert | New live-only test fails under the mutation, passes after revert |
| `scripts/agent/workflow/state_store.py` | Static: type check, lint, size, import contracts | `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` | Clean |
| `scripts/agent/workflow/state_store.py` | Generated reference: no drift | `uv run python tools/generate_reference_table.py --check` | No drift (first docstring line of `RecoveryReport` unchanged) |
| `scripts/agent/workflow/state_store.py` | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At or above 90 percent on changed lines |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | ADR gates | `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py` | All pass; at most the Decision-section WARNING, mapped in the change report |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Doc gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/check_docs_links.py` | All pass; `db_02` links to db_07 section 9.7 still resolve |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Phrase search | `rg "last_recovery_report" docs` and `rg "last_recovery_report" scripts` | No docs match; scripts show only the definition, the two writes and the documentation |

## Risks
- **Risk**: The summary line is now emitted at every process start, including an empty pass, which adds one INFO line per start and could surprise a log consumer that treated its absence as "nothing recovered" → **Mitigation**: the message text is unchanged, the all-zero line states the same fact explicitly, and the empty-pass choice is a recorded falsifiable Assumption.
- **Risk**: Moving the call changes behavior around the transaction (for example logging before a failed `db.commit()`) → **Mitigation**: place the call after the `if stale:` block, so it runs after `db.commit()` for a stale pass; keep `db.commit()` inside the block; the existing stale-row test and the three INV-07 test files cover the transaction.
- **Risk**: Rewording ADR Decision Details item 11 is flagged by `check_adr_preservation.py` or alters INV-07 → **Mitigation**: edit only the clause naming the attribute, leave `## Invariants` and the matrix untouched, map the WARNING sentence in the change report, and run the four ADR gates.
- **Risk**: A docstring edit on `RecoveryReport` drifts the generated reference (`agent_14`, `agent_api.yaml`) → **Mitigation**: keep its first line byte-identical and run `generate_reference_table.py --check`.
- **Risk**: The doc edit breaks the `db_02` links to db_07 section 9.7 → **Mitigation**: leave the heading unchanged and run `check_docs_links.py`.
- **Risk**: The flowrev012 Plan lands first and shifts line numbers or the annotated locals in `recover_stale_attempts()` → **Mitigation**: the `Depends on` bullet orders this Plan after it; the implementation procedure re-reads the function before editing.
- **Risk**: A future reader of `last_recovery_report` presents startup counts as current counts → **Mitigation**: the new docstring states it is startup-scoped, test-only, and not an operator surface.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the summary log out of `if stale:` and document the test seam in `scripts/agent/workflow/state_store.py` | Completed | — | 20261218-154815 |  |
| 2 | Add the no-stale summary tests and run the mutation check in `tests/agent/workflow/test_state_store.py` | Completed | — | 20261218-154815 |  |
| 3 | Narrow the ADR, `agent_03_03` and `db_07` wording and run the doc and ADR gates | Completed | — | 20261218-154815 |  |
| 4 | Run the full validation gates and diff-cover; hand off to `skills/deploy/SKILL.md` | In Progress | 20261218-154838 | — | Full validation gates and diff-cover pass (100% on the changed line); deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192700_01_scripts_agent_workflow_state_store.py.md | 1,2,4 | Procedure | Completed | — | — |
| implementations/20261217-192700_03_docs_10_adr_adr_02_02_001_agent-workflow-engine-mandatory.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192700_04_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192700_05_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135110_flowrev010_wire-recovery-report-reader.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-210618
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_state_store.py`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent, Required Changes and owner decision; `state_store.py` summary call inside `if stale:` | `scripts/agent/workflow/state_store.py` | Phase 1, Phase 2 | AC-1 | Targeted tests, mutation check | Explicit in issue |
| REQ-002 | Issue Implementation Intent option 2 (documented test observation seam) | `scripts/agent/workflow/state_store.py` | Phase 1 | AC-2 | `generate_reference_table.py --check` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria and Testing Expectations (new no-stale test, mutation check) | `tests/agent/workflow/test_state_store.py` | Phase 2 | AC-3 | New summary-line tests, mutation check | Explicit in issue |
| REQ-004 | Issue Background (ADR INV-07 sentence), Constraints and Documentation Impact; documentation policy ADR Change Protocol | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Phase 3 | AC-4 | ADR gates | Explicit in issue |
| REQ-005 | Issue Background and Documentation Impact (`agent_03_03` lines naming the attribute) | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Phase 3 | AC-5 | Doc gates, phrase search | Explicit in issue |
| REQ-006 | Issue Background and Documentation Impact (`db_07` section 9.7 clause) | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Phase 3 | AC-6 | Doc gates, link check | Explicit in issue |
| REQ-007 | Issue Constraints (keep tests, CAS, pair deletion, return value) | `scripts/agent/workflow/state_store.py` | Phase 1, Phase 4 | AC-7 | Workflow and agent pytest runs, phrase search | Confirmed by repository evidence |
| REQ-007 | Issue Constraints (existing `last_recovery_report` readers stay green) | `tests/agent/workflow/test_state_store.py` | Phase 2 | AC-7 | Workflow and agent pytest runs | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192700 -->

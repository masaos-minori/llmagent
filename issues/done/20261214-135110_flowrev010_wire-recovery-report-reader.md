# Give the recovery report a reader or remove the docs claim

## Priority
Medium

## Summary
`StateStore.last_recovery_report` is written on every startup recovery and is cited by an ADR invariant and three narrative docs as the place operators see reconciliation and unparseable-timestamp counts - but nothing in `scripts/` ever reads it. Either wire it to an existing diagnostics/stats surface, or narrow the docs to "a log line that only appears when stale rows were found".

## Background
- `scripts/agent/workflow/state_store.py:46-56` declares `class RecoveryReport` ("Classification counts from the last `recover_stale_attempts()` run") with `recovered`, `still_live`, `unparseable`, `tasks_reconciled`; `state_store.py:63` initialises `self.last_recovery_report = RecoveryReport()` in `__init__`, and `state_store.py:356-361` writes the populated report at the end of `recover_stale_attempts()` after the docstring statement "The classification and reconciliation counts land in `last_recovery_report`; the return value stays the recovered count."
- Production call site: `orchestrator.py:96` calls `self._state_store.recover_stale_attempts()` and discards everything except the effect on rows. `rg "last_recovery_report|RecoveryReport" scripts` shows the definition, the two writes, and the docstring - no reader. `rg "RecoveryReport|last_recovery_report" tests` shows reads only in tests: `tests/agent/workflow/test_stale_recovery_lease.py:141,194,268`, `tests/agent/workflow/test_workflow_state_store.py:529,607,653`, `tests/agent/workflow/test_state_store.py:130,147,161,180,199,222`.
- The single log summary of those counts is inside the `if stale:` block (`state_store.py:327-354`): `"startup recovery: recovered=%s still_live=%s unparseable=%s tasks_reconciled=%s"`. When no row is classified stale, `still_live` and `unparseable` can be non-zero and nothing is logged, and the report is only observable through the unread attribute.
- The docs treat the report as the operator-facing record:
  - `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:71` (INV-07 text): "...is reconciled from `running` to `failed` through the validated task-ops helper and counted in `StateStore.last_recovery_report.tasks_reconciled`".
  - `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:167` repeats the same sentence, and `:173` states "Unparseable timestamps are reported, not touched: rows whose `started_at` or `lease_expires_at` cannot be parsed are counted in `StateStore.last_recovery_report` (`unparseable`), logged with the attempt id, and left `running` for the manual path below."
  - `docs/41_db/db_07_api_and_operations-recovery-and-reference.md:97` states "the recovery report counts gain a reconciled-task count `tasks_reconciled` (new) alongside the attempt-recovery counts".
  - `docs/23_agent/agent_14_reference-api-subpackages-generated.md:284` publishes `RecoveryReport` from `registry/manifests/agent_api.yaml`.
- The `/stats` command surface (`scripts/agent/commands/cmd_config_stats.py`) has no workflow, attempt, or recovery entries (`rg "workflow|attempt" scripts/agent/commands/cmd_config_stats.py` returns nothing), and `RuntimeStats` in `scripts/agent/context.py` carries no workflow recovery counters. So no user-visible path surfaces these counts today.
- CORRECTION (adversarial verification, 2026-12-16): the first draft claimed an unparseable row produced a count but no per-row log line. That is false. `_classify_running_attempts()` itself logs `"unparseable workflow attempt timestamp: attempt_id=%s value=%s"` for an unparseable `started_at` (`state_store.py:~427`) and for an unparseable `lease_expires_at` (`state_store.py:~443`), before and independently of the `if stale:` block, and then classifies the row `unparseable` (left `running`). Tests already pin this with zero stale rows: `tests/agent/workflow/test_state_store.py:265-304` (`test_recover_unparseable_started_at_is_reported_not_skipped`, `test_recover_unparseable_lease_is_reported_not_skipped`) assert the log names the attempt id and the raw value and that the row stays `running`. So `agent_03_03_...:173` ("counted ... logged with the attempt id, and left running") is accurate; only the "counted in `StateStore.last_recovery_report`" half names an unread attribute.
- Genuinely unreported when nothing is stale: the summary line `"startup recovery: recovered=%s still_live=%s unparseable=%s tasks_reconciled=%s"` (`state_store.py:~347-354`) is emitted inside `if stale:`, so `still_live` (and the aggregate `unparseable` count) are never summarized for an all-live or all-unparseable pass. `tests/agent/test_orchestrator.py:4281-4289` additionally defines a fake store with `last_recovery_report`, a further consumer to keep green.
(Explicit in code, Confidence: High.)

## Problem
An ADR invariant names a specific attribute as the evidence of a guarded behavior, and three docs repeat it. Since the attribute has no reader, the observable behavior is the summary log line - and that line is skipped whenever nothing was recovered, which is precisely the situation an operator would want the `still_live` and `unparseable` counts for (they indicate the recovery pass ran against lease-live or corrupt rows and did nothing).

The `unparseable` case is NOT a gap (corrected 2026-12-16): `agent_03_03_...:173` says those rows are "reported, not touched ... logged with the attempt id", and the code does exactly that in `_classify_running_attempts()` for every running row, stale or not, pinned by `tests/agent/workflow/test_state_store.py:265-304`. The remaining gap is narrower: the aggregate summary line (and therefore `still_live` and the `unparseable` total) is skipped when no row is stale, and the report attribute that three docs and an ADR invariant name has no reader.

There is also a lifetime question the unread attribute hides: `last_recovery_report` is a process-lifetime attribute on a store that is reused across sessions, so its value after a later session is indistinguishable from the startup value. A reader added later would silently report startup-recovery counts as if they were current.

## Reason for Change
`wfaudit007` introduced `tasks_reconciled` and the docs recorded it as a count operators can consult (`db_07:97` calls it "(new)"). Closing the loop - or explicitly deciding that startup recovery is log-only - is the remaining half of that change, and it is cheaper to decide now than to have the next diagnostics feature assume the attribute is the source of truth.

## Implementation Intent
Choose one of two outcomes and record the choice:
1. Wire it: surface `recovered`, `still_live`, `unparseable`, `tasks_reconciled` on an existing startup diagnostics path (the workflow diagnostic surface already used by `tests/agent/workflow/test_session_diagnostics_wiring.py`, or a `RuntimeStats` counter pair read by `/stats`), and move the log summary out of the `if stale:` block so a recovery pass that recovered nothing is still reported.
2. Narrow the docs: state that startup recovery reports through a single summary log line emitted only when stale rows were found, delete the `StateStore.last_recovery_report.tasks_reconciled` references from the docs, and keep the attribute test-visible (documented as a test observation seam).
(The first draft also required logging unparseable rows independently of staleness; that already holds, see Background, and is dropped from the required changes.)

## Target Files or Areas
- `scripts/agent/workflow/state_store.py` (`recover_stale_attempts()`, `RecoveryReport`)
- `scripts/agent/orchestrator.py` (line 96, if the report is propagated)
- `scripts/agent/context.py` (`RuntimeStats`) and `scripts/agent/commands/cmd_config_stats.py`, if option 1 is chosen
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

## Required Changes
- Emit the recovery summary whenever the classification pass ran, not only when stale rows existed - or state in the docs why an empty pass is silent.
- Implement option 1 or option 2 above and delete the contradicting wording.
- If option 1 is chosen, make the surfaced values clearly startup-scoped (name them for the startup pass rather than presenting them as live counters).

## Constraints
- The ADR edit must keep `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/check_adr_reference.py` green: INV-07's normative behavior (only lease-expired rows recovered; guarded task reconciliation; terminal-status tasks never reconciled) must not change, only the sentence naming the report attribute.
- Do not change the compare-and-swap UPDATE shape, the `processed_events` pair deletion, the `commit=False` reconciliation transaction, or the return value (`recovered`) - `wfaudit007` and INV-07 pin all four.
- `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, and `tests/agent/workflow/test_stale_recovery_lease.py` read `last_recovery_report` directly; if the attribute is renamed or replaced by a returned value, retarget those assertions rather than deleting them.
- The ADR test matrix (`adr_02_02_001:188`) names those three test files for INV-07; keep them green and named.
- Do not turn `unparseable` rows into recovered or failed rows: the docs and the code agree they are left `running` for the manual path.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md:97` is linked from `db_02:46,50`; if its wording changes, re-check both references.

## Acceptance Criteria
- Every count named in the ADR and the two narrative docs is observable in a way an operator can actually reach (a log line that always appears for a completed recovery pass, or a stats/diagnostics field), and a test asserts that observability.
- A pass that classified rows but recovered nothing (all live, or only unparseable rows) still emits the summary line with `still_live` and `unparseable`, proven by a new test. (The per-attempt unparseable log with nothing recovered is already pinned by `tests/agent/workflow/test_state_store.py:265-304` and must stay green.)
- Either no doc names `StateStore.last_recovery_report` as the reporting destination while nothing reads it, or a scripts-side reader exists (`rg "last_recovery_report" scripts` shows at least one read besides the writes).
- ADR gates and the workflow suite stay green.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_state_store.py tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_stale_recovery_lease.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Add a scenario with one live row (or one unparseable row) and zero stale rows, and assert the summary line and whatever surfaced value option 1 introduces.
- Mutation check: move the summary log back inside `if stale:` and confirm the new no-stale scenario test fails.
- `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`.

## Documentation Impact
Update required in three places, in whichever direction the owner chooses: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:71` (INV-07 wording), `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:167,173`, and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md:97`. If the docs change, re-check the cross-links in `docs/41_db/db_02_architecture_and_schema-schema-reference.md:46,50` that point at db_07 section 9.7, and run `uv run python tools/check_docs_links.py` (per `rules/tool-gates.md`) after editing docs.

## Out of Scope
- Changing recovery behavior, lease semantics, or the guarded reconciliation rule (INV-07 is settled).
- Adding a lease heartbeat or renewal.
- `purge_finished_workflow_events()`'s retention logging, which already logs its deleted count (`db_07:97` describes it correctly).
- Session-restore consistency reporting owned by `db/session_consistency.py`.

## Dependencies
- Builds on `issues/done/20261107-203220_wfaudit007_...` (the task-reconciliation pass that added `tasks_reconciled`); re-read its Constraints before editing `recover_stale_attempts()`.
- Option 1 overlaps the diagnostics/stats wiring used by `tests/agent/workflow/test_session_diagnostics_wiring.py`; coordinate with the session batch's stats findings (`issues/20261214-111833_sessrev009_...` and the memory batch's M-17 stats findings) so one stats wiring change serves both.

## Unresolved Questions
- Owner decision (2026-12-16, recorded from the batch instruction session): take Implementation Intent option 2 (narrow the docs). Move the summary log out of the `if stale:` block, remove the `StateStore.last_recovery_report` references from the ADR INV-07 sentence and the three narrative docs, and keep the attribute as a documented test observation seam. Option 1 (stats/diagnostics wiring) is rejected, so `context.py`, `cmd_config_stats.py`, and `orchestrator.py` are not change targets. This resolves the first two Unresolved Questions below; the ADR-wording question remains for the plan to check against the ADR gates.
- Needs confirmation: whether `last_recovery_report` was introduced as a deliberate test observation seam (its only readers are tests) or as an unfinished observability outlet. `docs/10_adr/adr_02_02_001` wording reads like the latter, tests read like the former (`不明`).
- Needs confirmation: which surface the owner wants for startup-recovery counts - `/stats`, the workflow diagnostics output, or structured startup log only. No doc states a preference.
- Needs confirmation: whether the ADR text may be reworded without an ADR revision entry. `rules/`-level ADR policy for editing invariant wording was not inspected for this review.

## AI Implementation Instruction
Move the summary log out of the `if stale:` block first (required in both options; the unparseable per-row log already exists), then apply whichever option the owner confirms. Keep INV-07 behavior byte-for-byte and retarget rather than delete the existing `last_recovery_report` test assertions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135110
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/orchestrator.py`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `tests/agent/workflow/test_state_store.py`

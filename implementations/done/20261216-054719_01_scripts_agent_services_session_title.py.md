## Goal

- Make the title service receive the flow's captured target: `generate()` gains the required keyword-only `target: SessionTarget` parameter, `_save` becomes `_save(ctx, title, target)` writing with the passed value, the `agent.bg_task_monitor` import and the `current_task_target()` re-derivation are deleted, `SessionTarget` comes from `agent.services.models`, and the docstrings state the ownership split (REQ-001, REQ-002, REQ-004).

## Scope

**Release unit**: contract commit with its production call site

## Assumptions

- Verified at HEAD 146f02001 (90 lines): the `agent.bg_task_monitor` import is `:16`; `_save` is `:31-50` (`def _save` `:32`, the stale-refusal docstring claim `:35-36`, `current_task_target()` `:38`, the `set_title` call `:39`, the discarded-vs-generated logging `:40-50`); `generate` starts at `:52` with the prompt line `:60` and request body `:66-72` (both rewritten earlier by the `sessrev010` procedures, so locate lines by name at execution time).
- `SessionTitleResult` already imports from `agent.services.models` at `:18`; the import edit extends that line with `SessionTarget` and deletes the `:16` line entirely - `current_task_target` has no other use in the file (Plan Reference Files row).
- The logging simplifies because `target` is never `None` at the service boundary (Plan Design decision 2): the `:40` condition `target is not None and persisted is False` becomes `persisted is False`, and the `:49` `ctx.session.session_id if target is None else target.session_id` expression becomes `target.session_id`; the log messages keep their current wording.
- Re-verified at execution time 2026-12-16 (HEAD 6c4f1c7e2, post-`sessrev010` closeout): the `sessrev010` constant block shifted the file body +5 lines - the `agent.bg_task_monitor` import stays `:16` and the models import `:18`; `_save` `:37` (stale-refusal claim `:40-41`, `current_task_target()` `:43`, `set_title` `:44`, discarded-vs-generated logging `:45-53`), `generate` `:57`, prompt line `:65`, request body `:71-77`. All cited regions byte-identical in content; the sole production call site is now `scripts/agent/commands/session_title.py:92`.
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 (phase 2) adds the failing mid-await services test, commit 2 (phase 3) is the contract (service signature, imports, both docstrings, the `:91` call site), commit 3 (phase 4) updates the 13 service call sites; the three commits revert bottom-up and phases 2-4 form one release unit that must move together for the tree and the suite to be green.
- Verified at HEAD 146f02001: the service reads the target at `scripts/agent/services/session_title.py:38` and writes at `:39`; the sole production call site is `scripts/agent/commands/session_title.py:91`; the three dependency Plans are archived as plans/done/20261215-180605_sessrev013_build-session-test-schemas.md, plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md and plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md (procedure passes 20261216-044110, 20261216-051735, 20261216-053236).

## Design decisions

- Keyword-only `*, target: SessionTarget` with no default (Plan Design decision 1): a service call without a target is impossible by signature, so the command layer stays the sole capture owner and no documented `None` fallback path exists.
- `_save` stays a `@staticmethod` and only gains the parameter; the service passes the target straight to `ctx.session.set_title(title, target=target)` and trusts `set_title`'s check as the only staleness judge (Plan Design decision 2).
- Docstring rewrite: the module docstring and `generate()`'s docstring state the service owns LLM title generation and persistence given a caller-supplied target and never decides which session to write; the stale-refusal claim at `:35-36` is removed with the re-derivation it described (REQ-002, AC-4).

## Alternatives considered

- `target: SessionTarget | None = None` with a documented live-session fallback: rejected - every production flow binds task identity today, so the fallback would be a permanently-unused second capture owner (Plan Design decision 1 evidence).
- Keep the `current_task_target()` read but refuse `None`: rejected - it keeps the contextvar capture owner while only changing its error behavior.

## Implementation

### Target file
`scripts/agent/services/session_title.py`

### Procedure

1. In commit 2 (Plan Phase 3, the contract commit this file shares with `scripts/agent/commands/session_title.py`): extend the `agent.services.models` import line with `SessionTarget` and delete the `agent.bg_task_monitor` import line.
2. Add `*, target: SessionTarget` to `generate()`'s signature and the `target` parameter to `_save()`; delete the `current_task_target()` line; pass the parameter to the `set_title` call; simplify the two logging expressions described in the Assumptions.
3. Rewrite the module docstring, the class docstring, and `generate()`'s docstring to the ownership wording of REQ-002; run `uv run pytest tests/agent/services/test_session_title.py tests/agent/commands/test_agent_cmd_session.py -q` and record that the 13 service call sites fail on the missing argument until commit 3 (Plan step 3); keep commits 2 and 3 in one pushable sequence if bisectability requires.

### Method

- Signature and plumbing change only; no new staleness logic, no behavior change for any flow that passes the captured target (REQ-001).

### Details

- The discarded-vs-generated log split stays keyed on the `set_title` return value; the `target is None` branch simply disappears (Design decision 2 compatibility impact).
- Module stays well under the 32768-byte `check_module_size.py` gate.

## Compatibility considerations

- The only production consumer is `scripts/agent/commands/session_title.py:91` (updated in the same commit by the sibling procedure); no other `scripts/` importer of `SessionTitleService` exists (Plan Consumer scan).
- `AgentSession.set_title()`'s `None`-target semantics stay for other callers; this file simply stops being a `None` producer (Plan Risks bullet 3).

## Security considerations

- Closes the latent hole where a direct service call could write the live session unchecked (REQ-001, AC-1); no new input surface.

## Rollback considerations

- Commit 2 reverts only together with commit 3 (Release unit 1 reverts bottom-up): reverting the contract while the call sites still pass `target` breaks the tree.

## Validation plan

- `rg "current_task_target" scripts/agent/services/session_title.py`: no match (AC-1).
- `rg -n "current_task_target" scripts/`: matches only the command layer and the identity-owning modules (AC-1).
- `uv run mypy scripts/agent`: green with `target: SessionTarget` on both methods (REQ-004).
- `git diff -- scripts/agent/session.py scripts/agent/bg_task_monitor.py`: empty (AC-7).

## Completion criteria

- The service boundary has a required target parameter, no contextvar read, and docstrings naming the ownership split; both writes of one flow are checked against the same value (REQ-001 to REQ-004; AC-1, AC-2, AC-4).

## Out of Scope

- `set_title()`'s semantics, the pending-flag lifecycle, the fallback wording, the audit keys, the title-length constants (REQ-010), and the prompt content and cap (`sessrev010` Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Land the contract half of the contract commit: signature, imports, docstrings, logging simplification | Completed | — | 2026-12-16 | REQ-001, REQ-002, REQ-004; commit bbf3a751c; Plan step 3 |
| 2 | Run the AC-1 greps and mypy; record the expected call-site failures until Plan step 4 | Completed | — | 2026-12-16 | AC-1 greps + mypy green; 13 failed/1 passed recorded until Plan step 4 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261214-112929_sessrev011_own-title-target-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182641_sessrev011_own-title-target-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-054719
- **Related target files**: `scripts/agent/services/session_title.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 6c4f1c7e2 (post-`sessrev010` closeout): +5-line shift recorded (annotation bullet) - `_save` `:37`, re-derivation `:43`, `set_title` `:44`, logging `:45-53`, `generate` `:57`; imports `:16`/`:18` unchanged; all cited regions byte-identical. The consumer scan re-confirmed the sole production call site (`commands/session_title.py:92` at execution anchors) and no other `scripts/` importer of `SessionTitleService`.
- Executed in commit bbf3a751c (contract half): `*, target: SessionTarget` on `generate()`, `_save(ctx, title, target)` passing the parameter straight to `set_title`, the `agent.bg_task_monitor` import and the `current_task_target()` line deleted, `SessionTarget` imported from `agent.services.models`, both logging `None` branches simplified (`persisted is False`, `target.session_id`), and the module/class/`generate()`/`_save` docstrings rewritten to the ownership wording; the stale-refusal claim was replaced by the caller-supplied-target wording.
- Gates in the commit: AC-1 - `rg current_task_target` 0 matches in the service file, matches only `bg_task_monitor.py` and `commands/session_title.py`; mypy green with `target: SessionTarget` on both methods; AC-7 diff of `session.py`/`bg_task_monitor.py` empty; lint-imports "Contracts: 10 kept, 0 broken"; expected mid-unit state recorded: 13 failed / 1 passed until commit 3. Full gates Pass at base 6c4f1c7e2 after the unit (the first gate run's pytest Fail was transient - the identical command passed twice standalone, 19837 passed).

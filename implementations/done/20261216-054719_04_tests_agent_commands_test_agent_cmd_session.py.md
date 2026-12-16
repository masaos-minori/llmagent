## Goal

- Add the one end-to-end proof that pending flag, write, and audit name one captured session: `test_title_flow_refuses_write_after_midcall_session_change` (new), running `_generate_session_title` through the real `SessionTitleGen` and the real `SessionTitleService` against a stateful fake session (REQ-007).

## Scope

**Release unit**: integration proof

## Assumptions

- Verified at HEAD 146f02001 (84 tests): `_make_cmd` (`:115`) builds a real `SessionTitleGen` at `:163-165`; existing pins to keep green - the captured-target tests at `:698` and `:722` and `test_stale_fallback_write_is_not_audited` at `:748`; the mock-service pattern (`:551-556` etc.) is the contrast - this test patches nothing on `SessionTitleService`.
- At execution time the module's `SessionTarget` import already comes from `agent.services.models` (`sessrev009` procedure commit 4); no import-block change here.
- The fake session contract per REQ-007: `capture_target()` returns `SessionTarget(1, 1)`; the awaited HTTP side effect advances the fake to session 2 mid-call; `set_title(title, target=...)` returns `False` for any target other than the advanced live identity and records its arguments; `append_event` reachability is asserted through the ctx event sink the fallback audit uses (`:119` path untouched - a refused success-path write audits nothing).
- Re-verified at execution time 2026-12-16 (HEAD 6c4f1c7e2): the test module anchors match - `_make_session` `:36`, `_make_cmd` `:115` with `attach_audit(ctx)` `:160` and the real `SessionTitleGen` at `:163-165`, pins `:698` / `:722` / `:748`, the `_failing_service` helper at `:690`, and the audit-event read path `cmd._ctx.audit.events` (pattern at `:760-780`). The commands file sits +1 (`:89`/`:90`/`:92`, see the sibling procedure's note). Execution-time addition for the real-service test: the `_make_cmd` fixture lacks the three `cfg.llm` attributes the real service reads (`llm_url`, `title_llm_temperature`, `title_llm_max_tokens`) and its `services_required.http` is a bare MagicMock - the new test sets those attributes and an `AsyncMock` `post` with the advancing `side_effect` on the existing ctx. Baseline re-captured: 84.
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 (phase 2) adds the failing mid-await services test, commit 2 (phase 3) is the contract (service signature, imports, both docstrings, the `:91` call site), commit 3 (phase 4) updates the 13 service call sites; the three commits revert bottom-up and phases 2-4 form one release unit that must move together for the tree and the suite to be green.
- Verified at HEAD 146f02001: the service reads the target at `scripts/agent/services/session_title.py:38` and writes at `:39`; the sole production call site is `scripts/agent/commands/session_title.py:91`; the three dependency Plans are archived as plans/done/20261215-180605_sessrev013_build-session-test-schemas.md, plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md and plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md (procedure passes 20261216-044110, 20261216-051735, 20261216-053236).

## Design decisions

- Reuse `_make_cmd`'s real-`SessionTitleGen` wiring and swap only the session object for the stateful fake and `ctx.services_required.http` for an AsyncMock whose `side_effect` advances the fake before returning the title payload (REQ-007 pattern).
- Assertion set (AC-3): `set_title` called exactly once with `target=SessionTarget(1, 1)` and never `None`; `set_title_pending` called with `(True, 1)` and `(False, 1)`; no fallback audit event; the fake's session-2 row carries no title.

## Alternatives considered

- Assert through a real `AgentSession` like the services mid-await test: rejected - the commands layer needs the pending-flag and audit evidence too, and the stateful fake names those interactions directly (REQ-007).
- Extend an existing pinned test: rejected - the Issue's AC bullet 3 is new coverage and AC-5 pins the existing tests byte-identical.

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure

1. In commit 4 (Plan Phase 5): add the test after `test_stale_fallback_write_is_not_audited` following the `_make_cmd` pattern; run `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` at baseline + 1.

### Method

- One added test function; the 84 existing tests are byte-identical in the diff.

### Details

- The fake must assert its own advancement (Plan Risks bullet 2): the refusal is only meaningful because `set_title` returns `False` against the advanced identity; a fake that never advances would pass for the wrong reason, so the test also checks the session-2 row has no title.

## Compatibility considerations

- The test runs only after the contract commit landed (Release unit 2 is meaningful only post-unit-1); on an unlanded contract it fails, which is the intended sequencing.

## Security considerations

- Test addition only.

## Rollback considerations

- Commit 4 reverts alone (Release unit 2).

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: baseline + 1, all pass; `:698` / `:722` / `:748` byte-identical (AC-5).
- `uv run pytest tests/agent/services -q tests/agent/commands -q`: baselines + this Plan's two tests (Validation plan row).

## Completion criteria

- The pending flag, the single checked write, and the audit decision all name the captured session 1, and the advanced session 2 stays titleless (REQ-007; AC-3).

## Out of Scope

- the mock-service pattern, the existing 84 tests, the fallback-audit audit-key set, and the services-level mid-await test (sibling procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the commands integration test with the real service and stateful fake session | Completed | — | 2026-12-16 | REQ-007; commit 4253c0097; Plan step 5 |
| 2 | Run the commands suite at baseline + 1 and confirm the pinned tests are unchanged | Completed | — | 2026-12-16 | commands 84 to 85; pins byte-identical (0 deleted lines) |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-112929_sessrev011_own-title-target-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182641_sessrev011_own-title-target-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-054719
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 6c4f1c7e2: fixture anchors confirmed (`_make_cmd` `:115`, real `SessionTitleGen` `:163-165`, `attach_audit` `:160`, pins `:698`/`:722`/`:748`); execution-time addition recorded (annotation bullet): the new test supplies the three `cfg.llm` attributes the real service reads and an `AsyncMock` `http.post`, because the fixture fakes neither (annotation bullet).
- Executed in commit 4253c0097: `test_title_flow_refuses_write_after_midcall_session_change` added after `test_stale_fallback_write_is_not_audited` with a nested stateful `_AdvancingSession` fake (`capture_target()` -> `SessionTarget(1, 1)`, `advance()` to session 2 inside the awaited `post` side effect, `set_title` returning `False` against the advanced identity while recording arguments). Assertions: exactly one write with `target == SessionTarget(1, 1)` and never `None`, pending `(True, 1)` / `(False, 1)` naming session 1 only, no audit event in `cmd._ctx.audit.events`, the fake really advanced (`session_id == 2`), and no title persisted anywhere - the advancement self-assertion the Plan Risks bullet 2 required.
- Gates: commands suite 84 to 85 passed; the 84 existing tests byte-identical (0 deleted lines in the diff); ruff and format clean; full gates Pass at base 6c4f1c7e2.

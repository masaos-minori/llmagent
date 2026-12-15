## Goal

- Write the failing mid-await proof first and move every service call site to an explicit captured target: add `test_generate_refuses_title_when_session_changes_during_llm_call` (new) (REQ-006) and update all 13 `generate(...)` call sites, the `target=None` pin, and the `TestTargetBoundTitle` quartet (REQ-005).

## Scope

**Release unit**: contract commit with its production call site

## Assumptions

- Verified at HEAD 146f02001 (257 lines, 12 tests): module imports `TaskIdentity` / `bind_task_identity` at `:15` and the fixture helpers at `:19`; plain call sites at `:30`-`:134`; the `target=None` pin `:118`; the `real_session` fixture `:153-170` (with `_titles` at `:169`); `TestTargetBoundTitle` (`:173`, tests `:175`, `:193`, `:215`, `:234`, scaffolding `:175-256`). The 13th call site is the `sessrev010` pin test test_generate_caps_prompt_input_at_bound (procedure implementations/20261216-053236_02_tests_agent_services_test_session_title.py.md); locate everything by test name - predecessor procedures shift line numbers.
- At execution time the `:19` fixture import comes from `tests.agent._session_test_store` (`sessrev013` procedure `implementations/20261216-044110_12_tests_agent_services_test_session_title.py.md`) and the `SessionTarget` import comes from `agent.services.models` (`sessrev009` procedure); this file's import block is edited only for `bind_task_identity` removal (REQ-005), never for the repoints that already landed.
- The new test cannot pass on the current signature - calling `generate(..., target=...)` raises `TypeError` - which is the failing-test-first record Plan step 2 asks for (commit 1's message or a test comment states the failure mode).
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 (phase 2) adds the failing mid-await services test, commit 2 (phase 3) is the contract (service signature, imports, both docstrings, the `:91` call site), commit 3 (phase 4) updates the 13 service call sites; the three commits revert bottom-up and phases 2-4 form one release unit that must move together for the tree and the suite to be green.
- Verified at HEAD 146f02001: the service reads the target at `scripts/agent/services/session_title.py:38` and writes at `:39`; the sole production call site is `scripts/agent/commands/session_title.py:91`; the three dependency Plans are archived as plans/done/20261215-180605_sessrev013_build-session-test-schemas.md, plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md and plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md (procedure passes 20261216-044110, 20261216-051735, 20261216-053236).

## Design decisions

- Explicit keyword targets everywhere: each test builds `SessionTarget(session_id, generation)` values meaningful to its assertions instead of relying on the contextvar (REQ-005, Plan Design decision 3).
- The quartet switches from `bind_task_identity`-implicit capture to `session.capture_target()` at flow start passed explicitly; every `_titles(conn)` assertion is kept intent-identical. `bind_task_identity` scaffolding is removed only where removing it changes no assertion - the log-safety test at `:234` is edited test-by-test under `UNK-02`, and a then-unused `:15` import is removed with ruff-clean results.
- The mid-await test wires `_llm_ctx` whose mocked `http.post` `side_effect` first calls `session.start()` (transitioning the real `AgentSession` to a new id/generation) and then returns the title response; `generate(..., target=captured)` must leave both the old and the new session's `title` `NULL` in `_titles(conn)` (REQ-006, AC-3).

## Alternatives considered

- Delete the quartet as redundant with `set_title`'s generation-safety tests: rejected - it is the only service-level coverage of the write path against a real `AgentSession` + SQLite (Plan Design decision 3).
- Keep the `bind_task_identity` binding everywhere to preserve the old path: rejected - after REQ-001 the binding feeds nothing the service reads.

## Implementation

### Target file
`tests/agent/services/test_session_title.py`

### Procedure

1. In commit 1 (Plan Phase 2): add `test_generate_refuses_title_when_session_changes_during_llm_call` (new) after `test_generate_sqlite_error_wrapped_as_title_error`, following the `real_session` fixture and `_llm_ctx` mock patterns; run the module and record the expected failing `TypeError`.
2. In commit 3 (Plan Phase 4): switch all 13 call sites to keyword targets; flip the `:118` pin from `target=None` to the passed target (`set_title.assert_called_once_with("My Session Title", target=<the passed target>)`); move the quartet to explicit captured targets under the `UNK-02` rule; run the module at baseline + 1.

### Method

- One added test function plus call-site and scaffolding edits; no assertion is deleted (REQ-005).

### Details

- Baselines: the module collects 13 at execution time after `sessrev013` / `sessrev009` / `sessrev010` land (12 at HEAD + 1 pin test) and 14 after this Plan; re-capture at Plan step 1.
- For the mid-await transition, `session.start()` mirrors the `real_session` fixture's session-row setup so `_titles(conn)` reflects the transitioned rows.

## Compatibility considerations

- The `:118` pin flip is the verification's explicit instruction; after this Plan no service test exercises the `None`-target path - that semantics remains owned by `set_title`'s own generation-safety tests (REQ-010).

## Security considerations

- Test changes only.

## Rollback considerations

- Commit 3 reverts before commit 2, then commit 1 (Release unit 1 bottom-up); reverting only commit 1 leaves the contract commit's suite half-updated.

## Validation plan

- `uv run pytest tests/agent/services/test_session_title.py -q`: execution-time baseline + 1, all pass (AC-5).
- `git diff` shows every `generate(` call gaining a `target=` keyword and no deleted assertion (REQ-005).
- `uv run ruff check tests/agent`: green after any import removal (REQ-005).

## Completion criteria

- No service test depends on the contextvar path, the removed `None` pin is replaced by the passed target, and the mid-await refusal is proven against both session rows (REQ-005, REQ-006; AC-3, AC-5).

## Out of Scope

- the `sessrev010` pin test's payload assertions (only its call gains the target), the fixture internals, and the commands-suite integration test (sibling procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing mid-await services test and record its failure mode | Pending | — | — | REQ-006; commit 1; Plan step 2 |
| 2 | Update the 13 call sites, flip the pin, move the quartet, run the module at baseline + 1 | Pending | — | — | REQ-005; commit 3; Plan step 4 |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: issues/20261214-112929_sessrev011_own-title-target-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182641_sessrev011_own-title-target-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-054719
- **Related target files**: `tests/agent/services/test_session_title.py`

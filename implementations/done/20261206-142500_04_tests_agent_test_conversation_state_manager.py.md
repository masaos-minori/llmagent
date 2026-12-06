## Goal

Restore the caller-path coverage for the appended reference block and add the supplied-lookup and fail-closed cases, so the caller path asserts what the decision shape currently cannot reach (REQ-004, REQ-005).

## Scope
**Release unit**: caller supply path and its fixtures

Phase 3 of Plan `plans/20261206-134710_amem012_selector-exact-count-supply.md`. Change Responsibility (frozen row 4): Modify: add the caller-path cases, extend the stub fixtures, correct the stale Issue citation and the docstring statement.

## Assumptions

- Confirmed in Step 3a: `pytestmark = pytest.mark.contract` at `tests/agent/test_conversation_state_manager.py:36`, and `_config` (`:39-58`) exposes only `repository_context` and `llm.context_token_limit`; `_StubCtx.services` (`:65`) exposes only `repository_context`, so no case can currently reach an exact-token path.
- Confirmed in Step 3a: the three existing cases at `:100`, `:120`, `:184` assert the fail-closed outcome (`exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")`, empty history) and must keep passing.
- Confirmed in Step 3a: the docstring at `:13` cites `issues/20261204-153744_amem012_selector-exact-count-supply.md`, which does not exist. The corrected citation is the archived path `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`, the form `tools/check_test_taxonomy.py` accepts for a `contract` module, so the module keeps its requirement citation.
- This row keeps a document of its own: `tools/check_plan_target_rows.py` reports it as a companion of row 3 under condition (2), but it fails condition (3) of `skills/plan-to-implementation-procedure/SKILL.md` because it needs its own decisions (how to stub an async tokenizer for a synchronous stage, which fixture fields to add).
- Confirmed by the owner (2026-12-06): the plan's `T-4` "integration case" is one turn through the caller with the tokenizer stubbed, which starts no real subprocess, so it does not match `pyproject.toml`'s `integration` marker definition. This procedure keeps it as a case in this file without `pytest.mark.integration`, which is the approved decision.
- The fixture patch target is the caller module, `agent.conversation_state_manager.get_exact_token_count`, because the caller imports the function at module level.

## Design decisions

- Keep the module `contract`-kind: every new case is traceable to REQ-004 or REQ-005 and the module keeps one requirement citation.
- Stub the tokenizer through the patched module-level function rather than a real client, and count the calls, so a case can prove one request per candidate and that the stage performs no measurement of its own (REQ-001).
- The fail-closed cases assert the recorded counters, not an appended block: the existing three assertions stay as characterization guards of the stage's absent-callback branch.

## Alternatives considered

- Assert only the appended block and drop the existing counters: rejected, the counters are the observable evidence that the stage still names itself `exact-count-unavailable` (REQ-004).
- Use `pytest.mark.integration` for the one-turn case: rejected here, `pyproject.toml` defines `integration` as tests that start real subprocesses.

## Implementation
### Target file
`tests/agent/test_conversation_state_manager.py`
### Procedure
Extend the fixtures, add the supplied-lookup case, the fail-closed cases, the appended-block shape case, and the one-turn case; correct the docstring citation and statement.
### Method
- Extend `_config` with `llm.tokenize_url` and extend `_StubCtx.services` with `http`, keeping `repository_context`; keep the existing default so the current cases still read an unconfigured path.
- Add a tokenizer stub that records each call and returns the count for the content it is given, patched as `agent.conversation_state_manager.get_exact_token_count`.
- Add the supplied-lookup case: assert one call per candidate section and that the lookup returns only the measured counts.
- Add the fail-closed cases: empty `tokenize_url`, `http` unavailable, and a stub that raises `TokenizerUnavailableError`; each asserts nothing is appended and `exact-count-unavailable` is recorded.
- Add the appended-block shape case: role `system`, the trusted source key `source="memory_injection"`, the framing block prefix, and that injected content does not accumulate across turns (`clear_previous_turn_ephemeral_messages()` between two turns).
- Add the one-turn case that runs the caller path end to end with the tokenizer stubbed and asserts the counters are recorded on the copy the selector returns.
- Docstring: replace the stale Issue path with `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`, and replace the statement that the caller supplies no exact-token callback with the supplied-lookup behavior.
### Details
- The fixtures keep three sections with each query term carried by one of them, so ranking reaches the selection stage; do not change that shape, otherwise the `no-match:2` counters in the existing cases change.
- The block prefix assertion uses the framing markers re-exported by the package (`BLOCK_START`), not a literal copied into the test.

## Compatibility considerations

- The module is not a `repo_scan` file, so the default full-suite selection (`-m "not integration and not production_paths_allowed and not repo_scan"`) still runs it.
- `tools/check_test_taxonomy.py` reports no findings at HEAD and must still report none after the change, which requires the citation to stay present in the module docstring.

## Security considerations

N/A: test-only change; no content excerpt reaches a diagnostic path, and no real network endpoint is contacted.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the changed file.
- `uv run pytest tests/agent/test_conversation_state_manager.py -q`: new cases pass and the three existing fail-closed assertions still pass.
- `uv run python tools/check_test_taxonomy.py`: no findings.
- Full suite `-n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` with no new failure, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`.

## Completion criteria

- A case proves one tokenizer request per candidate and that the stage performs no measurement of its own (AC-1).
- A case proves the fail-closed outcome for the absent callback, empty `tokenize_url`, unavailable client, and a raising tokenizer (AC-4), with `stage:count` pairs only (AC-7).
- A case asserts the appended message role, the trusted source key, the block prefix, and no accumulation across turns (AC-5).
- The module cites an existing Issue path (AC-6's documentation check is row 5's).

## Out of Scope

- `scripts/agent/conversation_state_manager.py` (frozen row 3, the implementation this file tests).
- `tests/agent/repository_context/test_selector.py`, which runs unchanged as the characterization guard of the stage (T-6, reference row).
- The display rows and `/debug verbose` surfacing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-155305 | 20261206-155305 | Approved: no `pytest.mark.integration`. Changed file: `tests/agent/test_conversation_state_manager.py` — `_config` gains `llm.tokenize_url`, `_StubCtx.services` gains `http`, `_TokenizerStub` call recorder, `TestCallerSupplyPath` (7 cases: supplied lookup, three fail-closed, appended-block shape, one turn), docstring citation corrected to `issues/done/20261204-154038_amem012_selector-exact-count-supply.md` and the no-callback statement replaced. |
| 2 | Run the validation sequence (`rules/toolchain.md`, plus `tools/check_test_taxonomy.py`) | Completed | 20261206-155305 | 20261206-155305 | 13 passed; ruff format/check, mypy, `check_test_taxonomy.py` (no findings), `check_mock_patch_targets` pass; end-of-batch run: 1 failed (baselined `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`), 17609 passed, 4 skipped; 2 flaky failures in `tests/agent/test_agent_session.py::TestSessionIdConcurrency` pass in 3 isolated re-runs and are not baselined; diff-cover 100% on the 30 changed lines (threshold 90). |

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
- **Requirement ID**: `REQ-004` (fail-closed cases), `REQ-005` (caller-path appended-block assertions)
- **Source issue**: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-134710_amem012_selector-exact-count-supply.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-142500
- **Related target files**: `tests/agent/test_conversation_state_manager.py`

## Goal

- Pin the named bound with one new async test, `test_generate_caps_prompt_input_at_bound` (new), that asserts the exact prompt payload for an over-bound and an under-bound input (REQ-005).

## Scope

**Release unit**: constant with its pin test

## Assumptions

- Verified at HEAD 146f02001: the file has 12 tests; `test_generate_success_returns_title` (`:101-118`) is the mocked-`http.post` pattern to copy (`AsyncMock` on `ctx.services_required.http.post`, `mock_resp.content` via `orjson.dumps`, `target=None` pin at `:118`); no test today constructs input longer than 200 chars or asserts the prompt payload.
- `sessrev013`'s procedure (`implementations/20261216-044110_12_tests_agent_services_test_session_title.py.md`) repoints this file's fixture import at `:19` to `tests.agent._session_test_store` and lands before this Plan; locate the mock pattern by name rather than trusting `:101-118` line numbers at execution time.
- The behavior locks this test must not disturb: the staleness trio at `:175`, `:193`, `:215` and the `target=None` pin at `:118` (which `sessrev011` will later move deliberately).
- Re-verified at execution time 2026-12-16 (HEAD 7cff7d7d1): `test_generate_success_returns_title` measures `:104-121` and the staleness trio sits at `:178`, `:196`, `:218` - a uniform +3 shift from the fixture-import repoint that `sessrev013` landed, as this document anticipated; the `target=None` pin stays at `:118` and the fixture import is at `:19`-`:20`. Baselines re-captured: module 12, `tests/agent/services` 775, `test_agent_cmd_session.py` 84.
- Commit order (Plan Implementation steps): commit 1 (phase 2) is the constant plus slice switch, commit 2 (phase 3) the pin test, commit 3 (phase 4) the doc sentence; each revert removes exactly one concern.

## Design decisions

- The test imports `_TITLE_PROMPT` and `_TITLE_PROMPT_INPUT_MAX_CHARS` from `agent.services.session_title` and builds the expected payload from them - the bound is asserted as a name, so retuning the value later is a visible constant edit, not a test break (REQ-005, Design decision 3).
- Three assertion groups in one test: over-bound case (`long_input = "a" * 500`) equals `_TITLE_PROMPT.format(text=long_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])`; short-input case equals `_TITLE_PROMPT.format(text="hello world")`; the captured payload's `temperature` / `max_tokens` are the `ctx.cfg.llm` attributes, naming the request-shape coupling (REQ-005c).

## Alternatives considered

- Asserting the literal `200` in the test: rejected - re-typed literals break when the constant is retuned (Design decision 3).
- Rename-only commit with the test later: rejected - verification found the value untested; the rename and its pin are one revertable unit (Plan Release unit 1).

## Implementation

### Target file
`tests/agent/services/test_session_title.py`

### Procedure

1. In commit 2 (Plan Phase 3): add `test_generate_caps_prompt_input_at_bound` (new) after `test_generate_success_returns_title`, following its mock pattern; capture the payload via `ctx.services_required.http.post.call_args.kwargs["json"]`.
2. Run the module (re-captured baseline + 1) and confirm the 12 existing tests are byte-identical in the diff.

### Method

- One added test function; no edits to the existing 12 tests (REQ-005).

### Details

- For the `temperature` / `max_tokens` assertions with a `MagicMock` ctx, compare the payload values against `ctx.cfg.llm.title_llm_temperature` / `ctx.cfg.llm.title_llm_max_tokens` attribute identity - the same objects the service reads.
- The module collects 12 at HEAD `e18fd3440` (13 after this commit); `tests/agent/services` 775 at HEAD, +1; both re-captured at execution time after `sessrev013` and `sessrev009`.

## Compatibility considerations

- The payload coupling to the request-shape at `:66-72` is intentional: a later request change (e.g. `sessrev011`) trips this pin deliberately instead of silently (Plan Risks 1).

## Security considerations

- Test addition only.

## Rollback considerations

- Commit 2 reverts alone (Plan Release unit 1); reverting the code commit 1 without it leaves a broken import of the deleted constant - revert bottom-up.

## Validation plan

- `uv run pytest tests/agent/services/test_session_title.py -q`: baseline + 1, all pass (AC-3).
- `git diff -- tests/agent/services/test_session_title.py` shows one added test function and no changed existing test lines (AC-3).
- `uv run pytest tests/agent/services -q`: execution-time baseline + 1 (AC-6).

## Completion criteria

- The documented bound has a test that fails when the slice bound or the prompt template changes, and the 12 existing tests are untouched (REQ-005; AC-3).

## Out of Scope

- the staleness trio, the `target=None` pin, and every other existing test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the prompt-pinning test following the mocked http.post pattern | Completed | — | 2026-12-16 | REQ-005; commit d28968439; Plan step 3 |
| 2 | Run the module and services suites and confirm the added-only diff | Completed | — | 2026-12-16 | AC-3, AC-6; 12 to 13 / 775 to 776; added-only diff |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261214-111834_sessrev010_name-title-truncation-caps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182134_sessrev010_name-title-truncation-caps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-053236
- **Related target files**: `tests/agent/services/test_session_title.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 7cff7d7d1: +3 line shift recorded (annotation bullet) as the document anticipated - success test `:104-121`, staleness trio `:178/:196/:218`; the `target=None` pin stayed at `:118` and the `sessrev013` fixture import at `:19-20`. Baselines re-captured: module 12, `tests/agent/services` 775, cmd_session 84.
- Executed in commit d28968439: `test_generate_caps_prompt_input_at_bound` inserted after the success test following its mocked-`http.post` pattern; payload captured via `call_args.kwargs["json"]`; over-bound `long_input = "a" * 500` asserted against `_TITLE_PROMPT.format(text=long_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])`, the under-bound `"hello world"` case asserted exactly, and `temperature`/`max_tokens` compared by `is` identity with the `ctx.cfg.llm` attributes (REQ-005c request-shape coupling named).
- Gates in the commit: AC-3 - module 12 to 13, all pass; AC-6 - `tests/agent/services` 775 to 776; the diff is added-only (0 deleted lines), so the 12 existing tests, the staleness trio and the `target=None` pin are byte-identical; ruff (order-by-type from-import order) and format clean.

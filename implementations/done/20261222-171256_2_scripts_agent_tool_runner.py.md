## Goal
Make `_emit_tool_result` safe before any logger destination exists: the INFO line carries the secret-masked text capped at the shared constant instead of the full raw text, and the old private `_TOOL_RESULT_MAX_CHARS` is replaced by the shared one (REQ-001; REQ-005, display behavior unchanged; REQ-003, the pin is rewritten in the companion test).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 proceeds with the Plan's recommendation: capped, masked line at INFO, valid under either outcome of the startuprev003 logger-port decision; the DEBUG route is not chosen.
- Adversarial correction recorded in the Plan (Step 3a): mask first, then cap. `agent.secrets_masker.SECRET_PATTERNS` includes a JWT rule that needs the complete three-segment token, so masking a slice would let a token straddling the cap leak its header and payload.
- Document 1 (earlier `seq`) defines `TOOL_RESULT_MAX_CHARS` (new) in `scripts/agent/tool_result_audit.py`.
- The only caller is `_emit_tool_result(text, name)` at `scripts/agent/tool_runner.py:462`; `from agent.tool_runner import` has one consumer, `scripts/agent/llm_turn_runner.py:36`, unaffected.
- Overlaps with the open mcpcallrev003/004/005 plans on this file and its test are judged compatible in the Plan (no shared symbol).

## Design decisions
- Log line format: `"Tool result %s (masked, capped at %d chars): %s"` with the name, the constant, and `mask_secrets(text)[:TOOL_RESULT_MAX_CHARS]`; the `(full)` wording is dropped because it is no longer true.
- One new import edge `agent.tool_runner -> agent.secrets_masker` (same package, already used by `agent.tool_output`); `lint-imports` contracts stay KEPT.

## Alternatives considered
- Mask the sliced text (`mask_secrets(text[:cap])`): cheaper on huge results but unsafe for a token straddling the cap; rejected. The masking cost applies only to results longer than the cap, once per result.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- Delete `_TOOL_RESULT_MAX_CHARS = 500` and its comment (`scripts/agent/tool_runner.py:77-78`); import `TOOL_RESULT_MAX_CHARS` through the existing `from agent.tool_result_audit import (...)` block and `mask_secrets` from `agent.secrets_masker`.
- In `_emit_tool_result` (`:498-505`) test `len(text) > TOOL_RESULT_MAX_CHARS` and log `mask_secrets(text)[:TOOL_RESULT_MAX_CHARS]` with the format above instead of the raw `text`; the `emit_tool_result` display calls stay byte-identical.

### Method
- Keep the display threshold comment as the WHY of the constant's use here: results longer than the cap show as line and char counts, and the log carries only the masked excerpt.

### Details
- `rg "_TOOL_RESULT_MAX_CHARS" scripts tests` must report nothing afterwards.
- The docstring of `_emit_tool_result` stays a one-line summary; update it to say the log line is masked and capped.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: in `TestLongResultDisplay`, replace the full-text assertion (`:2323`) with a capturing-handler assertion of the masked, capped line, add `test_long_result_log_line_is_masked_and_capped` (new) and `test_log_masks_a_token_that_straddles_the_cap` (new), and keep the display-summary pin and `test_short_result_is_emitted_verbatim`.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py -q -k LongResultDisplay`.

## Compatibility considerations
N/A: the CLI display is unchanged; only the log line content changes, and no test or docs page outside the rewritten pin and document 4 asserts its text.

## Security considerations
- Removes the unmasked, unbounded tool-result log line (the latent exposure behind the startuprev003 decision). A secret with no pattern shape inside the capped excerpt still ships; the docs sentence of document 4 keeps that residual gap.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_result_audit.py -q`.
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` on the changed `scripts/` lines (the masked-line tests cover them).

## Completion criteria
- With a capturing handler, a result with a registered-pattern secret logs `***MASKED***` and never the secret, the excerpt is at most `TOOL_RESULT_MAX_CHARS` characters, and a JWT straddling the cap leaves no unmasked segment (AC-1); both call sites read the shared constant (AC-2); display pins stay green (AC-3).

## Out of Scope
- The constant definition (document 1), the docs sentences (document 4), the logger-port decision, secrets-masker pattern policy, and attaching a redaction filter process-wide.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite `_emit_tool_result` to log the masked, capped line and read the shared constant | Completed | 20261222-195718 | 20261222-195718 | Files: scripts/agent/tool_runner.py, tests/agent/test_tool_runner.py |
| 2 | Rewrite the `TestLongResultDisplay` log pin and add the masked, capped and straddling-token tests | Completed | 20261222-195718 | 20261222-195718 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-195718 | 20261222-195718 | full suite + diff-cover pass; targeted test_tool_runner 128 passed; mypy/lint-imports/bandit/check_docstrings clean; docs checker No issues; gates: only expected detect_stale_references on the procedure itself (deleted symbol it describes) |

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
- **Requirement ID**: `REQ-001` (masked and capped log line), `REQ-003` (capturing-handler test), `REQ-005` (display unchanged)
- **Source issue**: issues/20261221-025650_mcpcallrev002_tool-result-full-log.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-110131_mcpcallrev002_tool-result-full-log.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171256
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`

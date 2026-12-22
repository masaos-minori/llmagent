## Goal
Update the three tool-result bullets of `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (`:75-77`) so they describe the capped, masked emitter instead of the unmasked pass-through (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Document 2 lands first (earlier `seq`); the bullets describe the state it creates.
- Adversarial correction recorded in the Plan (Step 3a): the bullet "Why tool results are not regex-masked" (`:77`) also becomes false, because the log copy is masked independently of the copy the LLM receives, so it is rewritten too. The Plan's earlier pointer to a `:100` description of the pattern scope does not exist; the sentence names `agent.secrets_masker` instead of restating the patterns.
- Overlap with the startuprev003 plan on this page is judged compatible in the Plan: it adds a decision subsection and does not touch these bullets.

## Design decisions
- State the posture once: `_emit_tool_result` logs a masked excerpt capped at `TOOL_RESULT_MAX_CHARS` and never the full text; the LLM still receives the unmasked result.
- Keep the residual gap: a secret with no pattern shape inside the capped excerpt is still logged.

## Alternatives considered
N/A: documentation-only wording change for the chosen route.

## Implementation
### Target file
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Procedure
- Rewrite the `Tool-result pass-through` bullet (`:75`): the emitter logs the pattern-masked excerpt capped at the shared constant; the registered-secret and Bearer filter still applies on top.
- Rewrite the `Residual gap` bullet (`:76`): an unregistered secret that no `agent.secrets_masker` pattern recognizes, inside the capped excerpt, is still written unmasked.
- Rewrite the `Why tool results are not regex-masked` bullet (`:77`) to the reason it now has: the LLM copy is never masked, only the logged copy is.

### Method
- Edit the three bullets in place; keep the bullet labels' style and the `Extending coverage` bullet unchanged.

### Details
- Do not add a new section or restate the masking patterns; name `agent.secrets_masker` only.

## Compatibility considerations
N/A: docs prose only; no test pins the wording (`rg` over `tests/` found none).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py`; sentence check against the emitter in `scripts/agent/tool_runner.py`.

## Completion criteria
- The three bullets state the capped, masked posture, keep the residual gap accurate, and no longer say tool results are unmasked in the log path (AC-4); the agent docs checker reports "No issues found".

## Out of Scope
- Code and tests (documents 1 and 2) and the logger-port decision record.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the three tool-result bullets (pass-through, residual gap, why not regex-masked) | Completed | 20261222-195718 | 20261222-195718 | Files: docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`, `check_docs_consistency.py --domain agent`, `tools/run_validation_gates.py`) | Completed | 20261222-195718 | 20261222-195718 | full suite + diff-cover pass; targeted test_tool_runner 128 passed; mypy/lint-imports/bandit/check_docstrings clean; docs checker No issues; gates: only expected detect_stale_references on the procedure itself (deleted symbol it describes) |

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
- **Requirement ID**: `REQ-004` (docs state the capped, masked posture)
- **Source issue**: issues/20261221-025650_mcpcallrev002_tool-result-full-log.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-110131_mcpcallrev002_tool-result-full-log.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171256
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

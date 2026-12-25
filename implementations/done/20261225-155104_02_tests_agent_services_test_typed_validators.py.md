## Goal
Pin the new cap with four refusal and acceptance tests (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- Appends one class after `TestLLMBudgetValidators`; no existing class changes.

## Assumptions
- Evidence checked at HEAD `f35b38f89` with Read and `rg`. The shipped deployment values are `llm_max_tokens = 4096` and `llm_context_window_tokens = 32768` (`config/agent.toml:125,133`).
- Procedure order: validators, tests, the decision doc, then the generated block; each row depends on the earlier ones.

## Design decisions
- Tests build `LLMConfig(...)` and call `validate_llm_max_tokens` / `validate_llm_context_window_tokens` directly, as `TestLLMBudgetValidators` does.

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`tests/agent/services/test_typed_validators.py`

### Procedure
1. Add `TestLLMMaxTokensCap` (new) after `TestLLMBudgetValidators`.
2. Add `test_max_tokens_at_the_window_passes` (new) (4096 vs 4096), `test_max_tokens_above_the_window_raises_with_limit` (new) (4097 vs 4096, match `llm_max_tokens must be <= 4096, got 4097`), `test_unset_window_skips_the_cap` (new), and `test_malformed_window_is_refused_by_its_own_rule` (new) (the window rule raises, not the cap).
3. Run the mutation: change the helper comparison to `>=`, confirm the boundary pin fails, restore.

### Method
Edit tool; append the class; keep one assertion focus per def.

### Details
- Restore the production file after the mutation and confirm `git diff` shows only the intended cap change.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_typed_validators.py -q`; ruff and format on the file; `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- The four tests pass unchanged and the boundary pin fails under the mutation.

## Out of Scope
Removing any suppression marker, fixing the findings behind them, `tests/` suppression edits, and every file other than the target (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the target as described in Implementation > Procedure | Completed | 2026-12-25 | 2026-12-25 | Implemented per procedure; ruff, mypy clean; tests/agent 5918 passed; mutation check fails the boundary pin |
| 2 | Run the validation plan | Completed | 2026-12-25 | 2026-12-25 | validation plan run |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-111442_agentcfg001_config-upper-bound-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-233626_agentcfg001_config-upper-bound-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-155104
- **Related target files**: `tests/agent/services/test_typed_validators.py`

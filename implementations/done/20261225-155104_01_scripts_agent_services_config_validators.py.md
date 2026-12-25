## Goal
Add `_require_at_most` (new) and cap `llm_max_tokens` at a configured `llm_context_window_tokens` (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Edits the helper block and `validate_llm_max_tokens` only.

## Assumptions
- Evidence checked at HEAD `f35b38f89` with Read and `rg`. The shipped deployment values are `llm_max_tokens = 4096` and `llm_context_window_tokens = 32768` (`config/agent.toml:125,133`).
- Procedure order: validators, tests, the decision doc, then the generated block; each row depends on the earlier ones.

## Design decisions
- The cap reads the raw `cfg.llm_context_window_tokens` and applies only to a plain positive `int` (`bool` excluded; a non-positive window is left to the window's own rule, because `LLMConfig` validators run in registry order and the cap would otherwise preempt the window message), so a malformed window is still refused by `validate_llm_context_window_tokens` (Plan Design item 2). A `None` window skips the cap (Design item 3).

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
1. Insert `_require_at_most(name, value, maximum)` after `_require_positive`, raising `ValueError(f"{name} must be <= {maximum}, got {value}")` when `value > maximum`.
2. In `validate_llm_max_tokens` keep the `_require_at_least(..., 1)` call, then cap against the window.
3. Update the docstring to: Validate that llm_max_tokens is at least 1 and, when llm_context_window_tokens is a configured int, at most that window.
4. Run the quick checks, then the full `tests/agent` run (existing fixtures may build an `LLMConfig` whose max tokens exceed its window; if one does, report it instead of changing the cap).

### Method
Edit tool; keep the helper signature `(name, value, maximum)` mirroring `_require_at_least`.

### Details
- Cap code: `window = cfg.llm_context_window_tokens`, then `if isinstance(window, int) and not isinstance(window, bool): _require_at_most("llm_max_tokens", max_tokens, window)`, where `max_tokens` is the `strict_int` result already computed.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` on the file; `uv run pytest tests/agent/services -q`.

## Completion criteria
- `llm_max_tokens == window` passes, `window + 1` raises with the numeric limit, a `None` window skips, and the existing pins pass.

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-111442_agentcfg001_config-upper-bound-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-233626_agentcfg001_config-upper-bound-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-155104
- **Related target files**: `scripts/agent/services/config_validators.py`

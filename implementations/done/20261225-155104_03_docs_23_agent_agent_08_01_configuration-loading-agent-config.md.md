## Goal
Record the `llm_max_tokens` ceiling and the numeric guard ceilings decision (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit
- Adds two short blocks after the "LLM and context" table; no table row changes.

## Assumptions
- Evidence checked at HEAD `f35b38f89` with Read and `rg`. The shipped deployment values are `llm_max_tokens = 4096` and `llm_context_window_tokens = 32768` (`config/agent.toml:125,133`).
- Procedure order: validators, tests, the decision doc, then the generated block; each row depends on the earlier ones.

## Design decisions
- The decision record states, per family, bounded (`llm_max_tokens`), already bounded elsewhere (`llm_response_reserve_tokens`, `memory_max_content_chars`, `memory_embed_dim`), or deliberately unbounded with the reason, taken from the Plan Design table.

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
1. After the LLM and context table add a ceiling note: `llm_max_tokens` must not exceed a configured `llm_context_window_tokens`; the limit source is that deployment value; operators who set `llm_max_tokens` above their window must lower it before the upgrade, and a hot reload that exceeds the startup window fails as a refused reload.
2. Add a `Numeric guard ceilings` subsection listing the families and reasons.

### Method
Edit tool; English text; no new heading level beyond `####`.

### Details
- Keep the family list to the Plan Design table: loop guards, truncation caps, timeouts and delays, retrieval and retention tuning are unbounded because a larger value only weakens a bound or costs latency, and no external contract exists.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The note and the subsection exist and the docs gates pass.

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-111442_agentcfg001_config-upper-bound-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-233626_agentcfg001_config-upper-bound-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-155104
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

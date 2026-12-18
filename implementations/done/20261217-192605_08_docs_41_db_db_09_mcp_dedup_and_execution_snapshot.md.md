## Goal
- State the agent-side range next to the dedup-side range and keep the two keys distinct (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence in the Configuration section after the sentence that names the agent-side key.

## Assumptions
- Owner decision recorded in the Issue (2026-12-16) and taken here: the agent configuration dataclass owns the default; the builder carries no second literal; the engine default is removed; the range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`. Execution preconditions: the flowrev007 procedures are executed first (they add engine constructions to the engine test that this sweep must see). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests, then 03 with its companion tests, then 05 with its companion tests (sweep every construction present at that time with `rg "WorkflowEngine\("`), then 07 and 08 (docs); one commit.
- Step 3a re-run at HEAD: the engine constant and default, the dataclass default, the builder literal fallback, the grant-TTL range rule and the 40 engine test lines are as the Plan lists them. Overlap judgments (Step 2): the flowrev002, 006, 007, 008 and 019 Plans edit other regions of the engine module and its test; the other flowrev Plans do not touch the config files; compatible, locate by symbol and by content.
- Reload trace (from the Plan): a reload candidate is built through the same production validator, no code assigns the live value and the engine copies it once at construction, so the key stays restart-only.


## Design decisions
- Intent-level wording only.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure
1. Add the sentence. 2. Run the docs gates.

### Method
- The sentence says the agent-side key accepts the same range, is validated by the Agent's production config validator and is a separate knob.

### Details
- No duplicate of the dedup table.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_docs_japanese.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The section states the agent-side range (`REQ-005`).

## Out of Scope
- The dedup-side text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sentence | Completed | 20261218-183348 | 20261218-183348 | One sentence added after the sentence naming the agent-side key: same range 1..1440, validated by the Agent's production config validator, separate knob from the dedup key. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261218-183348 | 20261218-183348 | Checkers green. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-135117_flowrev017_single-pending-timeout-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-205819_flowrev017_single-pending-timeout-default.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192605
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

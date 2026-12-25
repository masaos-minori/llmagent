## Goal
- Update `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` so the retry rules and the Task Status Transitions table state that a conversation-persistence failure is terminal for the turn and how the task row and turn result record it (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified this cycle at HEAD `c0fee9eb4` (the page gained content after the Plan's evidence revision via commit `c0fee9eb4`; anchors re-checked by reading): the Task Status Transitions table spans `:78-84` — the `failed` row (stage re-raised by the engine) at `:81`, the engine `halted` row (retries exhausted / deadline / side effect) at `:82`, the adapter `halted` rows at `:83-84`, with the turn-entry row stating the turn result carries `error_kind` `workflow_halted` (`:84`); the retry-rules paragraph sits at `:125` ("All `plan`/`execute`/`verify` stages go through the same retry loop function..."). The Plan's `:81`/`:84`/`:125` anchors are content-valid.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.
- Documentation is the last document in `seq` order so it describes the implemented behavior of documents seq 01-03, not a proposal.

## Design decisions
- Content fixed by the Plan's Documentation Impact: add the terminal rule to the retry description; record that an execute-stage persistence failure leaves the task `failed`, and a turn-entry persistence failure leaves it `halted` while the turn's `error_kind` is `persistence`, not `workflow_halted` (Decision D-1).

## Alternatives considered
- N/A: documentation content fixed by the frozen Plan.

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Procedure
1. In the retry-rules paragraph (`:125`), append the terminal rule: a stage that raised `ConversationPersistenceError` is re-raised by the engine before retry classification — it is never retried, whatever `retry_on` contains, because the persistence boundary has already compensated the turn and a retry would run on the restored history (`REQ-005`).
2. In the Task Status Transitions table: extend the `failed` row (`:81`) so its example list covers a persisted-write failure re-raised by the engine (execute-stage persistence failure ends `failed`), and amend the turn-entry row (`:84`) to distinguish `ConversationPersistenceError`: the status stays `halted` (best-effort write kept, Decision D-1) but the turn result carries `error_kind` `persistence`; non-persistence turn-entry failures keep `workflow_halted`.
3. Keep the `halted` semantics of the other rows (`:82-83`) unchanged (`REQ-004` behavior parity) and preserve the table's existing column format.

### Method
- Two or three sentence-level Edit insertions inside existing paragraph/table rows; no new section, no reflow of unrelated rows.

### Details
- The `error_kind` value recorded on the attempt row by `_call_stage` stays `exception` (Plan Design: engine writes `failed` once); the `persistence` kind names the turn result reported to the caller — the page must not conflate the two.

## Compatibility considerations
- The page's existing statements that every failure kind in `retry_on` is retried and that turn-entry failures report `workflow_halted` are corrected, matching the implemented behavior (Plan row 6 Reason). `docs/00_governance/governance_01_documentation-policy.md` gates apply; the page already carries claim/Reason columns — keep that style.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit (documentation rows only).

## Validation plan
- `uv run python tools/run_validation_gates.py` passes, including the documentation checks (`AC-6`; row's `N/A: documentation gates` validation line).
- Manual read-back: the retry paragraph and both table rows state the terminal rule and the `persistence` vs `workflow_halted` distinction (`AC-6`).

## Completion criteria
- The page states the terminal rule, the execute-stage `failed` outcome, and the turn-entry `halted` + `error_kind persistence` outcome, and the documentation gates pass.

## Out of Scope
- All code and test files (documents seq 01-04), `retry_policy` settings documentation (`retry_on` values unchanged), and other pages under `docs/23_agent/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the retry-rules paragraph and the two Task Status Transitions table rows (`REQ-005`) | Completed | 20261225-122610 | 20261225-122640 | Cycle anchors at `c0fee9eb4`: table `:78-84` (`failed` row `:81`, turn-entry row `:84`), retry paragraph `:125` Three sentence-level edits applied: retry bullet 'Persistence failures are terminal ...' inserted after the retry_on bullet (now :132); failed-row example list extended with the ConversationPersistenceError re-raise (attempt row still kind exception, no conflation); turn-entry row extended with the halted + error_kind persistence vs workflow_halted distinction. Other rows and column format untouched. Verified against implementation: orchestrator.py:207 sets error_kind persistence for the re-raised boundary error |
| 2 | Run `uv run python tools/run_validation_gates.py` and the documentation read-back (`AC-6`) | Completed | 20261225-122640 | 20261225-122715 | run_validation_gates.py: no Fail rows (documentation checks included); read-back: table rows :81/:84 and retry bullet :132 state the terminal rule and the persistence vs workflow_halted distinction. End-of-batch full-suite run follows at batch close per batch mode |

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
- **Requirement ID**: `REQ-005` (documentation of the terminal rule)
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-104104
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

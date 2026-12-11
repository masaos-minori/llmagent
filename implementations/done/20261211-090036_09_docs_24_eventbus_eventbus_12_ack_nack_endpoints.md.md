## Goal
Document the NACK/promotion transaction boundary and the post-commit promotion-failure error classification on the ACK/NACK endpoint page (`REQ-003` recovery semantics, `REQ-004` documentation).

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only edit (Plan Phase 5). It should land with or after the code/test phases so it describes implemented and test-pinned behavior (`implementations/20261211-090036_01_scripts_eventbus_dlq.py.md` companions prove it).

## Assumptions
- The page currently states the boundary partially: the promotion note at `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md:80` says "a NACK never fails on a DLQ file write" and outbox failures are recorded on the outbox row, but it does not classify the post-commit promotion-failure server error or the sweep repair (`AC-5` gap); evidence verified at the Plan's `Evidence revision` and unchanged since.
- The behavior to document is asserted, not redesigned (Plan Assumptions): `nack_event` commits in its own transaction (`scripts/eventbus/delivery_repo.py:244`); a promotion failure raised from `_nack_and_promote` (`scripts/eventbus/ack_route.py:169-215`) surfaces as a server error while the NACK stays committed; `sweep_orphans` and `process_outbox` repair the two failure windows.

## Design decisions
- Extend the existing promotion-note paragraph rather than add a table row: the scenario table at `:70-78` maps client-visible request outcomes, while this is a failure-semantics statement about the transaction boundary.

## Alternatives considered
- N/A: the Plan fixes the target (promotion-note area `:40-80`); no alternative page structure was proposed.

## Implementation
### Target file
`docs/24_eventbus/eventbus_12_ack_nack_endpoints.md`

### Procedure
1. Extend the promotion-note paragraph after the outcome table (`docs/24_eventbus/eventbus_12_ack_nack_endpoints.md:80`): the NACK commits in its own transaction; if DLQ promotion fails after that commit the route returns a server error while the committed NACK state (failure count, attempt key) is kept; the background sweep repairs the promotion (orphan re-evaluation and outbox re-drive); a repeated NACK with the same attempt key during recovery stays a no-op.

### Method
One added passage in the existing paragraph; terminology mirrors `docs/24_eventbus/eventbus_03_dlq_operations.md` (sweep, outbox, reconciliation).

### Details
- No new response codes are documented: the server error is the existing FastAPI 500 behavior the REQ-003 tests assert (Plan Assumptions).
- Do not name internal function symbols beyond what the page already references; keep the page at behavior level.

## Compatibility considerations
- Consistency partner page is `docs/24_eventbus/eventbus_03_dlq_operations.md` (seq 06 document); `tools/check_docs_consistency.py --domain eventbus` cross-checks both.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; error classification documented |
| `uv run python tools/run_validation_gates.py` | Applicable gates Pass |

## Completion criteria
- The page states the committed-NACK boundary, the post-commit promotion-failure classification (server error, state kept), sweep repair, and the repeated-key no-op during recovery, and `tools/check_docs_consistency.py --domain eventbus` exits 0 (`AC-3`, `AC-5`).

## Out of Scope
- Any change to the outcome table semantics, the idempotency-key contract, or NACK route behavior; the tests proving recovery (seq 01 document companions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the promotion-note paragraph per Procedure 1 | Completed | 20261211-104409 | 20261211-104409 | promotion-note paragraph extended with transaction-boundary passage |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-104409 | 20261211-104447 | check_docs_* exit 0; gates Pass |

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
- **Requirement ID**: `REQ-003` (post-NACK promotion-failure semantics) and `REQ-004` (transaction boundary documentation)
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md`

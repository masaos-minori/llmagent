## Goal
Let `TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery` tolerate a scheduling stall longer than 1 s (`REQ-005`) and record characterization and mechanism (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/shared/test_mcp_dedup_concurrency.py` only; `scripts/shared/mcp_dedup_claim.py` MUST NOT change.

## Assumptions
- Mechanism: the loop renews every 0.2 s against a 1 s lease (`tests/shared/test_mcp_dedup_concurrency.py:214-217`); `renew_lease` raises `DedupLeaseConflict` when `lease_expires_epoch <= now` (`scripts/shared/mcp_dedup_claim.py:236-262`), so a stall above 1 s between two renewals fails the node. Label: `Strongly implied by code`; the single earlier failure is a session record (Plan UNK-03, `Needs confirmation`).
- `LEASE_SECONDS = 2` exists in the module (`:43`) and 2 s is inside the store's accepted range because other tests already use it; confirm by running the module.

## Design decisions
- Use `LEASE_SECONDS` for this node only; keep `SHORT_LEASE_SECONDS` for the other tests of the class.
- Keep the loop length at lease plus 0.6 s, so the final assertion still runs after the original lease window.

## Alternatives considered
- Shortening the renewal period: raises load and does not widen the stall margin; rejected.
- Passing `now_epoch` to `renew_lease`: `try_acquire_execution` has no clock parameter, so the acquire would still use the wall clock; rejected.

## Implementation
### Target file
`tests/shared/test_mcp_dedup_concurrency.py`

### Procedure
1. Characterize with `--rerun-alone`; record the label.
2. In the node (`:204-224`) change the `_open_store(..., lease_seconds=SHORT_LEASE_SECONDS)` argument and the loop deadline to use `LEASE_SECONDS`.

### Method
- `lease_seconds=LEASE_SECONDS` and `deadline = time.time() + LEASE_SECONDS + 0.6`.

### Details
- The docstring gains one clause: the 2 s lease lets the loop survive a stall of up to 1.8 s between renewals.
- Runtime of the node rises by about 1 s.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test-only change; no runtime, credential or trust-boundary effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup_concurrency.py -p no:randomly -q`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file.

## Completion criteria
- The node uses a lease of at least 2 s and still asserts `in_progress` after the original lease window.
- `scripts/shared/mcp_dedup_claim.py` is unchanged.

## Out of Scope
- `test_expired_lease_only_reconciles_never_grants` and the other `SHORT_LEASE_SECONDS` users; the five-run series.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize `test_heartbeat_blocks_stale_recovery` with `--rerun-alone`; record the label | Completed | 20261217-111727 | 20261217-111727 |  |
| 2 | Open the store with `LEASE_SECONDS` in the node and size the loop from it | Completed | 20261217-111727 | 20261217-111727 |  |
| 3 | Run the targeted validation commands and ruff/mypy on the file | Completed | 20261217-111727 | 20261217-111727 |  |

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
- **Requirement ID**: `REQ-005`, `REQ-001`
- **Source issue**: issues/done/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-100628_flaky001_flaky-full-suite-nodes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102731
- **Related target files**: `tests/shared/test_mcp_dedup_concurrency.py`

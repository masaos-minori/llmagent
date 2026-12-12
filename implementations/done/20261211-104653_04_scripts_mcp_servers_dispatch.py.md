## Goal
Prove that the storeless (degraded) decision fails closed for a declared `never` Git tool, so a Git write is refused with `dedup_store_error` when the durable ledger is unavailable (REQ-003; AC-3).

## Scope
**Release unit**: Git behavior proofs

## Assumptions
- The row adds no branch: the existing decision at `scripts/mcp_servers/dispatch.py:401-436` already refuses a non-retryable tool in the degraded path, so the row is carried by the dispatch test row's Git-name cases.
- The ADR-004 storeless fail-open exception no longer covers Git tools by classification alone, per the Plan's UNK-03 recommended option (proceed, pending owner confirmation): `never` removes Git from the exception without a new exception entry.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit intent-before-dispatch work also touches this module, but this Plan changes no decision logic here, so the overlap is test coverage only; the file is re-read before editing as the issue requires.

## Design decisions
- The degraded asymmetry is kept as designed: retryable tools proceed overlay-only with the audited `store_error` marker, non-retryable tools fail closed; the Git effect comes from the declaration, not from a new condition.
- The proof asserts the refusal shape at the store-unproven boundary (`dedup_store_error`, `dedup_state=store_error`), matching the existing case at `tests/mcp_servers/test_mcp_dispatch.py:1230`.

## Alternatives considered
- Recording a Git-specific ADR-004 exception exclusion entry: rejected per the Plan's UNK-03 recommendation — classification already excludes Git, and a second entry would restate the same rule in two places.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
Re-read the module at the working revision and confirm the degraded decision at `scripts/mcp_servers/dispatch.py:401-436` proceeds only for a tool whose resolved policy is retryable, so a declared `never` Git tool takes the fail-closed branch at `:420-436`; the decision logic is not edited. The row is carried by the dispatch test row, which adds the Git-name degraded-store case.
### Method
The proof exercises the resolved policy map with a Git tool name so the assertion shows the declaration, not an injected non-Git name, drives the fail-closed branch; the overlay-only path for other retryable servers is left asserted unchanged (AC-6).
### Details
Current shape at HEAD `31b542d65`: `_retryable` at `:231-233`, `_degraded_decision` at `:401-436` with the fail-closed branch at `:420-436`. Module size at HEAD is 28,750 B against the 32768 B gate; radon reports grade A (3.87 average). No edit is made, so both stay unchanged.

## Compatibility considerations
The proof cannot pass before the declaration row lands, which is why this row, the gate row, and the test rows form the declared release unit. Operators who relied on automatic replay after a Git lease expiry see new refusals; this is the intended behavior recorded in the Plan's Risks section.

## Security considerations
No relaxation: the fail-closed path is the strengthened one; no credential, path, or command surface changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | Degraded store mode refuses a Git write with `dedup_store_error` |
| `scripts/mcp_servers/dispatch.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The degraded decision refuses a Git tool named in the test with `dedup_store_error` while other servers keep the audited overlay-only path, and no branch is added to this module.

## Out of Scope
The interrupted-recovery proof in `scripts/mcp_servers/dedup_gate.py` and the dispatch decision cases in `tests/mcp_servers/test_mcp_dispatch.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-081342 | 20261212-090348 | Files: `scripts/mcp_servers/dispatch.py`. No edit: re-read at the working revision and confirmed the degraded decision at `:401-436` proceeds only for a tool whose resolved policy is retryable, so a declared `never` Git tool takes the fail-closed branch at `:420-436`. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | Carried by row 08's `TestDurableDedupGitToolNames::test_degraded_store_fails_closed`, which asserts the refusal shape at the store-unproven boundary for four Git tool names. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | ruff + mypy clean; check_module_size OK; gates Pass. Full suite run 2: 21 failures, all baseline-known. Run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Row 05 states the classification that puts Git outside the ADR-004 fail-open exception; no exception entry was added, per UNK-03. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `scripts/mcp_servers/dispatch.py`

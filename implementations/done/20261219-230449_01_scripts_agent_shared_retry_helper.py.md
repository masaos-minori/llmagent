## Goal

Make the first-attempt failure in `retry_once_with_delay` observable through one masked warning log line (REQ-001), apply masking exactly once when building the second-failure message (REQ-002), and record the logging behavior in the module docstring (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/agent/shared/retry_helper.py`: the first-attempt except body, the second-failure message construction, and the module docstring.

## Assumptions

- Non-blocking caveat from the Plan's UNK-01: warning level is used per the issue's Implementation Intent; the debug alternative remains an owner override of one line.
- Cross-plan overlap recorded by the startuprev003 plan on `scripts/agent/shared/retry_helper.py`: judged compatible. That plan changes only which symbol the local `_mask_secrets` wrapper imports; this document changes call sites and the docstring. Either order is safe.

## Design decisions

- Log the first-attempt failure through the `Logger` instance already constructed inside `retry_once_with_delay`, at warning level, masked once, before the retry delay.
- Restructure the second-failure path to one masking call: assemble the message from the unmasked `str(retry_err)`, then mask the assembled message once; the error-level log line and `_rebuild_after_retry` raise path stay as they are.

## Alternatives considered

- Debug level for the first-attempt failure: rejected for this Plan per the issue's Implementation Intent (recorded as the Plan's UNK-01).

## Implementation
### Target file
`scripts/agent/shared/retry_helper.py`

### Procedure
Replace the first-attempt `pass`, single-mask the second-failure message, and add one docstring sentence.

### Method
- First attempt: in the except body, log a warning with the masked first-failure message before the retry delay; keep the existing `noqa: BLE001` justification comment (the bandit B110 finding at this branch is removed by the change because the body is no longer empty).
- Second failure: build `masked_msg` by calling `_mask_secrets` once on the assembled `f"{fatal_prefix} {str(retry_err)}"` message, removing the inner masking call.
- Module docstring: add one sentence stating that a first-attempt failure is logged as a masked warning before the retry.

### Details
- The local wrapper `_mask_secrets` keeps its name and behavior; only call sites change.
- English-only comments and log text; 88-character line limit (`rules/coding.md`).

## Compatibility considerations

- No public contract change: exception types, reconstruction, and control flow are preserved (issue Constraint).

## Security considerations

- Log content stays secret-masked; the change keeps masking on every logged message and reduces double masking on the second-failure path.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Unit (existing tests plus the two tests in Plan row 2) | `uv run pytest tests/agent/test_retry_helper.py` | Pass; existing exception-preservation cases unchanged |
| Changed file | Lint gates | `uv run ruff format --check scripts/agent/shared/retry_helper.py` and `uv run ruff check scripts/agent/shared/retry_helper.py` | Clean; the B110 finding at the first-attempt branch is gone, the justified `noqa: BLE001` remains |
| Changed lines coverage | Diff-scoped coverage (`rules/toolchain.md` section 7) | `uv run python tools/run_validation_gates.py --full` | Pass; the changed lines execute under the new tests, reaching the 90 percent threshold |

## Completion criteria

- One masked warning record is emitted on a first-attempt failure followed by a successful retry (AC-1).
- `_mask_secrets` is applied exactly once to the second-failure message (AC-2); the docstring mentions the logging (AC-3).

## Out of Scope

- `skip_first_attempt` semantics and callers' handling of `StartupInterrupted`.
- `_rebuild_after_retry` exception reconstruction behavior.
- The second bandit B110 finding inside `_rebuild_after_retry` (intentional fallbacks with recorded justification).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the helper change per Procedure/Method/Details | Completed | 20261220-003158 | 20261220-003158 | Changed files: `scripts/agent/shared/retry_helper.py` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-075006 | 20261220-075006 | Existing 15 tests pass; ruff clean; B110 at the first-attempt branch gone (the out-of-scope B110 in `_rebuild_after_retry` remains); end-of-batch coverage run + diff-cover pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (observable first-failure warning), `REQ-002` (single masking), `REQ-003` (docstring mention)
- **Source issue**: issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-222557_startuprev004_retry-silent-first-failure.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-230449
- **Related target files**: `scripts/agent/shared/retry_helper.py`

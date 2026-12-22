## Goal

Add the naming clause to the `created_epoch_for` docstring produced by plan 002: scope the no-new-handle claim to the function, name the reused handle (`_control_store`), and identify its origin as the dispatcher's process handle injected by `run_http` (REQ-001, function-scoped claim; REQ-002, handle and origin named; REQ-003, wording survives either handle-count outcome; REQ-004, no behavior change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-01 proceeds with the plan's recommended owner decision: the function docstring states the function-local fact and names `_control_store` with its injected origin in one clause; the process-level single-handle statement stays in the module docstring, which plan 002 owns (no duplication).
- Memo-order execution (Plan Design): plan 002's procedure (`implementations/20261222-104835_01_scripts_mcp_servers_control_api.py.md`, Method) has already rewritten this docstring to "reads through the handle injected by `configure_control`; the module never opens a store handle". This document edits that paragraph in place; it does not restate the module docstring or the handle-count decision (Plan Out-of-Scope).
- The handle-count decision is not reopened here: single injected handle per plan 002 is the frozen route; the two-handle override path is recorded in the Plan Assumptions and the wording below remains true under it.

## Design decisions

- Final wording shape (Plan Implementation Intent, surviving both outcomes): the function reads through the process's single dedup store handle — the dispatcher's handle injected into the module by `run_http` and held as `_control_store` — and opens no handle of its own. Naming the origin (dispatcher via `run_http`, `scripts/mcp_servers/dispatch.py:255-262` accessor) replaces the Issue's literal "names both process handles", which cannot hold once 002 collapses the process to one handle (Plan constraint reconciliation).
- Only the two claim sentences change: the summary line ("The row's creation time, read through ...") and the closing sentence ("It never opens a second store handle.", `scripts/mcp_servers/control_api.py:125`); the middle sentence about the None outcome and the reconciler binding (Plan D-3) stays verbatim.

## Alternatives considered
N/A: the UNK-01 override (full process statement inside the function docstring) was rejected as duplicating the module docstring plan 002 owns.

## Implementation
### Target file
`scripts/mcp_servers/control_api.py`

### Procedure
Rewrite two sentences of one function docstring; no executable line changes.

### Method
- In `created_epoch_for`'s docstring (`scripts/mcp_servers/control_api.py:120-126`, as rewritten by plan 002's procedure), restate the summary line so the value is read through the process's single dedup store handle held as `_control_store` (REQ-001; REQ-002).
- Replace the closing claim sentence with the scoped form: the function opens no handle of its own; the handle it reads is the dispatcher's handle injected into the module by `run_http` (REQ-001; REQ-002; REQ-003).

### Details
- Under a hypothetical two-handle owner override the same shape reads "the function reuses the module's handle and never opens a third one" (Plan Implementation Intent); this document implements the 002-route wording (Plan Assumptions).
- The module docstring's import-boundary sentence (`scripts/mcp_servers/control_api.py:9-10`) stays verbatim (REQ-004).

## Compatibility considerations

- No test or docs page pins this wording: `rg "second store handle" tests/ docs/ scripts/` finds only the source line being rewritten (Plan Pins, re-verified this run); `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84` (one held connection per store instance) stays accurate without edit (Plan Documentation Impact).
- Same-file overlap with plan 002's procedure is by construction: this document edits the paragraph that procedure produces (Plan Design); plan 001 and 003/004 procedures do not touch this file.
- Coverage without new tests: the changed lines execute on the `created_epoch_for` call path exercised by `tests/mcp_servers/test_call_state_api.py:397-398` (Plan Coverage).

## Security considerations
N/A: docstring text only; no token or path material.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `git add -N scripts/mcp_servers/control_api.py && uv run python tools/run_validation_gates.py` — ruff clean, `check_docstrings.py` reports no new violation (Plan Validation plan row 1).
- `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` — diff-cover reaches `--fail-under=90` on the changed docstring lines; uncovered lines reported, not suppressed (Plan Tests).
- Read check: compare `created_epoch_for` and the module docstring after 002's rewrite — no contradiction (Plan Validation plan row 3, AC-2/AC-3).

## Completion criteria

- AC-1 to AC-4 hold: no unscoped process-level sentence remains, `_control_store` and its injected origin are named, the wording stays true under either handle-count outcome, and no executable line changed.

## Out of Scope

- The handle-count decision and module docstring (plan 002), `configure_control`'s signature, and any test changes (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-162743 | 20261222-162743 | Edits the paragraph plan 002's procedure produces |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162743 | 20261222-162743 | Includes the --full diff-cover expectation gates pass; tests/mcp_servers 4851 passed; lint-imports 10 kept; docstring only |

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
- **Requirement ID**: REQ-001 (function-scoped claim), REQ-002 (names `_control_store` and its injected origin), REQ-003 (wording survives either outcome), REQ-004 (no behavior change)
- **Source issue**: `issues/done/20261221-035106_mcpstartrev005_control-handle-docstring-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-140325_mcpstartrev005_control-handle-docstring-claim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110740
- **Related target files**: `scripts/mcp_servers/control_api.py`

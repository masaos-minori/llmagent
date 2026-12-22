## Goal
- Update the pinned governance line number in `_PROTECTED_DOCS_LINES` after the ledger edit shifts the SHARED-003 line (`REQ-005`: pinned ledger line follows the ledger).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one tuple and its comment in `_PROTECTED_DOCS_LINES` of `tests/tools/test_check_docs_consistency_checks.py`.
- Out of scope: see the Out of Scope section.

## Assumptions
- Depends on the ledger procedure of this Plan (seq 01): run it first, and use the line number it reports (expected `151`: the AGENT-001 block of 20 lines is removed and every other edit stays inside one line).
- Overlap judgment (Step 2): the docchk001 Plan's procedure appends new test functions at the end of this file; this document edits only the tuple near `_PROTECTED_DOCS_LINES`. The two are compatible and may be applied in either order; the working tree may already hold the docchk001 additions, which this edit leaves untouched.
- Fallout row (Plan Assumptions): a shifted line number is not a behavior change.

## Design decisions
- Recompute the number from the edited ledger (`grep -n`), not from arithmetic alone, and keep the comment accurate to the new history.

## Alternatives considered
- N/A: one number and its comment.

## Implementation
### Target file
`tests/tools/test_check_docs_consistency_checks.py`

### Procedure
1. After seq 01 is applied, run `grep -n "^- \*\*Recommended Action:\*\* Verify the memory-model scope" docs/00_governance/governance_03_issue-and-uncertainty-management.md` and read the first match's line number (expected 151).
2. In `_PROTECTED_DOCS_LINES`, change the governance tuple's number `171` to that value.
3. Replace the two-line comment above the list's first tuple (`# Line numbers track the live documents; the AGENT-001 entry test002 added shifted` / `# every line after it down by 20, so the recorded line moved from 151 to 171.`) with `# Line numbers track the live documents; removing the AGENT-001 entry (overview002)` / `# shifted every line after it up by 20, so the recorded line moved from 171 to 151.`

### Method
- Use `Edit` on the exact old text. Do not change the other three tuples.

### Details
- The loop at `for rel_path, line_no in _PROTECTED_DOCS_LINES` reads the numbered line and asserts the exemption; it needs no change.

## Compatibility considerations
- Other documents' lines in the list (`agent_04_03`, `agent_08_03`, `agent_11_02`) are not edited by this Plan, so their numbers stay.

## Security considerations
- N/A: test constant only.

## Rollback considerations
- N/A: revert the commit (together with seq 01).

## Validation plan
- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` passes.
- `uv run ruff format --check tests/tools/test_check_docs_consistency_checks.py` and `uv run ruff check tests/tools/test_check_docs_consistency_checks.py`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The governance entry of `_PROTECTED_DOCS_LINES` names the SHARED-003 `Recommended Action` line of the edited ledger and the test passes (`REQ-005`).

## Out of Scope
- The new docchk001 tests, any other pinned line, and any production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the pinned line number and its comment | Completed | 20261222-145608 | 20261222-151825 | Starts after the ledger procedure (seq 01) Files: tests/tools/test_check_docs_consistency_checks.py |
| 2 | Run the test file, ruff, and the validation gates (`rules/toolchain.md`) | Completed | 20261222-151825 | 20261222-151825 | test file 40 pass (-m empty, includes repo_scan pin); ruff pass; mypy pass; full suite 20265 pass, 3 failed (eventbus shutdown dlq log, 2x http lifecycle health check) pass alone, unrelated flaky under load; coverage N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-005` (pinned ledger line follows the ledger)
- **Source issue**: issues/20261222-113437_overview002_stale-memory-known-issues.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-125548_overview002_stale-memory-known-issues.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144200
- **Related target files**: `tests/tools/test_check_docs_consistency_checks.py`

## Goal
- Update the quoted mypy scope mentions and command lines in `skills/python-lint-typecheck/workflow.md` so they include the 15 named `tests/agent` top-level files (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
Sequencing: all earlier backlog slices and the `tmagent001`, `tmagent002`, and `tmagent003` Plans freeze before this Plan in the batch and their gate edits land first; the sibling tmagent groups re-measure their own counts when they run, and the `tmagent005` Plan later collapses the individual file entries into the parent directory.

## Design decisions
- Edit the four quoted scope/command spots together; no new sections and no headroom-adding prose.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`
### Procedure
- Append the 15 named `tests/agent` top-level files to each quoted mypy command line and scope mention so all four match the gate places.
### Method
- Same-line token additions only; keep existing line structure.
### Details
- Four quoted spots (lines 38, 43, 55, 173 at cycle time, citation verified 2026-12-25); the file's ceiling headroom is tight, so re-measure after the edit.

## Compatibility considerations
The workflow file is size-gated; adding directory names to existing lines is allowed only while headroom stays positive.

## Security considerations
N/A: gate-scope configuration change; no credential handling or production behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` passes with positive headroom.
- The docs-consistency gate passes in `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every quoted scope in the file names all 15 files and headroom is positive.

## Out of Scope
- Workflow prose beyond the quoted scopes; other skills' files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-173154 | 20261226-173154 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-173154 | 20261226-173154 | end-of-batch full suite 2026-12-26: ========= 21164 passed, 12 skipped, 82 warnings in 1240.42s (0:20:40) ========== (unfiltered serial run, equal to the standing 21164 passed 12 skipped baseline, no new tests in this batch; the filtered gate run over the same tree reported 20915 passed with 261 deselected); the 15 named tests/agent files pytest 410 passed, equal to the HEAD baseline 410 passed (type-only edits); the 15 named files mypy 198 -> 0 errors; primary mypy Success (1398 files, the 15 files now individual gate entries); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-173154 | 20261226-173154 | end-of-batch full suite 2026-12-26: ========= 21164 passed, 12 skipped, 82 warnings in 1240.42s (0:20:40) ========== (unfiltered serial run, equal to the standing 21164 passed 12 skipped baseline, no new tests in this batch; the filtered gate run over the same tree reported 20915 passed with 261 deselected); the 15 named tests/agent files pytest 410 passed, equal to the HEAD baseline 410 passed (type-only edits); the 15 named files mypy 198 -> 0 errors; primary mypy Success (1398 files, the 15 files now individual gate entries); drift, skill-size, suppression and docs gates Pass; scope-quote edits at four quoted places; per the Plan assumption and the tmagent002 UNK-03 compress path the two prose path lists and the Step 6 command point to the full enumeration in the canonical primary mypy command row in rules/toolchain.md section 2, which names all 15 files, so all seven naming places stay semantically identical; the Step 0 table Type check row enumeration was compressed to the same pointer because adding 15 paths to it would have exceeded the ceiling by 98 B; headroom 1822 B stays positive and no ceiling is exceeded; docs-consistency gate Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-003` (source Plan)
- **Source issue**: issues/20261225-203647_tmagent004_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-224353_tmagent004_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-002928
- **Related target files**: `skills/python-lint-typecheck/workflow.md`

## Goal
- Drop the stale `scripts/db/store_impl.py` precedent citation from the `scripts/agent/session_store_repo.py` docstring (REQ-003).

## Scope
**Release unit**: Code and inventory deletion

- In scope: the precedent clause of the docstring line `:62`; nothing else in the file.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 5.
- `docs/00_index.md` task-scope mapping: N/A, code change; no `docs/` file is edited by this procedure.

## Assumptions
- The citation points at a file deleted by Plan row 1 in step 1, so this cleanup lands no earlier than that deletion; the rest of the sentence (the `-> int` contract statement) stays.

## Design decisions
- Delete the clause rather than repoint it: after the deletion there is no precedent file left to cite (REQ-003, dangling-reference rule).

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`scripts/agent/session_store_repo.py`

### Procedure
- At `:62`, remove the clause `precedent: ``scripts/db/store_impl.py```; end the sentence at the contract statement and keep the surrounding parenthetical grammatically correct. Do not change any executable line.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language).

### Details
- HEAD line `:62`: "        ``-> int`` contract; precedent: ``scripts/db/store_impl.py``)."

## Compatibility considerations
- N/A: docstring text only.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` — Pass.
- Citation drift check for the changed lines — no findings.
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- No docstring in `scripts/` cites `scripts/db/store_impl.py`, and the docstring checker passes (AC-003, AC-004).

## Out of Scope
- The deletion of `scripts/db/store_impl.py` itself (Plan row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: scripts/agent/session_store_repo.py (precedent clause removed at :62; sentence now ends at the ``-> int`` contract inside the existing parenthetical; no executable line changed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | check_docstrings Pass; citation drift check — no findings; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-003` (no docstring cites the deleted module)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `scripts/agent/session_store_repo.py`

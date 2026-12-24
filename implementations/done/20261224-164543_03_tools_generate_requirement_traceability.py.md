## Goal
Make the citation pattern match a backticked dot-leading file name.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the change to `tools/generate_requirement_traceability.py` and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- `_PATH_RE` matches nothing for a backticked `.importlinter`.

## Design decisions
- Add one alternative and keep the existing ones.

## Alternatives considered
N/A: small wording or removal change

## Implementation
### Target file
`tools/generate_requirement_traceability.py`

### Procedure
Change `_PATH_RE` and extend its comment.

### Method
Add the alternative `\.[A-Za-z0-9_-]+` inside the capture group of `_PATH_RE`.

### Details
The alternative covers a whole backticked token that starts with a dot. The comment states that such a root file has neither a separator nor a stem.

### Companion test files
- `tests/tools/test_generate_requirement_traceability.py`
  - Procedure: add a test beside `test_a_root_level_file_cited_in_a_phase_is_mapped` whose target row is `.importlinter` and whose phase cites it, asserting the phase number appears in that row.
  - Validation: `uv run pytest tests/tools/test_generate_requirement_traceability.py` fails before the change and passes after it.

## Compatibility considerations
Citations read before are read the same way; consumers look up target-row paths only.

## Security considerations
N/A: no security-relevant behavior

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/tools/test_generate_requirement_traceability.py` passes.
- `uv run mypy tools/generate_requirement_traceability.py` and `uv run ruff check tools/generate_requirement_traceability.py tests/tools/test_generate_requirement_traceability.py` pass.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- A dot-leading name is read as a citation.
- Existing tests pass unchanged.

## Out of Scope
- Other path patterns and the tool's other checks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261224-164613 | 20261224-165506 | target and companion test files per the procedure |
| 2 | Update the companion tests | Completed | 20261224-165506 | 20261224-165506 | new test failed before the change and passes after it |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-165506 | 20261224-165506 | ruff, mypy, run_validation_gates.py, full suite passed; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-002`, `REQ-003`: read a dot-leading name as a citation.
- **Source issue**: issues/20261224-160944_wfpath001_dotfile-step-citation-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-164521_wfpath001_dotfile-step-citation-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-164543
- **Related target files**: `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`

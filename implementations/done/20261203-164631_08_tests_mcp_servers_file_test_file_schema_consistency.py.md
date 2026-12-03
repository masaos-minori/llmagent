## Goal

Correct the stale wire-path note in the schema-consistency module docstring (REQ-006 documentation must
match the tested contract, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- Docstring-only change; the assertions themselves are unchanged.

## Assumptions

- The docstring (lines 13-18) currently records the gap as fact: no validator is registered for the File
  tools, and the handlers build the model from cherry-picked arg keys, so an extra field on
  `POST /v1/call_tool` is ignored at runtime.
- After rows 1-5 land, the registered model path validates the whole `args` dict, so the statement becomes
  false for File tools and must be replaced by the enforced behavior.
- The wire-level assertion itself lives in `tests/mcp_servers/file/test_call_tool_validation.py` (row 7); this
  document changes only the note.
- Cross-plan overlap: none.

## Design decisions

- Keep Group 2 as the model-boundary assertion; the note states the boundary in which each rejection is
  proven, so the two groups do not overlap.

## Alternatives considered

- Moving the Group 2 cases onto the wire: rejected, it would duplicate row 7 and remove the model-boundary
  assertion that `tests/mcp_servers/test_request_contract.py` style coverage relies on.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_schema_consistency.py`

### Procedure

- Replace the "ignored at runtime" clause with the post-change statement: the registered request-model
  validator rejects unknown fields for File tools on `POST /v1/call_tool`, and Group 2 pins the model
  boundary that the wire path now enforces.

### Method

- Reference row 7's module by path in the note so the division between model-boundary and wire-level
  coverage is explicit.

### Details

- N/A beyond the docstring text: no test logic change.

## Compatibility considerations

- N/A: no assertion change, so the existing Group 1 and Group 2 results are unaffected.

## Security considerations

- N/A: documentation of an existing security boundary inside the test module.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria

- The docstring no longer claims that extra fields are ignored on the wire for File tools, and the module
  still passes.

## Out of Scope

- The wire-level tests themselves (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the stale wire-path note in the docstring | Completed | 20261203-180149 | 20261203-180222 | Files: tests/mcp_servers/file/test_file_schema_consistency.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: tests/mcp_servers/file/test_file_schema_consistency.py; fast gates pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (single validation authority), `REQ-006` (documentation matches the tested contract)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `tests/mcp_servers/file/test_file_schema_consistency.py`

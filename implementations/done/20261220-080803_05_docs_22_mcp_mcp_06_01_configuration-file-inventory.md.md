## Goal

State the two no-config states and their outcomes in the Process Isolation Policy section (REQ-003,
the section currently documents only the `restrict_to()` enforcement path).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` is modified by this document.

## Assumptions

- The wording must match the outcome locked by the row-4 test: falsy `own_config_file` → startup
  refused with `ConfigIsolationError` (raised in `MCPServer.run_http()`); truthy `own_config_file`
  with a missing file → warn-and-continue, fail-closed at dispatch.

## Design decisions

- Add one paragraph after the existing enforcement sentence (line 27); do not restructure the
  section; keep the existing `ConfigPermissionError` sentence for the `restrict_to()` path.

## Alternatives considered

N/A: documentation-only, one-paragraph addition.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Procedure
1. In the Process Isolation Policy section (lines 24-28), add a sentence pair: falsy state → the
   server refuses to start and raises `ConfigIsolationError`; truthy-but-missing state → the server
   warns and continues, and the dispatcher stays unconfigured (fail-closed at dispatch).

### Method
Prose addition; existing sentences unchanged.

### Details

- Cite the class by name in its first mention; the ADR-002 link line already exists at the end of
  the section and stays.

## Compatibility considerations

N/A: no `scripts/` path references change, so doc-reference checkers are unaffected.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Docs checker: `git add -N docs/22_mcp/mcp_06_01_configuration-file-inventory.md` is not needed
  (tracked); run `uv run python tools/run_validation_gates.py` (documentation quality and
  `scripts/` path reference checks).

## Completion criteria

- The section names both states and both outcomes, consistent with the row-4 test and ADR-002.

## Out of Scope

- Rows 1-4, 6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two-state wording as described | Completed | — | — | Sentence pair added after the enforcement sentence; existing ConfigPermissionError/restrict_to sentence and ADR-002 link line unchanged. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | — | — | Targeted pair: 39 passed; gates pass; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20205 passed/1 skipped; diff-cover 100% (20 lines, 0 missing). |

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
- **Requirement ID**: `REQ-003` (two-state policy statement)
- **Source issue**: issues/20261219-215125_mcpstartrev001_config-error-semantics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-002308_mcpstartrev001_config-error-semantics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080803
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

## Goal

Clarify the argument-validation boundary in the high-risk tool common policy: Agent-side preparation
validates against `inputSchema`, direct HTTP validation runs through the registered request-model
validators, and the section must not attribute wire-level enforcement to the Agent path alone (REQ-006, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- One subsection of the "Argument validation" section; no other section is touched.

## Assumptions

- Lines 83-90 currently state that all tool arguments are validated through
  `scripts/agent/tool_arg_validator.py::validate_tool_arguments()`; that is accurate for the Agent preparation
  path and overstated for the direct MCP HTTP path (UNK-02).
- After rows 1-5 land, the two paths agree for File tools, so the section can state one contract with the two
  entry points named.
- Section serialization: this row writes the validation-boundary text only. `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
  and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` are shared with the filemcp004 and filemcp005 Plans,
  which write posture and audit-policy sections; no contradiction, serialize by section.

## Design decisions

- Name the enforcement point by module path and refer to the canonical schema-policy document rather than
  restating the field list (`skills/DESIGN.md` Docs content policy).

## Alternatives considered

- N/A: the policy scope statement is the minimal correction; the plan does not add a new document.

## Implementation
### Target file
`docs/91_security/security_02_high-risk-tool-common-policy.md`

### Procedure

- Split the claim into the two paths: Agent preparation (`scripts/agent/tool_arg_validator.py`, called from
  `scripts/agent/tool_preparation.py`) and direct HTTP (`CallToolRequest.validate_args()` through the registered
  request-model validators).

### Method

- State the failure behavior for the direct HTTP path as the handler-level error result
  (`is_error: true`, HTTP 200), not a 422, and keep the ordering statement: validation runs in the route
  handler before the dispatch call, so before durable dedup acquisition.

### Details

- Do not restate the field list or the tool table; reference `docs/22_mcp/mcp_07_tool_schema_export_policy.md`.

## Compatibility considerations

- N/A: no code claim is changed; the section becomes narrower, not different.

## Security considerations

- The section is the security-policy source; keep the fail-closed wording for both paths.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/91_security/security_02_high-risk-tool-common-policy.md`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_consistency.py --domain mcp`

## Completion criteria

- No sentence in the section attributes wire-level rejection to the Agent path alone, and the two entry
  points and their failure shapes are stated; the doc checkers pass.

## Out of Scope

- The MCP routing document (row 10) and the File server catalog documents (rows 12, 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Argument validation subsection with the two paths and the failure shape | Completed | 20261203-180251 | 20261203-180537 | Files: docs/91_security/security_02_high-risk-tool-common-policy.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: docs/91_security/security_02_high-risk-tool-common-policy.md; fast documentation gates + check_docs_consistency pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-006` (documentation describes the actual enforcement boundary)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `docs/91_security/security_02_high-risk-tool-common-policy.md`

## Goal

State in the schema-export policy that discovery, Agent preparation, and direct HTTP execution share one
request model per File Tool, and name the failure behavior at that boundary (REQ-006 documentation matches
the tested contract, AC-4 one shared model).

## Scope
**Release unit**: N/A: not part of a release unit

- One paragraph in the Design Constraints section; the Tool Entry Contract field table is unchanged.

## Assumptions

- The document states the export contract without naming the source of `inputSchema`; the derivation from the
  request models through `build_input_schema()` is a code fact (`scripts/mcp_servers/file/read_tools.py:40`), and the plan
  adds the matching enforcement point.
- Section serialization: no other Plan targets this file, so no conflict.
- Field tables must not be duplicated here (`skills/DESIGN.md` Docs content policy); the enforcement sentence
  is added, the field list stays in the Tool Entry Contract.

## Design decisions

- Add one constraint bullet that names the single request model as the source of both the exported schema
  and the wire validation, so the two cannot drift.

## Alternatives considered

- Adding a new section for wire-level enforcement: rejected, the Design Constraints section is the canonical
  place for the single-source rule and the routing document owns the order description (row 10).

## Implementation
### Target file
`docs/22_mcp/mcp_07_tool_schema_export_policy.md`

### Procedure

- Extend the Design Constraints bullet: the same request model generates the exported `inputSchema` and is the
  validator for direct `POST /v1/call_tool` calls for File Tools.

### Method

- Name the failure behavior as the handler-level error result for a rejected File call (`is_error: true`, HTTP
  200, `Validation error: {e}`) and refer to `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` for the ordering.

### Details

- Keep the scope explicit: the shared-source rule applies to every server that builds `inputSchema` from its
  request models; File tools are the case where the enforcement point is added.

## Compatibility considerations

- `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 is the test that keeps the single-source rule
  true; the document must cite it as the enforcement of the rule, not restate the assertion.

## Security considerations

- N/A: descriptive change; the enforcement statement supports the security policy row.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_07_tool_schema_export_policy.md`,
  `uv run python tools/check_docs_content_policy.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py`

## Completion criteria

- The document names one request model per File Tool as the source for discovery, preparation, and direct HTTP
  execution, states the failure behavior, links to the routing document, and the checkers pass.

## Out of Scope

- The ordering description (row 10) and the File server catalog documents (rows 12, 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the Design Constraints bullet with the single-source and failure-behavior statement | Completed | 20261203-180412 | 20261203-180537 | Files: docs/22_mcp/mcp_07_tool_schema_export_policy.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: docs/22_mcp/mcp_07_tool_schema_export_policy.md; fast documentation gates + check_docs_consistency pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Related target files**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`

## Goal

State the same input-contract enforcement boundary for file-write-mcp and file-delete-mcp in the server
catalog document, including nested argument rejection (REQ-006 documentation matches the tested contract, AC-1
wire-level rejection).

## Scope
**Release unit**: N/A: not part of a release unit

- One bullet per server section (file-write-mcp, file-delete-mcp); the guard, postcondition, and audit sections
  are unchanged.

## Assumptions

- The write and delete sections describe guards and error mapping but make no wire-level contract claim today;
  the plan adds the enforcement description.
- Nested rejection is stated for `edit_file` because `EditOperation` is reached through `EditFileRequest.edits`
  (`scripts/mcp_servers/file/write_models.py:97`); the statement must say that the whole argument object is validated,
  not only the top-level keys.
- Section serialization: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` is also a target row of the
  filemcp003, filemcp004, and filemcp005 Plans. This row writes the input-contract bullets; filemcp004 writes the
  posture sections, filemcp003 the formatter/outcome wording, and filemcp005 labels the audit policy by reference to
  `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Compatible by section, no contradiction; serialize in memo
  order (this Plan first).

## Design decisions

- Reference the audit section that already exists (line 33) instead of restating the rejection-record behavior;
  the new bullet only adds where validation happens (`skills/DESIGN.md` Docs content policy).

## Alternatives considered

- Restating the failure shape in each server section: rejected, the failure shape is owned by the dispatch and
  routing document (row 10); the catalog rows point to it.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure

- In the file-write-mcp section, state that the registered request-model validator enforces the exported
  `inputSchema` on direct HTTP calls, including nested operation items for `edit_file`.
- In the file-delete-mcp section, state the same boundary for `delete_file` and `delete_directory`.

### Method

- Keep the guard ordering sentence accurate: the disabled-`allowed_dirs` gate runs first, then
  `validate_args()` in the handler (`scripts/mcp_servers/file/write_server.py:223`), then the dispatch call where
  durable dedup acquisition happens; the existing audit bullet already records the `outcome="rejected"` branch.

### Details

- Name the failure shape as the handler-level error result and point to the dispatch document rather than
  repeating the shape.

## Compatibility considerations

- N/A: the claim becomes true once rows 1-5 land; code and documentation land in the same change.

## Security considerations

- The write and delete servers are high-risk tools; the document must keep the statement that Agent-side
  approval is not a bypass for any check, and that validation does not replace path authorization.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`,
  `uv run python tools/check_docs_content_policy.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `tests/mcp_servers/file/test_call_tool_validation.py` must prove the stated behavior before the claim is added.

## Completion criteria

- Both server sections state wire-level enforcement and nested rejection, the cited test passes, the audit
  section is unchanged, and the documentation checkers pass.

## Out of Scope

- The posture sections (filemcp004), the write-audit policy labeling (filemcp005), and the outcome wording
  (filemcp003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the input-contract enforcement bullets to the file-write-mcp and file-delete-mcp sections | Completed | 20261203-180505 | 20261203-180537 | Files: docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md; fast documentation gates + check_docs_consistency pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (single validation authority, nested rejection), `REQ-006` (documentation matches the tested contract)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

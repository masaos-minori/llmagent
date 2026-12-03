## Goal

State the validation order on the shared execution path in the dispatch and routing document: request-model
validation runs in the route handler before the dispatch call, so it precedes durable dedup acquisition and
the service handler (REQ-002 validation before dedup, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- One paragraph in the "Tool Call Dispatch Flow" section; the gate and idempotency subsections are unchanged.

## Assumptions

- The order is verified: each File server handler calls `req.validate_args()` before the dispatch call
  (`scripts/mcp_servers/file/read_server.py:185`), and dedup acquisition happens inside the dispatch path
  (`scripts/mcp_servers/dispatch.py:287`), so validation precedes it.
- The document currently describes `dry_run` handling as resolved from the validated arguments
  (`docs/22_mcp/mcp_03_01_dispatch-and-routing.md:95`), which becomes true for the wire path once the File tools are
  registered; the new paragraph must say which arguments are validated and where.
- Section serialization: this row writes the validation-order paragraph only; `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
  is not touched by this row, and the filemcp004 and filemcp005 Plans write other sections. No contradiction.

## Design decisions

- Describe the order by naming the call sites' responsibility, not by listing handler code
  (`skills/DESIGN.md` Docs content policy).

## Alternatives considered

- Documenting the order as a FastAPI request-validation step: rejected, FastAPI never runs this validator
  (`scripts/mcp_servers/models.py:50`), so that wording would be wrong.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

### Procedure

- Add the validation-order statement: registered request-model validation runs in the route handler, before
  the dispatch call, therefore before dedup acquisition and the service handler.

### Method

- Name the failure shape the handler produces for a rejected File call (`is_error: true`, HTTP 200), and note
  that the MCP ledger hash is computed from the validated dump.

### Details

- Keep the Agent-side preparation path separate: preparation runs `validate_tool_arguments()` before the
  approval gate, and that ordering statement belongs to the security policy row, not here.

## Compatibility considerations

- N/A: descriptive change only; the tested order is what the document already implies.

## Security considerations

- N/A: no policy claim changes; the document stops implying that validation can happen after the gate.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `tests/mcp_servers/test_mcp_dispatch.py` proves the durable-ledger refusal before the handler runs.
- `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_03_01_dispatch-and-routing.md`,
  `uv run python tools/check_docs_content_policy.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`

## Completion criteria

- The section states the handler-before-dispatch order and the failure shape, the cited test still passes,
  and the documentation checkers pass.

## Out of Scope

- The security policy section (row 9) and the File server catalog documents (rows 12, 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the validation-order paragraph to the dispatch section | Completed | 20261203-180336 | 20261203-180537 | Files: docs/22_mcp/mcp_03_01_dispatch-and-routing.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: docs/22_mcp/mcp_03_01_dispatch-and-routing.md; fast documentation gates + check_docs_consistency pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-002` (rejection before dedup acquisition), `REQ-006` (documentation matches the tested contract)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

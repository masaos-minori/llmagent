## Goal

State the enforcement boundary for the file-read-mcp input contract in the server catalog document: unknown
arguments are rejected through the registered request-model validator on `POST /v1/call_tool`, not only at
model construction (REQ-006 documentation matches the tested contract, AC-1 wire-level rejection).

## Scope
**Release unit**: N/A: not part of a release unit

- One bullet in the file-read-mcp section; the web-search-mcp and github-mcp sections are unchanged.

## Assumptions

- The file-read-mcp section (lines 68-79) states model-level validation only; the "unknown arguments are
  rejected" claim at `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64` belongs to the web-search-mcp section and must
  not be reused as evidence for File read.
- Section serialization: the filemcp004 Plan adds a File-read posture section to this same document. That row
  writes posture/operational text; this row writes the input-contract bullet. Compatible, no contradiction;
  serialize the edits in memo order (this Plan first).

## Design decisions

- Add one bullet naming the enforcement point and its failure shape; do not restate the field table
  (`skills/DESIGN.md` Docs content policy).

## Alternatives considered

- N/A: the row is a single-scope documentation addition; no new document is created.

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure

- In the file-read-mcp section, state that the registered request-model validator enforces the exported
  `inputSchema` on direct HTTP calls.

### Method

- Name the failure shape as the handler-level error result (`is_error: true`, HTTP 200), and cite
  `tests/mcp_servers/file/test_call_tool_validation.py` as the proof.

### Details

- Keep the existing model-validation bullet (line 78) intact; the new bullet adds the wire boundary, it does not
  replace the model-level claim.

## Compatibility considerations

- N/A: the claim becomes true once rows 1-5 land; the document and the tested behavior land in the same
  change per `skills/DESIGN.md`.

## Security considerations

- The catalog document is read as a security boundary description; the wording must not weaken authorization
  or the `allowed_dirs` gate, which still runs before validation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_01_web-search-file-read-github.md`,
  `uv run python tools/check_docs_content_policy.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `tests/mcp_servers/file/test_call_tool_validation.py` must prove the stated behavior before the claim is added.

## Completion criteria

- The file-read-mcp section states wire-level enforcement and its failure shape, the cited test passes, and the
  documentation checkers pass.

## Out of Scope

- The web-search-mcp section, the posture section owned by the filemcp004 Plan, and the write/delete catalog
  document (row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the input-contract enforcement bullet to the file-read-mcp section | Completed | 20261203-180449 | 20261203-180537 | Files: docs/22_mcp/mcp_04_01_web-search-file-read-github.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: docs/22_mcp/mcp_04_01_web-search-file-read-github.md; fast documentation gates + check_docs_consistency pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

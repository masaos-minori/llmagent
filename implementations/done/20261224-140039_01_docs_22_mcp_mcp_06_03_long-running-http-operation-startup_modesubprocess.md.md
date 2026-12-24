## Goal
Replace the sentence about a `required=false` subprocess server that describes an unreachable configuration (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The paragraph at line 22.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Listing all 17 required check ids in `mcp_05_03`: rejected in the Plan Design (outside the table's stated scope).

## Implementation
### Target file
`docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md`

### Procedure
- Replace `A `required=false` subprocess server that fails to start is therefore not reached by that rule, because the subprocess phase aborts first.` by ``McpServerConfig` rejects `required = false` for a subprocess server at config load (`scripts/shared/mcp_config.py`), so the start phase never meets a non-required subprocess server and the rule above applies to HTTP-mode servers only.`

### Method
- Use Edit anchored on `is therefore not reached by that rule`.

### Details
- Keep the other sentences of the paragraph.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`
- `uv run python tools/check_docs_consistency.py --domain mcp`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The paragraph no longer describes a startable `required=false` subprocess server.

## Out of Scope
- Other paragraphs.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133844_mcpdoc001_mcp-docs-three-corrections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134745_mcpdoc001_mcp-docs-three-corrections.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140039
- **Related target files**: `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md`

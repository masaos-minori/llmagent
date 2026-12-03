## Goal

Add a File-read posture section to the web-search/file-read/github document (REQ-001, named posture checks; REQ-002, failure behavior by reference).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Section serialization with the frozen filemcp001 plan: this document's row writes only the posture section, not validation/schema sections.

## Design decisions

- Name the check ids and the shared code source only; handling (`ready=false`, 503, pre-bind refusal) is linked to `mcp_02_02` and ADR-004, not restated.

## Alternatives considered

- N/A: docs-only addition.

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure
- Add a File-read posture subsection in the `## file-read-mcp` section (lines 68-83 of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`), which currently has no posture content; the earlier claim pointed at the github-mcp `allowed_repos` boundary bullet, not File-read content (corrected by adversarial verification 2026-12-03).

### Method
- State the two shared base checks (`server.allowed_dirs_configured`, `server.allowed_dirs_exist`, `scripts/mcp_servers/file/common.py:137`) plus the read-specific `server.max_read_bytes` (`scripts/mcp_servers/file/read_security.py:106`), then link to `mcp_02_02` and ADR-004 for handling.

### Details
- The correction from adversarial verification (2026-12-03) applies: File read runs the base checks plus its own check; do not describe it as base-checks-only.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A: descriptive text only; no sensitive values are copied.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_read_health_posture.py` passes; named check ids match the code.
- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- The document names File read's real check set (base plus `server.max_read_bytes`) and links for handling; checkers report no findings (AC-1, AC-2).

## Out of Scope

- Validation/schema sections owned by the filemcp001 plan; the `22_mcp_all` combined document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-231303 | 20261203-231415 | Files: docs/22_mcp/mcp_04_01_web-search-file-read-github.md; corrected Procedure bullet (pointed at github-mcp allowed_repos bullet, not File-read content); posture subsection added to file-read-mcp section |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-231415 | 20261203-231415 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted test 13 passed |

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
- **Requirement ID**: `REQ-001` (named posture checks), `REQ-002` (failure behavior by reference)
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-161710_filemcp004_file-posture-config-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-222718
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

## Goal
Remove the key name `audit_log_path` from the MDQ historical removed-keys note (`REQ-005`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 5. The note stays (it lists other removed keys); only the removed audit key name leaves it.

## Design decisions
- Change `(audit_log_path,\n# concurrency_limit, ...` so the list starts at `concurrency_limit`.

## Alternatives considered
Delete the whole note: rejected, it records unrelated removed keys the Plan does not touch.

## Implementation
### Target file
`config/mdq_mcp_server.toml`

### Procedure
1. Edit the first comment line of the block (line 102 at plan time) from `# Historical notes on config keys removed from this file (audit_log_path,` to `# Historical notes on config keys removed from this file (`, and let the next line begin the list with `concurrency_limit`; keep the wrapping within the comment-length limit.

### Method
- Comment-only edit; the note also cites `docs/mdq_config_history.md`, which is outside this Plan (do not change it).

### Details
- `rg -n -i audit_log_path config/mdq_mcp_server.toml` prints nothing afterwards.

## Compatibility considerations
No parser reads comments.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_config_comment_length.py`
- `uv run pytest tests/mcp_servers/mdq -v`

## Completion criteria
- The note no longer names `audit_log_path`; the other removed keys remain listed.

## Out of Scope
The unrelated removed keys and the cited history document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the note | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |
| 2 | Run the comment-length check and the MDQ tests | Completed | 20261210-004303 | 20261210-004303 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; 586 pytest passed (file servers/repl); ruff/mypy/config-comment clean |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `config/mdq_mcp_server.toml`

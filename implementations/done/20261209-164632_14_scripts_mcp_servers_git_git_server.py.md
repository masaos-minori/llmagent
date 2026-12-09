## Goal
Rename the live audit wrapper `_audit_log_safe` to `_emit_audit_event` (new) and drop the removed key from the posture docstring (`REQ-004`, `REQ-005`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 3. The wrapper is live emission: it builds an event and appends it through `audit_client()` (Plan Background, corrected in Step 3). Behavior, signature, and call sites stay; only the name changes (Plan D3).
- The module is 21134 B and does not grow. `_emit_audit_event` (new) is unused elsewhere in `scripts/` and `tests/` (checked in Step 3a).

## Design decisions
- A mechanical rename of one definition and seven call sites; no keyword argument, return value, or exception path changes.

## Alternatives considered
Keep the name and drop it from the removed-name list: rejected in Plan D3 (the Issue's gate list is the accepted contract; the rename is mechanical).

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure
1. Rename the definition `_audit_log_safe` to `_emit_audit_event` (new) (line 195 at plan time).
2. Rename the seven call sites in `call_tool` (lines 312, 325, 339, 356, 373, 389, 440 at plan time).
3. In the `_git_security_view` docstring, drop `` `audit_log_path`, `` from the list of values that are never hashed (line 91 at plan time).
4. Reword the wrapper's docstring only if it still names a retired file; do not change its body.

### Method
- Use a word-boundary search-and-replace restricted to this file (`\b_audit_log_safe\b` to `_emit_audit_event` (new)), then run `rg -n _audit_log_safe scripts/mcp_servers/git` to confirm none remain.

### Details
- `tests/mcp_servers/git/test_git_security_compliance.py` does not name the helper; it observes the recorded events through the audit fixture, so no test edit is needed here.
- Docs naming the helper (`mcp_04_05_git.md`, `mcp_02_03_audit-logging-and-errors.md`) are rows 47 and 50.

## Compatibility considerations
The helper is module-private; no importer outside this module and the docs exists (Plan scan: 12 scripts hits, all in the three servers).

## Security considerations
N/A: a rename; the emission path, the typed `AuditUnavailableError` handling, and `count_and_report` are unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/git/git_server.py` and `uv run ruff check scripts/mcp_servers/git/git_server.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/git/git_server.py` for a Python file
- `uv run pytest tests/mcp_servers/git -v` (emission tests pass unchanged)
- `rg -n _audit_log_safe scripts/mcp_servers/git` prints nothing

## Completion criteria
- No `_audit_log_safe` remains in the module; seven call sites call `_emit_audit_event` (new); the Git emission tests pass.

## Out of Scope
`git_models.py` (row 13); the Git documents (rows 47, 50).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the definition and seven call sites; edit the docstring | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-002322 | 20261210-002322 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; pytest tests/mcp_servers/git 488 passed; ruff/mypy/lint-imports/module-size/config-comment gates clean |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/git/git_server.py`

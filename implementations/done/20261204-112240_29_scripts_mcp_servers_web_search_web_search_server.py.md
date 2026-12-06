## Goal

Remove the duplicated vocabulary and read the shared registry.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 29): Modify: the duplicated vocabulary is read from the shared registry.

## Assumptions

- The duplication is observable in `_classify_dispatch_error()`, not recorded in the file's docstring.

## Design decisions

- Single-authority vocabulary rule per `skills/DESIGN.md` Shared Vocabulary.

## Alternatives considered

N/A: keeping a duplicated set is the state the rule forbids.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_server.py`

### Procedure
Read the shared registry values in `_classify_dispatch_error()` (line 181) instead of returning a local set.

### Method
Import `ERROR_CODES` from `scripts/audit_store/events.py`; keep the returned values identical for existing codes.

### Details
Values such as `validation_error`, `unknown_tool`, and `invalid_tool_name` are already registry members.

### Companion test files
- `tests/mcp_servers/web_search/test_web_search_audit.py`
  - Procedure: Assert the shared vocabulary instead of the duplicated set.
  - Validation: `uv run pytest tests/mcp_servers/web_search/test_web_search_audit.py -q`.

## Compatibility considerations

Entry file, vocabulary read only.

## Security considerations

N/A: vocabulary values.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/web_search/test_web_search_audit.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

No local vocabulary set remains in the classifier.

## Out of Scope

Nothing beyond this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/web_search/web_search_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/web_search/test_web_search_audit.py: 29 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-006 (closed error vocabulary)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`

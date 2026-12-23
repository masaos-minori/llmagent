## Goal
- Implement REQ-001: pin the parsed `/v1/tools` body of the four servers before any production edit.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/mcp_servers/test_tools_endpoint_annotation.py`.

## Assumptions
- The file audit boundary Plan edits `call_tool` and the audit helpers of the same server files; the regions are separate.
- `server_key` moving after `disabled_reason` in each entry is accepted (Plan UNK-01, recommendation applied): every consumer parses the body.

## Design decisions
- The expectation is built independently of the annotation code.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/mcp_servers/test_tools_endpoint_annotation.py`
### Procedure
- Create the test and run it green on the unchanged tree.
- After seq 02, add one unit test of `with_availability` (new).
### Method
- For `file_read`, `file_write`, `file_delete`, and git, patch the module `_cfg` for an enabled and a disabled case (reuse the configuration approach of `tests/mcp_servers/git/test_tools_endpoint.py`; git also covers `read_only`).
### Details
- Expected entry: the `TOOL_LIST` item plus `enabled`, `disabled_reason`, and `server_key` equal to the module constant; expected body: `schema_version` and the tools list, compared as parsed JSON with `include_disabled=true`.
- Also assert the default request omits disabled tools, and that every entry has a string `server_key` equal to the constant.
- The new file is `tests/mcp_servers/test_tools_endpoint_annotation.py` (new).

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- The test passes before and after the change.

## Completion criteria
- Four servers, enabled and disabled, are covered.

## Out of Scope
- The other six servers, audit emission, availability semantics, documentation, and the `server_key = "git"` class attribute.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-102029 | 20261223-102300 | Files: tests/mcp_servers/test_tools_endpoint_annotation.py |
| 2 | Add or update tests per Validation plan | Completed | 20261223-102300 | 20261223-102400 | 14 tests green on the unchanged tree; the with_availability unit test lands after seq 02 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-105345 | 20261223-105345 | Step 3e gates pass; targeted selection run 1982 passed / 0 failed; Steps 5-6: N/A: no docs/00_index.md task-scope mapping for tests/mcp_servers/test_tools_endpoint_annotation.py; document has no row 4 (Update documentation) end-of-batch run (run_validation_gates.py --full --only pytest,diff-cover): pytest Pass, diff-cover Pass (100% of the 3 measured added lines; scripts/mcp_servers/file/*_server.py are coverage-omitted by pyproject [tool.coverage.run]) |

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
- **Requirement ID**: `REQ-001`, `REQ-004`
- **Source issue**: issues/20261222-100235_mcpconv008_tool-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222837_mcpconv008_tool-annotation-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092833
- **Related target files**: `tests/mcp_servers/test_tools_endpoint_annotation.py`

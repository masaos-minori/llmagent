## Goal

Make `CallToolRequest.validate_args()` run the registered request model over the whole `args` dict and
write the validated dump back to the request, so the route handler receives validated data and the
service layer sees exactly the validated contract (REQ-001 single validation authority, REQ-003 validated
data to handlers).

## Scope
**Release unit**: N/A: not part of a release unit

- One method in `scripts/mcp_servers/models.py`; no change to the request-model classes themselves and no
  change to the service files.

## Assumptions

- Step 3a correction: `validate_args()` is not invoked at request-parse time — the method docstring
  (`scripts/mcp_servers/models.py:47`) states Pydantic does not call it automatically. Each file server
  handler calls it explicitly before the dispatch call (`scripts/mcp_servers/file/read_server.py:185`,
  `scripts/mcp_servers/file/write_server.py:223`, `scripts/mcp_servers/file/delete_server.py:244`), so the ordering
  guarantee is "before dedup acquisition and the service handler", not "before the route handler body".
- The handler's `except ValueError` branch keeps the wire failure shape: `CallToolResponse` with
  `is_error=True` and result `Validation error: {e}` (`scripts/mcp_servers/file/read_server.py:186`). The FastAPI
  422 shape does not apply here, because FastAPI never runs this validator.
- `models.py` must not import per-server model modules; it uses the registry result returned by
  `validate_tool_args()` (`scripts/mcp_servers/models.py:52`), which keeps the documented one-way direction
  `models → tool_validators`.
- Cross-plan overlap: the filemcp003 Plan also targets this file, adding the optional `write_outcome`
  field to `CallToolResponse` (`scripts/mcp_servers/models.py:54`). Different section of the same file, no
  design conflict; serialize the edits, this Plan's row lands first per the memo order.

## Design decisions

- `validate_args()` keeps its `-> None` signature and mutates `self.args` with the validated dump; the
  registry helper is the source of the dump, so no per-server import is added here.
- Handwritten validators stay in the registry for constraints a model cannot express; when a tool has
  both, the model path runs first and the handwritten validator runs on the validated values.

## Alternatives considered

- Making `validate_args()` return the dump and letting handlers assign it: rejected, it would require
  editing the three route handlers, which the Plan keeps out of scope (REQ-003 says services need no change).

## Implementation
### Target file
`scripts/mcp_servers/models.py`

### Procedure

- In `validate_args()` (`scripts/mcp_servers/models.py:46`), take the value returned by
  `validate_tool_args()` and assign it to `self.args` when it is not None.
- Build the raised message from the model name and the offending field names only; do not echo the values.

### Method

- The change applies to every tool whose name resolves to a registered model; unregistered names keep the
  existing no-op behavior (REQ-004), so non-File servers are unaffected.

### Details

- Handlers build models from selected keys today (`scripts/mcp_servers/file/read_service.py:56`), so the
  write-back must produce a plain `dict` with the same key names the services read; do not return model
  instances.
- Hash ordering: `extract_execution_context()` and the dispatch hash are computed after `validate_args()` in
  the handler, so the MCP ledger key becomes the validated-dump hash. A call that omits a defaulted field
  hashes differently from before the change (Plan Risks). The Agent-side grant hash is computed from raw
  arguments at preparation (`scripts/agent/tool_preparation.py:105`) and is never compared with the MCP-side
  hash, so no authorization check is affected. Phase 4 must pin one defaulted-argument case.

## Compatibility considerations

- `models.py` has 27 importers; observable behavior changes only for registered File tools.
- Type coercion inside the model moves values into the dump, so a caller that sends `"3"` for an integer
  field now sees the coerced value downstream; recorded as a behavior change to pin with tests, not a fix.

## Security considerations

- This is the enforcement point that makes `extra="forbid"` effective over direct HTTP (the security gap the
  Issue describes); rejection must stay fail-closed and precede the dedup lease.

## Rollback considerations

- N/A: revert the commit; no persisted state and no schema change.

## Validation plan

- `uv run pytest tests/mcp_servers/test_models.py` (validated dump written back; invalid File requests rejected
  before the dispatch call).
- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py` (row 7 wire tests, including the
  no-dedup-row assertion).
- `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/`, `lint-imports`,
  `uv run python tools/check_module_size.py` (module stays under the 32768 B gate, currently 9324 B).

## Completion criteria

- A registered File tool call with an unknown top-level or nested field is rejected before dedup
  acquisition, and a valid call receives the validated dump in `req.args` with the same keys the services read.

## Out of Scope

- The registry helper (row 1), the File tool registrations (rows 2-4), the route handlers, and the service
  files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the registered model validator over the whole `args` and write the validated dump back | Completed | 20261203-175417 | 20261203-175502 | Files: scripts/mcp_servers/models.py |
| 2 | Add or update tests per Validation plan (`tests/mcp_servers/test_models.py`) | Completed | 20261203-182541 | 20261203-182541 | Files: tests/mcp_servers/test_models.py; targeted tests pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: scripts/mcp_servers/models.py, tests/mcp_servers/test_models.py; fast gates pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (rejection before dedup acquisition), `REQ-003` (validated data to handlers)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `scripts/mcp_servers/models.py`

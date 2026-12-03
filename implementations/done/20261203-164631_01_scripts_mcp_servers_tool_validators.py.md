## Goal

Add the model-based validator path to the shared tool-argument registry so File Tools can be
validated through their request models on `POST /v1/call_tool` (REQ-001: the request model is the
single validation authority for File Tools).

## Scope
**Release unit**: registry helper and its registrations

- One new registration helper and one new name-to-model map in the shared registry module.
- `validate_tool_args()` gains the model branch; the handwritten-branch behavior is unchanged.

## Assumptions

- The registry stays a leaf: it does not import per-server model modules, so registration flows
  upward from each `*_tools.py` module (Plan Design, Step 5; all 10 import-linter contracts KEPT).
- `validate_tool_args()` keeps its current signature contract for consumers that ignore the return
  value; the model branch additionally returns the validated dump (`test_mcp_tool_validators.py`
  calls it as a statement today).
- Cross-plan overlap (`scripts/mcp_servers/models.py`, filemcp003): that Plan adds a field to
  `CallToolResponse`, which does not touch `validate_args()`; compatible, no design conflict.
  Filemcp004 and filemcp005 target documentation files only; compatible.

## Design decisions

- New `_MODEL_VALIDATORS` (new) map keyed by tool name to the request model class, kept separate
  from `_VALIDATORS` (`scripts/mcp_servers/tool_validators.py:24`) so the handwritten path keeps its exact behavior for
  the four registered tools.
- New `register_model_validator(tool_name, model)` (new) as the registration helper; it takes the
  model as an argument rather than importing it, which preserves the documented one-way
  `models → tool_validators` direction.

## Alternatives considered

- Extending `register_validator` to accept either a callable or a model: rejected, because the
  decorator form and the single-callable storage shape are what the existing tests pin
  (`tests/mcp_servers/test_mcp_tool_validators.py:121`).
- Importing the File model modules inside the registry: rejected, it inverts the leaf direction and
  would create a package-level import cycle through `build_input_schema()`.

## Implementation
### Target file
`scripts/mcp_servers/tool_validators.py`

### Procedure

- Add `_MODEL_VALIDATORS` (new) and `register_model_validator()` (new).
- In `validate_tool_args()` (`scripts/mcp_servers/tool_validators.py:43`), look up the tool name in the model map after
  the handwritten lookup; when a model is registered, run `model.model_validate(args)` and return
  the resulting dump.

### Method

- Return type becomes `dict[str, Any] | None` (None when no validator is registered, which keeps the
  skip behavior for unregistered names, REQ-004).
- Pydantic `ValidationError` is a `ValueError` subclass, so the existing handler-level shape
  (`Validation error: {e}`) keeps working without new error handling.

### Details

- The message must name the request model and the offending fields; do not echo the offending values
  (arguments can carry paths that should not be reproduced; per the existing error-shape note in
  `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`).

## Compatibility considerations

- Existing registered tools (`git_commit`, `git_push`, `trigger_workflow`, `shell_run`) are unaffected:
  no File tool is registered today, and unregistered names still no-op.
- Consumers that call `validate_tool_args()` as a statement are unaffected by the added return value.

## Security considerations

- The model path is the enforcement point that makes `extra="forbid"` effective on the wire for File
  Tools; the change must not weaken it by falling back to the handwritten path for registered tools.

## Rollback considerations

- N/A: revert the commit; the registry has no persisted state.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py` (row 6 tests plus the existing cases).
- `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/`, `lint-imports`.
- `uv run python tools/check_module_size.py` (module grows from its current size, under the 32768 B gate).

## Completion criteria

- A registered File tool name resolves to its request model and the model branch rejects an unknown
  top-level field; an unregistered name still no-ops; the validated dump is returned to the caller.

## Out of Scope

- Registering File tool names (rows 2-4), the write-back to the request (row 5), documentation rows 9-13.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_MODEL_VALIDATORS` (new) and `register_model_validator()` (new) | Completed | 20261203-181808 | 20261203-181808 | Files: scripts/mcp_servers/tool_validators.py; tests/mcp_servers/test_mcp_tool_validators.py |
| 2 | Add the model branch to `validate_tool_args()` and return the validated dump | N/A | 20261203-174942 | 20261203-175002 | tests owned by row 6/7 (plan batch) |
| 3 | Add or update tests per Validation plan (row 6 document) | Completed | 20261203-182541 | 20261203-182541 | Files: tests/mcp_servers/test_mcp_tool_validators.py; targeted pytest + fast gates pass; end-of-unit full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | no documentation row matched this procedure's scope; fast gates pass; end-of-unit full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (request model as the single validation authority for File Tools)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `scripts/mcp_servers/tool_validators.py`

## Goal

Create the test module that pins the `rag_list_documents` `limit` schema bounds, so the acceptance rule the
runtime enforces is stated in the tool definition and cannot be removed silently (REQ-005 reject invalid
count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- New file `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` (does not exist at HEAD
  `70d4833ce`).
- Pins: the `rag_list_documents` entry in `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:86-112`
  declares `limit` with `minimum: 1`, `maximum: 200`, `default: 20`, and its description states the range.
- Cross-check: the schema numbers equal the runtime bounds read from
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`_LIMIT_MIN`, `_LIMIT_MAX`, and the
  `args.get("limit", 20)` default).

## Assumptions
- The schema already carries the bounds (row 9's re-verification), so this file adds the missing pin, not a
  fix for a missing bound.
- `TOOL_LIST` is the module's only module-level export
  (`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:13`), so the test reads the tool list rather
  than parsing the source text.
- `_LIMIT_MIN, _LIMIT_MAX = 1, 200` are module-level constants in
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:69`; importing them makes the comparison
  schema-versus-runtime instead of schema-versus-literal.
- `tests/mcp_servers/rag_pipeline/` already has modules that import this package (for example
  `test_rag_pipeline_mcp_service.py`), and `tests/mcp_servers/rag_pipeline/` is not a test-taxonomy
  classified area (`tools/check_test_taxonomy.py:66-70`), so a marker is optional.
- Frozen row 14 states the file "does not exist yet; created by this plan" — confirmed at HEAD.

## Design decisions
- Compare the schema against the runtime constants instead of hard-coding `1` and `200` twice: the drift the
  issue describes is a duplicated contract, and a test that duplicates the literals would let both sides
  move together.
- Keep the file to schema pins only (no call-behavior tests): behavior at the service boundary is already
  pinned at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:570-575`, and behavior at the
  transport boundary is row 15's job.

## Alternatives considered
- Add the pin to `test_rag_pipeline_mcp_service.py` (row 4's file) — rejected: row 14 exists precisely to
  separate schema-shape coverage from service behavior, and row 4's file already pins runtime rejection.
- Read the tool JSON out of `config/tool_catalog.toml` — rejected: the catalog records ownership, not
  `inputSchema`; the schema lives in `TOOL_LIST`.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` (new)
### Procedure
- Write the module docstring naming the file under test and the requirement, then import `TOOL_LIST` from
  `mcp_servers.rag_pipeline.rag_pipeline_tools` and the limit constants from
  `mcp_servers.rag_pipeline.rag_pipeline_service`.
- Add a helper that returns the `inputSchema.properties.limit` mapping for `rag_list_documents`, failing
  with a clear message when the tool or the property is absent.
- Add pins for `minimum == _LIMIT_MIN`, `maximum == _LIMIT_MAX`, `default == 20`, `type == "integer"`, and
  that the description mentions both bounds.
### Method
New small test module: one lookup helper plus four assertions; no fixtures, no monkeypatching.
### Details
- Import path style: the package is importable as `mcp_servers.rag_pipeline.*` in the test environment
  (`conftest` puts `scripts/` on the path), matching the sibling modules.
- `McpTool` entries are dicts, so the lookup walks `entry["inputSchema"]["properties"]["limit"]`.

## Compatibility considerations
- New test file only; no production contract changes.
- `tests/` is outside the `mypy --no-namespace-packages scripts/ tests/eventbus tools` CI scope
  (`.github/workflows/ci.yml:24`), so the file must stay clean under `ruff` and pytest rather than mypy.

## Security considerations
N/A: test-only file.

## Rollback considerations
N/A: delete the file (it is created by this Plan) or revert the commit.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | all schema pins pass |
| Mutation check | delete `"minimum": 1` from the tool entry locally, run the file, then revert | the pin fails (AC-005) |
| Tool registry consistency | `uv run python tools/check_docs_consistency.py --domain mcp` | no new tool-name finding |
| Lint | `uv run ruff format --check tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`; `uv run ruff check tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | clean |

## Completion criteria
- Removing `minimum: 1` or `maximum: 200` from the tool schema fails CI (AC-005).
- The pins compare the schema against the runtime bound constants rather than duplicated literals.
- The file is discovered by `uv run pytest tests/mcp_servers/rag_pipeline/`.

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` (row 9) and
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (row 3).
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (row 15).
- `config/tool_catalog.toml` ownership, which `tools/check_contract_drift.py` compares (row 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module with the lookup helper and the bounds pins | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-005 (reject invalid count parameters; the tool schema states and pins the rule)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`

## Goal
Rename the uuid7 generator to `_new_logical_call_id` (new) at its definition and two uses (`REQ-001`) and point the fallback test at it (`REQ-002`) without any behavior change (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the function definition and the two calls (`return _logical_call_id()` in `_resolve_replay_call_id`, `call_id=call_id or _logical_call_id()` in `new_execution_context`), plus the companion test import and call. Not in scope: the accessor, the uuid7 body, `_canonical_args_hash`, or any import block.

## Assumptions
- The accessor `tool_call_identity._logical_call_id` is unchanged, so `tool_runner.py` is untouched; moving the generator would create a cycle with `tool_call_identity.py:13` (Plan Step 2).
- No manifest or generated table names either helper (`rg` over `registry` and the generated docs).
- Overlap with the single canonical args hash Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible: disjoint hunks (generator and call-id pointer here; `_canonical_args_hash` and the `args_hash` join paragraph there); this Plan lands first.

## Design decisions
- Rename only; the body stays byte-identical, including the `getattr(uuid, "uuid7", None)` seam and the RFC 9562 layout.
- Keep the module's import block unchanged so no cycle can appear.

## Alternatives considered
Moving the generator into `tool_call_identity.py` was rejected: `tool_call_identity` imports `agent.tool_preparation.PreparedToolCall`, so the move would create a module cycle.

## Implementation
### Target file
`scripts/agent/tool_preparation.py`

### Procedure
1. Rename the definition to `_new_logical_call_id` (new). 2. Update the two calls. 3. In the companion test import and call `_new_logical_call_id` (new). 4. Run the preparation and audit tests.

### Method
Use `rg -n "_logical_call_id\(\)" scripts tests` to confirm no zero-argument call to the old name remains. The accessor with one argument must still resolve in `tool_runner.py`.

### Details
`rg -n "def _logical_call_id" scripts` must return exactly one match (the accessor), and `rg -n "def _new_logical_call_id" scripts` exactly one. Cycle proof: `PYTHONPATH=scripts uv run python -c "import agent.tool_preparation, agent.tool_call_identity"` succeeds.

### Companion test files
- `tests/agent/test_tool_preparation.py`
  - Procedure: Change the import and call in `test_fallback_id_is_valid_uuid7` to `_new_logical_call_id` (new), keeping the version and variant assertions.
  - Validation: `uv run pytest tests/agent/test_tool_preparation.py -k "uuid7 or fallback"` passes.

## Compatibility considerations
N/A: private rename; no importer outside the companion test.

## Security considerations
N/A: no change to the identifier's randomness or format.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_audit.py tests/agent/test_audit_log_format.py`
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`
- `uv run pytest tests/agent`

## Completion criteria
- The generator has a distinct name and exactly one `def _logical_call_id` remains (`REQ-001`).
- The uuid7 fallback test passes with its version-7 and `RFC_4122` assertions unchanged (`REQ-002`).
- No import cycle and all tests pass (`REQ-004`).

## Out of Scope
- The accessor `tool_call_identity._logical_call_id` and its four `tool_runner.py` call sites, the uuid7 fallback body, the empty-id sentinel, and the args-hash consolidation.
- Moving the generator into `tool_call_identity.py` (it would create an import cycle).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the generator and its two uses in `scripts/agent/tool_preparation.py` | Completed | 20261215-191500 | 20261215-191500 | executed 2026-12-15: definition and the two calls renamed, body byte-identical; `rg -n "def _logical_call_id" scripts` exactly one match (the accessor), `def _new_logical_call_id` exactly one; cycle proof import succeeds |
| 2 | Update the fallback test in `tests/agent/test_tool_preparation.py` (companion) | Completed | 20261215-191500 | 20261215-191500 | import and call in `test_fallback_id_is_valid_uuid7` re-pointed; version-7 and RFC_4122 assertions unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-191500 | 20261215-191500 | ruff format/check clean; mypy: source clean, test file keeps the 7 pre-existing baseline errors verified identical at HEAD; the three validation-plan test files 129 passed; the full gate sequence with coverage runs once at commit time for the Plan unit (Pass) |
| 4 | Update documentation: covered by the four documentation documents of this Plan | Completed | 20261215-191500 | 20261215-191500 | the four doc procedures executed; no manifest or generated table names either helper (re-confirmed: `generate_reference_table.py --check` no drift after regeneration for the mcprev005 rename) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (rename the generator, keep behavior)
- **Source issue**: issues/20261214-141006_mcprev006_own-logical-call-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095828_mcprev006_own-logical-call-id.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101723
- **Related target files**: `scripts/agent/tool_preparation.py`, `tests/agent/test_tool_preparation.py`

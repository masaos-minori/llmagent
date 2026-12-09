## Goal

Confirm that the `rag_list_documents` tool schema states the acceptance rule the runtime enforces
(`minimum: 1`, `maximum: 200`) and record that no schema edit is required; the regression guard that the
bound cannot be removed is row 14 (REQ-005 reject invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- Verification of `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:97-103`: the `limit` property
  already declares `"minimum": 1`, `"maximum": 200`, `"default": 20`, and the description "Max results (1 to 200, default 20)."
- Conditional edit: only if the schema bounds diverge from the runtime bounds
  (`_LIMIT_MIN, _LIMIT_MAX = 1, 200` and `args.get("limit", 20)` in
  `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:69`, `:255`), the schema in this file is the
  side corrected.

## Assumptions
- Re-verification at HEAD `70d4833ce` refutes the frozen row's premise ("Add `minimum: 1`"): the bounds
  already exist, which the Plan records in REQ-005 and in its Blocker Log (owner-approved residual-pin
  scoping).
- The tool-level service pin already exists at
  `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:570-575`; the schema-level pin does not
  exist until row 14 creates `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`.
- `config/tool_catalog.toml` lists `rag_list_documents` as owned by this server, so the schema is also an
  input to the drift checker (row 23); this row keeps it consistent.

## Design decisions
- No edit is made when schema and runtime already agree: the AC-005 requirement here is that the bound is
  *stated and pinned*, not that it is introduced.
- Schema text (not code) is the alignment surface: `"minimum": 1` is what an MCP client validates, so the
  number must appear literally in the tool definition.

## Alternatives considered
- Delete the schema bounds and rely on the runtime guard — rejected: AC-005 requires the tool schema to
  state the acceptance rule, and the runtime message would then be the only client-visible contract.
- Add a validator in `scripts/mcp_servers/tool_validators.py` for `rag_list_documents` — rejected: not a
  frozen row of this Plan, and the runtime guard lands in row 8 at the manager boundary.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`
### Procedure
- Read the `rag_list_documents` entry (`:86-112`) and confirm `minimum`, `maximum`, and `default` match the
  runtime bounds in `rag_pipeline_service.py:69`, `:255`.
- If they agree, make no change; if they differ, correct the schema in this file only.
### Method
Verification row. Any edit is limited to the `inputSchema.properties.limit` block of one tool entry.
### Details
- The rest of the entry (`lang` enum at `:91-95`, `status`, `agent_safety_tier`, `side_effect_class`) is out
  of this row's responsibility and must not be touched.
- The tool-name list this file publishes is compared against `config/tool_catalog.toml` by the checker in
  row 23; adding or renaming a tool here would break that comparison, which is why no schema restructuring
  is proposed.

## Compatibility considerations
N/A: no edit is expected; a client-visible contract is verified, not changed.

## Security considerations
N/A: no change to input handling; the bounds already constrain the parameter.

## Rollback considerations
N/A: revert the commit (no change expected).

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Schema pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | row 14's pin fails if `minimum: 1` is removed |
| Service-level pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -k invalid_limit` | unchanged, green |
| Tool registry consistency | `uv run python tools/check_docs_consistency.py` | no tool-name finding for this server |
| Contract drift checker | `uv run python tools/check_contract_drift.py` | tool-catalog versus tool-registry sub-check green (row 23) |

## Completion criteria
- The `limit` schema states `minimum: 1` and `maximum: 200` and matches the runtime bounds (AC-005).
- A test exists that fails if either bound is removed (row 14 supplies it).
- No edit was made when schema and runtime already agreed.

## Out of Scope
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` (row 14).
- The `fmt_list_documents()` `is_error` contract (Plan Blocker Log follow-up).
- `scripts/mcp_servers/tool_validators.py` — read-only reference (Plan Reference Files).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the `limit` schema bounds against the runtime bounds | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Confirm the row 14 schema pin passes | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-005 (reject invalid count parameters; the tool schema states the rule)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`

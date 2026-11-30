## Goal

Make the `search_docs` and `grep_docs` descriptions state the supported Markdown feature subset and the fence-search exclusion, so the descriptions agree with what the parser does and what the canonical document states (`REQ-001`, the fence decision stated in one place; `AC-1`).

## Scope
**Release unit**: N/A: not part of a release unit

- Two `description` strings change; no `inputSchema` field, no `status`, and no handler behavior changes.
- The golden tests in row 08 pin the behavior these descriptions state, so this row states a pinned fact rather than a claim.

## Assumptions

- No test asserts the description text: `tests/mcp_servers/mdq/test_mdq_tool_schema.py` compares schema values, and no module in `tests/mcp_servers/mdq/` references a description string (checked at current HEAD).
- The feature subset is the parser's documented one, so the wording is taken from `scripts/mcp_servers/mdq/parser.py`'s feature list (row 01) and from `docs/22_mcp/mcp_04_04_mdq.md` (row 06), not invented here.
- `status` stays `production` for all 7 tools, as `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` pins it (plan AC-2 and Design).

## Design decisions

- State the subset in the description rather than adding a schema field: `McpTool.status` has no closed vocabulary (`scripts/mcp_servers/models.py:244`) and `validate_tool_schema_v2()` validates the other vocabularies only (`scripts/shared/resource_scope.py:248`), so a field change would need the contract owner (plan UNK-04).
- Keep the description one sentence plus the scope clause, so the wording stays readable in a client tool list.

## Alternatives considered

- `N/A: text-only change confined to two fields.` An alternative that changes what the tools accept is a behavior change, which the issue excludes.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_tools.py`

### Procedure
1. Rewrite the `search_docs` description, now at line 33, to name the supported subset and state that content inside a fence is not searchable. Step 3b correction 20261130: the position the procedure recorded at plan time is stale.
2. Rewrite the `grep_docs` description, now at line 141 in the last entry of `TOOL_LIST`, with the same subset and the same exclusion. Step 3b correction 20261130: the recorded position is beyond the end of the module, which is 161 lines at current HEAD.

### Method

- Wording is shared between the three sources so `AC-1` can be checked by reading them: "ATX headings and fenced code blocks; the searchable text is the section body, and content inside a fence is not part of it."
- Order: row 08's golden tests first, then row 01's parser statement, then these descriptions (plan Phases 1 and 2).
- Module size is below the 24576 B gate (Step 3b correction 20261130: the procedure and the plan's Predictable-fallout note record a size measured at plan time; the module is 5946 B at current HEAD). The `check_docstrings_baseline.txt` entry for this module records `missing separator` and is not touched by this change — confirmed 20261130.
- Pre-execution stale detection reported `line_out_of_bounds` against this module, which is why the two recorded positions were corrected above before writing; the user approved the correction and the procedure continued.

### Details

- `search_docs`: replace `"Search indexed Markdown documents using BM25/FTS5. Markdown-only, structure-aware retrieval."` with the subset sentence plus the fence clause.
- `grep_docs`: replace `"Search Markdown chunks with a regex pattern. Structure-aware, Markdown-only."` with the same subset sentence plus the fence clause, keeping the regex-pattern statement.
- `grep_docs` matches against the indexed chunk text, so the fence clause applies to it as well: fence content never enters the chunk text.

## Compatibility considerations

- Clients that read the description as free text are unaffected; no schema key is added or renamed.
- `tests/mcp_servers/mdq/test_mdq_tool_schema.py` and `tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py` continue to pass, which is what confirms the schema and metadata are unchanged.

## Security considerations

- `N/A: description text only.` No path, scope, or authorization field is touched.

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_parser.py tests/mcp_servers/mdq/test_mdq_service.py` — the golden parity the plan names for this row (`AC-1`)
- `uv run pytest tests/mcp_servers/mdq/test_mdq_tool_schema.py tests/mcp_servers/mdq/test_mdq_tool_layer_consistency.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Both descriptions name the same subset the parser feature list names, and both state that fenced content is not searchable (`AC-1`).
- A token that appears only inside a fence is not returned by `search_docs`, so the description's claim is the pinned behavior (`AC-1`).

## Out of Scope

- The parser feature list (row 01) and the canonical document section (row 06).
- Any status, tier, or schema field change, which the plan records as an owner decision (UNK-04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-142147 | 20261130-142147 | Plan Phase 2. Step 3b corrections applied before writing: the two descriptions are at line 33 and line 141, the positions the procedure recorded at plan time were stale, one of them beyond the end of the module, and the recorded size is 5946 B at current HEAD. Both descriptions carry the shared subset sentence and the fence clause. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A for this row: the fence assertions live in row 08; this row adds none. The two named modules plus the parser and service modules ran together: 110 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-142147 | 20261130-142147 | ruff format/check clean; check_docstrings OK (263 grandfathered, the `missing separator` baseline entry for this module unchanged); check_docs_consistency --domain mcp: no issues; full suite passes at the Phase 2 boundary; diff-cover N/A: description strings only, no executable line changed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A for this row: the documentation change is row 06 |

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
- **Requirement ID**: REQ-001 (the fence decision stated in one place), AC-1
- **Source issue**: `issues/20261119-142132_mdqmcp010_mdq-release-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-095153
- **Related target files**: `scripts/mcp_servers/mdq/mdq_tools.py`

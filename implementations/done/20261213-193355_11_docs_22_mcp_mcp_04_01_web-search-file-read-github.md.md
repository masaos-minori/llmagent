## Goal

Restate the two web-search claims in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` so they cite
the registered request model that `POST /v1/call_tool` now runs, instead of describing a validation the
boundary did not perform (REQ-007, AC-5).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 10-13 land as the documentation commit alongside their code rows (the Plan's commit grouping, not a declared release unit).

- Two sentences in one document; the github-mcp and file-read sections of this file are not touched.

## Assumptions

- Rows 6 and 7 land in the same commit as this row, so the claims describe code that exists when the
  document is read (`scripts/mcp_servers/web_search/web_search_tools.py` registration and the
  `validate_args()` call in `call_tool()`).
- The two claims to correct are `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64`, which states
  the schema-level guarantees as if the boundary performed them, and `:97`, the "Input contract"
  paragraph that promises "A call whose arguments fail validation returns an error result naming the
  request model and the offending fields".

## Design decisions

- Attribute the guarantee to the mechanism: name `CallToolRequest.validate_args()` and the registered
  model, which is what makes "`/v1/tools` and the validation `/v1/call_tool` performs are one source"
  a statement a reader can verify in code.
- Keep the clamping sentence distinct from the bound: `max_response_kb` above the declared ceiling is a
  boundary rejection, while clamping to the configured server maximum stays service behavior
  (`scripts/mcp_servers/web_search/web_search_models.py:332-340`).

## Alternatives considered

- Leaving `:97` as it is because it is a github-mcp paragraph: rejected, the paragraph states the
  contract for "every tool's `inputSchema`", which the web-search boundary did not honor at HEAD (the
  Plan's Step 3a finding).

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure

- `:64`: restate the sentence so the unknown-argument, non-empty-`url`, and `max_response_kb` bounds are
  attributed to the request model registered for the tool name and enforced by
  `CallToolRequest.validate_args()` on `/v1/call_tool`, and so the `4096` KB ceiling is described as a
  declared bound a violating call is rejected for rather than silently clamped.
- `:97`: restate the "Input contract" paragraph's rejection sentence so it names the registered
  validator that produces the message, and add that such a call is audited once as
  `outcome` `"rejected"` with `error_code` `"validation_error"` before dispatch.

### Method

- Sentence-level edits inside the two existing paragraphs; do not restate rules owned by other documents
  (the audit derivation rule stays in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, which this
  file references rather than repeats).

### Details

- The existing bullet at `:61` already records that a disabled tool is rejected and audited once as
  `"rejected"`/`"tool_disabled"`, so the new rejection identity follows a pattern this document already
  states.
- Health and metric behavior is unchanged by the boundary rejection, which the `:58` bullet already
  states is owned by the service.

## Compatibility considerations

- `docs/91_security/security_02_high-risk-tool-common-policy.md` (row 12) scopes the same fact from the
  policy side: which route handlers run the registry. The two statements must agree that web-search now
  runs it.
- `tests/mcp_servers/web_search/test_web_search_tool_schema.py` is the Plan's cited check that the
  published schema matches the models this paragraph describes.

## Security considerations

- The document stops promising a rejection the code did not perform, and now states where the rejection
  happens, which is what a caller uses to decide whether to retry.

## Rollback considerations

- N/A: revert the commit; `deploy/deploy.sh` syncs documents only.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/check_docs_quality.py`
  (Plan Validation plan).
- `uv run pytest tests/mcp_servers/web_search/test_web_search_tool_schema.py -q` — the schema the
  paragraph describes.
- `uv run python tools/detect_stale_references.py` on this procedure document before landing.

## Completion criteria

- Both `:64` and `:97` attribute web-search argument validation to the registered request model that
  `/v1/call_tool` runs, and neither claims a guarantee the boundary does not implement (AC-5).

## Out of Scope

- The web-search code rows (6-9), the git-mcp document (row 10), the policy document (row 12), and the
  audit table identity rows (row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Restate `:64` and `:97` against the registered validator | Completed | 20261213-233447 | 20261213-233447 | Files: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`. Restated the two lines so the claim cites the registered validator on `POST /v1/call_tool` instead of promising a rejection the boundary did not perform, the boundary bullet and the Input contract paragraph. |
| 2 | Add or update tests per Validation plan | N/A | — | — | documentation-only row |
| 3 | Run the documentation checks listed in Validation plan | Completed | 20261213-233447 | 20261213-233447 | N/A, documentation-only change, replaced by `run_validation_gates.py`. `check_docs_structure.py`, `check_docs_consistency.py --domain mcp`, `check_docs_quality.py` and `pytest tests/docs -q` green. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this row is the documentation |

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
- **Requirement ID**: `REQ-007` (documentation states the delivered contract), `AC-5`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

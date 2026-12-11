## Goal
Generate each tool's `inputSchema` from its Pydantic request model so the published schema cannot differ from what the models enforce (REQ-004, generated schema).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The metadata fields `validate_tool_schema_v2()` requires (`status`, `config_dependent`, `is_write`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability`, `policy_version`, `resource_scope_kind`, `resource_scope_keys`) are not derivable from a model, so they stay declared separately.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; the pull-preview plan changes one `preview_capability` value after this row.
- The tool inventory does not change, so the generated block in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is not refreshed here.

## Design decisions
- One builder turns a model into the schema dictionary; descriptions stay the source of the human-readable property text, constraints come from the model fields.
- The published schema publishes only constraints the models enforce, so the equivalence test compares the generated form with the previous hand-written form before the dictionaries are removed.

## Alternatives considered
- Keeping hand-written dictionaries with a drift test: rejected, the Plan's evidence is that the current assertion would pass on an empty response (`tests/mcp_servers/git/test_tools_endpoint.py:54,141`).

## Implementation
### Target file
`scripts/mcp_servers/git/git_tools.py`
### Procedure
Replace each `inputSchema` literal (for example `git_pull` at `:271-291`) with a generated schema from `model_json_schema()`, and keep the static metadata block unchanged.
### Method
Build properties from the model fields, carry `required` from the model's required fields, and keep `resource_scope_keys` mapping unchanged so the schema-2.1 contract still holds. Publish the repository-root requirement and the non-empty branch constraint the models enforce.
### Details
Current shape: hand-written dictionaries over `McpTool`/`McpToolProperty` (`scripts/mcp_servers/models.py`), with `_REPO_PATH_PROPERTY` shared by every tool. The models are in `scripts/mcp_servers/git/git_models.py` (another row of this Plan, which also sets the `extra` policy).

### Companion test files
- `tests/mcp_servers/git/test_tools_endpoint.py`
  - Procedure: add the model-to-schema equivalence test for every Git tool, replacing the assertion that an empty response would satisfy.
  - Validation: `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py tests/mcp_servers/test_tool_schema_contract.py tests/mcp_servers/test_mcp_tool_schema_exports.py`.

## Compatibility considerations
Clients see the same property names; a constraint that was previously unpublished (non-empty branch, the repository root) becomes visible, and an undeclared argument now fails validation because of the `extra` policy.

## Security considerations
No new authority is created: schema generation reads the models, and the fail-closed tool inventory is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Unit/contract | `uv run pytest tests/mcp_servers/test_tool_schema_contract.py tests/mcp_servers/test_mcp_tool_schema_exports.py tests/mcp_servers/git/test_tools_endpoint.py` | Generated schema equals the model constraints |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass; module stays under its 32768 B ceiling |

## Completion criteria
Every runtime model constraint appears in the published schema, and the equivalence test compares the generated schema with the model for all ten Git tools.

## Out of Scope
The `extra` policy itself (the models row) and any change to `registry/manifests/mcp_endpoints.yaml` or `registry/manifests/tool_ownership.yaml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan (companion) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-004` (published schema generated from the models)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `tests/mcp_servers/git/test_tools_endpoint.py`

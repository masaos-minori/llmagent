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
Build properties from the model fields, carry `required` from the model's required fields, and keep `resource_scope_keys` mapping unchanged so the schema-2.1 contract still holds. Publish the repository-root requirement (repo_path stays required) and the constraints the models actually declare.
### Details
Verification against the current source corrected two claims: the models enforce non-empty only on `GitAddRequest.paths` (`minItems: 1`) and `GitCommitRequest.message` (`minLength: 1`); no request model declares a non-empty `branch`, so no such constraint is published here — publishing it would mean adding a rule to the models row, which is a behaviour change outside this row. The generator is `mcp_servers/request_contract.py::build_input_schema()`, the same builder the GitHub tool rows use (`scripts/mcp_servers/github/tools_repository.py`), so `mcp_servers.git.git_tools → mcp_servers.git.git_models` is the only new import. Current shape before the change: hand-written dictionaries over `McpTool`/`McpToolProperty`, with one shared `repo_path` property constant reused by every tool; that constant is removed by this row, so the model field description is the single source.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-153007 | 20261211-153007 | Each inputSchema is build_input_schema(<request model>) from mcp_servers/request_contract.py (the same builder the GitHub tool rows use); the static metadata block is unchanged. _REPO_PATH_PROPERTY is gone because the model field description is now the single source. Published text differences from the hand-written form: descriptions are the model field descriptions (e.g. 'Max commits to return' without the '(1-200)' note), and each schema now carries additionalProperties: false plus minimum/maximum and minItems where the model declares them. |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-153007 | 20261211-153007 | test_tools_endpoint.py: model-to-schema equivalence test for all ten git tools (schema equality, required set, additionalProperties, per-field description and constraint publication), and the vacuous truthiness assertion replaced by the tool-name set. 53 passed across test_tools_endpoint.py, test_tool_schema_contract.py, test_mcp_tool_schema_exports.py, test_tool_schema.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-153007 | 20261211-174200 | Fast gates pass for this file (ruff/format, bandit clean, lint-imports 10 kept, 12 static checkers, module under its 32768 B ceiling). Full sequence deferred to the plan-batch end run. plan-batch end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12); the generated tool-inventory block in docs/22_mcp/mcp_01_tool_ownership_matrix.md is not refreshed, as Assumptions state. |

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

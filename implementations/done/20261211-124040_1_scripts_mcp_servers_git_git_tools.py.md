## Goal
Declare `preview_capability` `none` for `git_pull` and change its description to the fetch-and-fast-forward wording (REQ-001, REQ-005; AC-1, AC-5).

## Scope
**Release unit**: declaration and contract tests

The declaration change breaks the pins in the test module group named by this document's companion row, so the declaration and its tests are one unit; this row cannot be validated alone.

## Assumptions
- The recommended preview option (UNK-01) is applied: `none`, not a local-only preview, pending owner confirmation.
- The `inputSchema` this entry publishes is generated from `GitPullRequest` by the completed policy-config-contract plan (`implementations/20261211-091411_08_scripts_mcp_servers_git_git_tools.py.md`): `build_input_schema(GitPullRequest)` at `scripts/mcp_servers/git/git_tools.py:181`, so the `dry_run` property leaves the published schema when the companion Plan row removes the model field; this document does not edit the schema block itself. (Corrected 2026-12-12: at current source the entry has no `dry_run` property literal, the schema is generated, which confirms the assumption.)
- `none` is already a member of `PREVIEW_CAPABILITY_VALUES` in `scripts/shared/tool_metadata.py:73`, so no vocabulary change is needed.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the sibling Git MCP plans read `git_tools.py` for their own tool entries; this row changes only the `git_pull` entry.

## Design decisions
- Only two fields of the entry change: `preview_capability` and `description`. The remaining metadata block (`is_write`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `resource_scope_keys`) is unchanged, so the approval-tier and dedup behavior the plan pins stay intact.
- The retry dimension is read, not edited. Corrected 2026-12-12: `git_pull` is not a member of `RETRYABLE_TOOLS` (`scripts/shared/tool_constants.py:192-205` lists only the file_write, file_delete, and rag_pipeline tools); its retry behavior is the entry's declared `retry_policy` `never`, and its set membership is `GIT_WRITE_TOOLS` at `scripts/shared/tool_constants.py:117-125`. Neither set changes.

## Alternatives considered
- Keeping `dry_run` in the schema while declaring `none`: rejected — a declaring `none` tool that still accepts `dry_run` gives the handler an argument with no contract, which contradicts the single-contract requirement (REQ-005).

## Implementation
### Target file
`scripts/mcp_servers/git/git_tools.py`
### Procedure
In the `git_pull` entry at `scripts/mcp_servers/git/git_tools.py:179-195`, change `preview_capability` at `:190` from `"dry_run"` to `"none"` and replace the description `"Pull from remote. Requires read_only=false in config."` at `:180` with the fetch-and-fast-forward wording: fetch from the authorized remote and fast-forward only, with the `read_only=false` condition stated as it is for the other write tools.
### Method
Literal edit of two values in the tool-list entry; no code path, no new import. The entry stays in the same position so `tools/check_docs_quality.py`'s tool-drift comparison against the documentation row of this Plan still pairs the same entry.
### Details
Verified shape at HEAD `7f6e7ee35` (re-verified 2026-12-12): the `git_pull` entry is `git_tools.py:179-195`, `preview_capability` `"dry_run"` at `:190`, description `"Pull from remote. Requires read_only=false in config."` at `:180`, and `inputSchema` built from `GitPullRequest` by `build_input_schema()` at `:181`, so the published `dry_run` property is the model field the companion row removes. Line numbers drifted from the plan's `:269-305`/`:300`/`:279-282` evidence, which recorded a literal `dry_run` property before the generated-schema row landed; the claims themselves hold at the current source.

### Companion test files
- `tests/mcp_servers/git/test_tools_endpoint.py`
  - Procedure: add `test_git_pull_preview_capability_and_description (new)` following the Git endpoint assertion pattern at `tests/mcp_servers/git/test_tools_endpoint.py:154-205`: read the `git_pull` entry from the `/v1/tools?include_disabled=true` response, assert `preview_capability` is `none` and the description states fetch and fast-forward, asserting on the full entry the response carries because `build_tools_response()` spreads the tool dict at `scripts/mcp_servers/server.py:561`.
  - Validation: `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py`

## Compatibility considerations
Clients that read the published metadata see a changed capability and description for `git_pull` only; the other nine Git tool entries are unchanged. `tests/agent/_producer_registry.py` builds the Agent registry from the producer `TOOL_LIST` declarations, so the Agent-side tests read this change without their own edit; that file is not a modification target. Existing pins that call `git_pull` with `dry_run: true` break by this Plan's intended single-contract behavior (the plan's Risks section); the test rows of this Plan own the replacement pins.

## Security considerations
None added: the change removes pre-approval execution, so no remote, DNS, socket, or credential-helper access can occur before approval (AC-1). No credential, connection, or remote surface is opened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Integration | `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py` | `git_pull` reports `preview_capability` `none` and the fetch-and-fast-forward description |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The published `git_pull` entry declares `none`, states one fetch-and-fast-forward contract, and the companion assertion pins both values; all other Git tool entries pass their existing assertions unchanged.

## Out of Scope
The `GitPullRequest` model field removal, the formatter path, the handler, the documentation row, and the approval-preflight case, which are separate rows of this Plan; the generated-schema conversion, which is the completed policy-config-contract plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | `preview_capability` set to `none` and the description replaced with the fetch-and-fast-forward wording in the `git_pull` entry of `TOOL_LIST`. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | Companion test row executed: `test_git_pull_declares_no_preview_capability` added to `tests/mcp_servers/git/test_tools_endpoint.py`, read through the runtime registry. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py` passes. Gates pass; diff-cover is 100% on the changed lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation row is another Plan row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Preview approach proceeds with the recommended `preview_capability` `none` pending owner confirmation (UNK-01) | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: `issues/done/20261207-121305_gitreview001_git-pull-preview-ff.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-083348_gitreview001_git-pull-preview-ff.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-124040
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `tests/mcp_servers/git/test_tools_endpoint.py`

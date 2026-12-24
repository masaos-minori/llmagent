## Goal
Pass the tool-derived `ignore_dirty` at Stage 5 (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Stage 5 call at line 221 and one import.

## Assumptions
- `run(tool_name, ...)` has `tool_name` in scope at Stage 5 (the plan checked it).

- The owner decision (UNK-01) is taken as the recommended option by the user's instruction on 2026-12-24 to proceed with the recommendation; no approval text is written, the ADR carries a pending bullet tied to the new ledger entry.
- Implement documents 01 and 02 first (docs only); run the rewritten compliance test only after documents 03 and 04 are done.

## Design decisions
- Derive the flag in the pipeline, which knows the tool; the state stays tool-agnostic.

## Alternatives considered
- Per-tool strategy objects, or a `tool_name` parameter on the state: rejected in the Plan Design (over-engineered; the state is a snapshot).

## Implementation
### Target file
`scripts/mcp_servers/git/write_protection_pipeline.py`

### Procedure
- Import `DIRTY_GUARDED_TOOLS` (new in the earlier document) from `mcp_servers.git.repository_state` (extend the existing import from that module if present, check with `rg -n "^from|^import" scripts/mcp_servers/git/write_protection_pipeline.py`; otherwise add a new line).
- Change the call to `self._state.verify_preconditions(dry_run, allow_detached_head, ignore_dirty=tool_name not in DIRTY_GUARDED_TOOLS)` and update the Stage 5 comment.

### Method
- Use Edit on the call expression.

### Details
- An unknown or future write tool is therefore not dirty-guarded; ADR-012 DD-05 states the table, so adding a guarded tool is a decision-text change.

## Compatibility considerations
- `verify_preconditions(dry_run, allow_detached_head)` stays valid: `ignore_dirty` is a keyword with default False, so existing two-argument callers and mocks are unaffected.

## Security considerations
- The dirty guard stays on for `git_checkout` and `git_pull`; Stage 3 (protected branch, destination) and the detached-HEAD guard are not touched.

## Rollback considerations
- Revert the commit; the ADR pending bullet and its ledger entry are removed together with it.

## Validation plan
- `uv run pytest tests/mcp_servers/git -q`
- `uv run lint-imports` (no new cross-layer import: both modules are in the same package)

## Completion criteria
- The pipeline passes the keyword; `git_checkout` and `git_pull` still reject a dirty tree.

## Out of Scope
- Other stages.

- `git_push` behavior on a dirty tree beyond Stage 5 (UNK-02), the Stage 3 and Stage 7 rules, deployment of the git MCP server.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095250_adrrev002_git-dirty-guard-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100104_adrrev002_git-dirty-guard-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102410
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`

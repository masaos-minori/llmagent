## Goal
Let Stage 5 skip only the dirty check for unguarded tools (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Module constant `DIRTY_GUARDED_TOOLS` (new) and `RepositoryState.verify_preconditions` (line 218).

## Assumptions
- The file is 23306 B and the module size gate is 32768 B; the change adds under 15 lines.

- The owner decision (UNK-01) is taken as the recommended option by the user's instruction on 2026-12-24 to proceed with the recommendation; no approval text is written, the ADR carries a pending bullet tied to the new ledger entry.
- Implement documents 01 and 02 first (docs only); run the rewritten compliance test only after documents 03 and 04 are done.

## Design decisions
- `DIRTY_GUARDED_TOOLS = frozenset({"git_checkout", "git_pull"})` is declared next to the other module constants and exported for the pipeline.
- `ignore_dirty: bool = False` is a third parameter after `allow_detached_head`.

## Alternatives considered
- Per-tool strategy objects, or a `tool_name` parameter on the state: rejected in the Plan Design (over-engineered; the state is a snapshot).

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`

### Procedure
- Add `DIRTY_GUARDED_TOOLS` (new) below the imports with a one-line comment naming ADR-012 DD-05.
- Add `ignore_dirty: bool = False` to `verify_preconditions`; change the dirty branch to `if self.is_dirty and not ignore_dirty:`.
- Rewrite the docstring paragraph: the dirty guard applies when `dry_run` is False and `ignore_dirty` (new) is False; the detached-HEAD rule is unchanged.

### Method
- Use Edit on the signature, the dirty condition, and the docstring lines 227-229.

### Details
- `ignore_dirty` (new) never relaxes the detached-HEAD check.
- Keep the return values and rejection codes identical.

## Compatibility considerations
- `verify_preconditions(dry_run, allow_detached_head)` stays valid: `ignore_dirty` (new) is a keyword with default False, so existing two-argument callers and mocks are unaffected.

## Security considerations
- The dirty guard stays on for `git_checkout` and `git_pull`; Stage 3 (protected branch, destination) and the detached-HEAD guard are not touched.

## Rollback considerations
- Revert the commit; the ADR pending bullet and its ledger entry are removed together with it.

## Validation plan
- `uv run pytest tests/mcp_servers/git -q`
- `uv run ruff check scripts/mcp_servers/git/repository_state.py` and `uv run mypy scripts/mcp_servers/git/repository_state.py`

## Completion criteria
- `verify_preconditions(ignore_dirty=True)` returns ok on a dirty tree and still rejects a detached HEAD; the default behavior is unchanged.

## Out of Scope
- `verify_postcondition` and the snapshot code.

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
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`

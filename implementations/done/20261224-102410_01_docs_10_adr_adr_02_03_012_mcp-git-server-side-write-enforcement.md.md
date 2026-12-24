## Goal
State the per-tool dirty-guard table in ADR-012 as a pending amendment (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- DD-05 (line 59), INV-05 (line 135), and one new bullet in `### Approval Record`.

## Assumptions
- The new ledger ID is the one document 02 allocates; check the next free `AAL-NNN` in governance_03 Part 5 before writing (AAL-044 was last at plan time).

- The owner decision (UNK-01) is taken as the recommended option by the user's instruction on 2026-12-24 to proceed with the recommendation; no approval text is written, the ADR carries a pending bullet tied to the new ledger entry.
- Implement documents 01 and 02 first (docs only); run the rewritten compliance test only after documents 03 and 04 are done.

## Design decisions
- Edit the last sentence of DD-05 and the INV-05 text; add a `Current Decision Approval (pending)` bullet citing the ledger ID, with no approver, date, or approval wording.

## Alternatives considered
- Per-tool strategy objects, or a `tool_name` parameter on the state: rejected in the Plan Design (over-engineered; the state is a snapshot).

## Implementation
### Target file
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Procedure
- In DD-05 replace the last sentence ('Without a `dry_run`, a Dirty Worktree is always rejected ...') with: without a `dry_run`, a Dirty Worktree is rejected for `git_checkout` and `git_pull` only; `git_add`, `git_commit`, and `git_push` are not subject to the Dirty Worktree guard; a Detached HEAD is rejected unless the call sets `allow_detached_head`.
- In INV-05 keep the Detached HEAD clause for all write tools and restrict the Dirty Worktree clause to `git_checkout`/`git_pull`, consistent with DD-05.
- Append after the 2026-12-12 amendment bullets: `- **Current Decision Approval (pending)**: ADR-012 DD-05 and INV-05 apply the Dirty Worktree guard to git_checkout and git_pull only; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.`

### Method
- Use Edit on the three exact strings; the pending bullet goes in the same list as the other Approval Record bullets.

### Details
- Do not touch the `## Approval` heading text; `check_adr_preservation.py` is not a gate for this edit (it always errors on Approval changes), review the diff by hand.
- Update the INV-05 test-citation row of the Invariant Matrix only if the cited test names change (they do not).

### Companion test files
- `tests/mcp_servers/git/test_git_security_compliance.py`
  - Procedure: Rewrite `test_newly_reachable_write_tool_denied_under_dirty_worktree` (line ~2711) into `test_add_commit_allowed_under_dirty_worktree` (new): same parametrization, assert `response.json().get("error_type") != "dirty_worktree_denied"` and that the tool's message does not contain `dirty worktree`; keep the read-tool test unchanged. At line ~580 widen the lambda to `lambda dry_run, allow_detached_head, **kw:` and forward the keyword arguments to `RepositoryState.verify_preconditions`.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q` after documents 03 and 04; also add one parametrized case proving `git_checkout` and `git_pull` still return `dirty_worktree_denied` through the same HTTP path.

## Compatibility considerations
- `verify_preconditions(dry_run, allow_detached_head)` stays valid: the ignore_dirty keyword is a keyword with default False, so existing two-argument callers and mocks are unaffected.

## Security considerations
- The dirty guard stays on for `git_checkout` and `git_pull`; Stage 3 (protected branch, destination) and the detached-HEAD guard are not touched.

## Rollback considerations
- Revert the commit; the ADR pending bullet and its ledger entry are removed together with it.

## Validation plan
- `uv run python tools/check_adr_structure.py` and `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- DD-05 and INV-05 state the table; the pending bullet cites the new ledger ID; no approval wording was added.

## Out of Scope
- Any other Decision Detail; Related ADRs.

- `git_push` behavior on a dirty tree beyond Stage 5 (UNK-02), the Stage 3 and Stage 7 rules, deployment of the git MCP server.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-095250_adrrev002_git-dirty-guard-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100104_adrrev002_git-dirty-guard-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102410
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `tests/mcp_servers/git/test_git_security_compliance.py`

## Goal
Register the pending amendment in the approval ledger (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5 approval ledger, after the last entry.

## Assumptions
- The next free ID is read from the file at implementation time; entries are ascending and three digits.

- The owner decision (UNK-01) is taken as the recommended option by the user's instruction on 2026-12-24 to proceed with the recommendation; no approval text is written, the ADR carries a pending bullet tied to the new ledger entry.
- Implement documents 01 and 02 first (docs only); run the rewritten compliance test only after documents 03 and 04 are done.

## Design decisions
- Copy the field layout of the last entry exactly; approver and date `Not recorded`.

## Alternatives considered
- Per-tool strategy objects, or a `tool_name` parameter on the state: rejected in the Plan Design (over-engineered; the state is a snapshot).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add an entry `#### AAL-NNN` with ID, ADR `ADR-012`, Decision (the DD-05/INV-05 per-tool Dirty Worktree guard table), Approver `Not recorded`, Date `Not recorded`, Scope `Decision Detail #5 and INV-05`.

### Method
- Insert directly after the last `#### AAL-` entry and before `## Resolution Rules`.

### Details
- If governance_03 was already edited by another plan of this batch, take the next free number after theirs; the ID in document 01 MUST match.

## Compatibility considerations
- `verify_preconditions(dry_run, allow_detached_head)` stays valid: the ignore_dirty keyword is a keyword with default False, so existing two-argument callers and mocks are unaffected.

## Security considerations
- The dirty guard stays on for `git_checkout` and `git_pull`; Stage 3 (protected branch, destination) and the detached-HEAD guard are not touched.

## Rollback considerations
- Revert the commit; the ADR pending bullet and its ledger entry are removed together with it.

## Validation plan
- `uv run python tools/check_adr_structure.py` (cited ID has an entry)
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists with the layout of its neighbors and document 01 cites its ID.

## Out of Scope
- Closing any other entry; Part 5 prose.

- `git_push` behavior on a dirty tree beyond Stage 5 (UNK-02), the Stage 3 and Stage 7 rules, deployment of the git MCP server.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

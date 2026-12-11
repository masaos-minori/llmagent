## Goal
Amend the ADR-012 decision statements so they agree with the contracts the sibling plans deliver: the dry-run exception scope without `git_pull`, conflict detection removed from the pull contract, and the `target` identity form (REQ-001, REQ-007; AC-1, AC-7).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the ADR must agree with the `docs/22_mcp/mcp_04_05_git.md` row, which is the current-specification record, so validating the ADR alone certifies nothing.

## Assumptions
- The row is an amendment of decision statements to match delivered contracts, following `docs/00_governance/governance_01_documentation-policy.md`; it does not reopen an approved decision.
- UNK-02 recommended option carried into this document: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` requires cited entry IDs only for pending approvals, and ADR-012 carries no pending-approval bullet at HEAD `31b542d65`, so no governance approval entry is required as long as the statements restate contracts already approved through the sibling plans; the governance rules are read at implementation time to confirm.
- Decision 2's refspec rejection stays valid as a branch-argument rule; the tests' invalid `args` `refspec` key is a separate schema violation owned by the compliance row and is not the decision's refspec syntax.
- Documentation is current-specification-only English.

## Design decisions
- Each amended statement cites the delivered contract, not this Plan's own wording, so the ADR agrees with the `docs/` row by construction: decision 5 names the tools whose `dry_run` argument survives, decision 6 states the pull contract as fast-forward-only with conflict detection unreachable, and decision 7 names the persisted `path_identifier()` identity recorded through `scripts/audit_store/events.py:102-103` with `canonical_target` kept as the separate normalized value.
- The amendment keeps the decision numbering and the ADR structure unchanged so `tools/check_adr_structure.py` passes without a rewrite.

## Alternatives considered
- Adding a new decision for the delivered contracts: rejected — AC-7 requires decisions 5, 6, and 7 to agree with the delivered contracts, and a new decision would restate an approved scope twice.
- Filing a governance approval entry: rejected for now as the recommended option, because the statements restate contracts already approved through the sibling plans; revisit at implementation time if the governance rules read differently (UNK-02).

## Implementation
### Target file
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
### Procedure
- Decision 5 at `:59`: remove `git_pull` from the `dry_run` precondition exception scope, since the completed pull plan removes the `dry_run` field from `GitPullRequest` and the `extra` policy makes a `dry_run` argument a typed `validation_error` rejection; the exception stays for the tools that keep `dry_run`.
- Decision 6 at `:60`: state that postcondition verification confirms the resulting branch or HEAD, and that conflict detection is removed from the pull contract because a fast-forward-only pull cannot leave unmerged entries.
- Decision 7 at `:61`: state that the `target` field carries the `path_identifier()` identity recorded through the audit event shape, with `canonical_target` kept as the separate normalized value, matching the corrected `docs/22_mcp/mcp_04_05_git.md` row.
- Cite the sibling plans' registered codes and outcomes in the amended statements, and confirm the `docs/` row's corrected audit section agrees with each amended decision.
### Method
Three statement-level amendments inside the existing decision list; decision numbering, section headings, and the ADR acceptance-evidence standard per `docs/00_governance/governance_01_documentation-policy.md` stay unchanged. Read the governance rules at implementation time before editing (UNK-02).
### Details
Sites at HEAD `31b542d65`: decisions 5, 6, 7 at `:59-61`; no pending-approval bullet; decision 2 unchanged; decision 5's `allow_detached_head` clause and the Stage-order decision 9 are untouched.

## Compatibility considerations
The ADR has 62 scan consumers, citation-only; the structure checker and the governance documents are read before editing. The decision statements must agree with the `docs/` row, which is the current-specification record; this row does not re-edit that row.

## Security considerations
None added: the change amends documentation statements.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_docs_quality.py` | Markdown and link checks pass; the amended decisions name the delivered contracts |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_adr_structure.py` | ADR structure passes (AC-7) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass |

## Completion criteria
Decisions 5, 6, and 7 agree with the delivered contracts and with the corrected `docs/22_mcp/mcp_04_05_git.md` row, the structure checker passes, and the governance read confirms no approval entry is required for statements that restate already-approved contracts.

## Out of Scope
Decision 2's branch-argument rule; the `docs/22_mcp/mcp_04_05_git.md` corrections owned by the sibling docs row; the governance documents, which are read-only Reference Files rows; the test modules, which are other rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Part of the declared release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Verification row: the docs checkers are the tests. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This document is the documentation row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | UNK-02: governance approval entry for the decision amendments — recommended option: none required, pending the governance read at implementation time | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-007`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

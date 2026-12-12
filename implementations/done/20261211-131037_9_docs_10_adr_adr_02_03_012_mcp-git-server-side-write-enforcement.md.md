## Goal
Amend the ADR-012 decision statements so they agree with the contracts the sibling plans deliver: the dry-run exception scope without `git_pull`, conflict detection removed from the pull contract, and the `target` identity form (REQ-001, REQ-007; AC-1, AC-7).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the ADR must agree with the `docs/22_mcp/mcp_04_05_git.md` row, which is the current-specification record, so validating the ADR alone certifies nothing.

## Assumptions
- The row is an amendment of decision statements to match delivered contracts, following `docs/00_governance/governance_01_documentation-policy.md`; it does not reopen an approved decision.
- UNK-02 recommended option carried into this document: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` requires cited entry IDs only for pending approvals, and ADR-012 carries no pending-approval bullet at HEAD `31b542d65`, so no governance approval entry is required as long as the statements restate contracts already approved through the sibling plans; the governance rules are read at implementation time to confirm.
  Resolved at implementation time by the governance read: `docs/00_governance/governance_01_documentation-policy.md` "ADR Decision and Invariant Identifiers" states that a changed decision text "still needs one [an approval record] in the same change", and that "when a list is amended, every item in it carries its identifier in the same change". The approved resolution the repository owner chose for this row is the full-consistency form: `DD-01` to `DD-10` labels every item of ADR-012's decision list, the three amended decisions plus the two invariants and the audit consequence that restate them are corrected in the same change, and the Approval Record gains three `Current Decision Approval (amendment, 2026-12-12)` bullets recorded as a task-level approval decision (repository owner) given as part of the documented task `gitreview007_git-tests-docs-sync`. No `AAL-NNN` ledger entry is created, because no decision text is left awaiting approval; the 2026-12-06 precedent bullets at `:203-204` show the same recording form after their ledger entries closed.
- Measured at implementation time: `tools/check_adr_preservation.py` is the gate for a change "shortened or reworded without intending to change its decisions" (`rules/tool-gates.md`), and it is not wired into pre-commit or CI. Run against `HEAD` it reports exactly the item-level findings this approved decision change intends — `INV-05 text changed`, `INV-07 text changed`, the added `scripts/mcp_servers/audit.py::path_identifier()` citation, and the `Approval` section change — plus the `Decision`/`Invariants` WARNINGs and the eight citation-attribution WARNINGs the identifier labeling produces. The sentence-level mapping those WARNINGs ask for is recorded in this document's Procedure section. `tools/check_adr_structure.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_authority.py`, `tools/check_adr_reference.py`, and `tools/check_docs_quality.py` report no finding for this file.
- Measured at implementation time: the frozen anchors `:59-61` still match at HEAD, and the statements that restate the same contracts sit at `:127` (`Security Consequences`), `:135` (`INV-05`), `:137` (`INV-07`), `:159` (`Data Ownership and Persistence`), and `:189` (`Review Triggers`). `docs/10_adr/adr_01_index.md` cites only `ADR-012 INV-01` to `INV-04`, so the amended `INV-05` and `INV-07` need no index change.
- Decision 2's refspec rejection stays valid as a branch-argument rule; the tests' invalid `args` `refspec` key is a separate schema violation owned by the compliance row and is not the decision's refspec syntax.
- Documentation is current-specification-only English.

## Design decisions
- Each amended statement cites the delivered contract, not this Plan's own wording, so the ADR agrees with the `docs/` row by construction: decision 5 names the tools whose `dry_run` argument survives, decision 6 states the pull contract as fast-forward-only with conflict detection unreachable, and decision 7 names the persisted `path_identifier()` identity recorded through `scripts/audit_store/events.py:102-103` with `canonical_target` kept as the separate normalized value.
- The amendment keeps the decision numbering and the ADR structure unchanged so `tools/check_adr_structure.py` passes without a rewrite.

## Alternatives considered
- Adding a new decision for the delivered contracts: rejected — AC-7 requires decisions 5, 6, and 7 to agree with the delivered contracts, and a new decision would restate an approved scope twice.
- Filing a governance approval entry: rejected for now as the recommended option, because the statements restate contracts already approved through the sibling plans; revisit at implementation time if the governance rules read differently (UNK-02).
  Resolved at implementation time: no `AAL-NNN` ledger entry was created, because a ledger entry records a change still awaiting approval; the approval was instead recorded in the same commit as three task-level `Current Decision Approval (amendment, 2026-12-12)` bullets, the form the 2026-12-06 amendments used after their own ledger entries closed.
- Amending only decisions 5, 6, and 7 and deferring the stale `INV-05`, `INV-07`, and `Security Consequences` statements to a follow-up Issue: rejected — `docs/00_governance/governance_01_documentation-policy.md` states that "Every current-contract section of an ADR (Decision, Invariants, Failure Policy, Verification) must be complete on its own", so leaving the invariants contradicting the amended decisions would keep the ADR internally inconsistent; the repository owner chose the full-consistency form.

## Implementation
### Target file
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
### Procedure
Applied as a 21-pair statement-level script `/tmp/opencode/keep/adr012_edit.py`, plus a follow-up that widened the citation form to `scripts/mcp_servers/audit.py::path_identifier()` (4 sites) after `tools/check_adr_invariant_matrix.py` reported the short form as an unresolved pytest-node citation. Sentence-level mapping for each amended statement, which is what `tools/check_adr_preservation.py` WARNINGs ask for:

- Decision 5 (now `DD-05`): added "it reaches only the tools that declare a `dry_run` argument (`git_add`, `git_commit`, `git_checkout`, `git_push`)" and "`git_pull` declares no `dry_run` argument and its service path never passes a preview value, so no pull call takes this exception and Stage 5 always decides a pull; a `dry_run` argument sent to `git_pull` is ignored rather than refused, because no request model is registered for a Git tool". The Plan wording "the `extra` policy makes a `dry_run` argument a typed `validation_error` rejection" was corrected against the measured delivery: `scripts/mcp_servers/models.py:47-59` is a no-op for unregistered tool names and `scripts/mcp_servers/tool_validators.py:113-126` registers handwritten validators only for `git_commit` and `git_push`. The `allow_detached_head` clause and the Stage-order decision keep their text.
- Decision 6 (now `DD-06`): "confirm the resulting branch/HEAD" became "confirm the resulting branch/HEAD from the facts captured in the fresh post-operation snapshot", and "detect unresolved conflicts" was replaced by "Conflict detection is not a guard of the `git_pull` contract: under the fast-forward-only contract the tool's own apply cannot leave unmerged entries or a merge in progress, so the Stage 7 pull check reads the captured `unmerged_entry_count`, `merge_in_progress`, and `rebase_in_progress` as the verdict on a state the repository already held, and reports a contradiction as `postcondition_mismatch`" — the form `docs/22_mcp/mcp_04_05_git.md:142` records.
- Decision 7 (now `DD-07`): the target identity became "`audit.py::path_identifier()` ... the path relative to the authorized root that textually contains it, or the 16 hex characters used for a hashed value when no configured root contains it", `canonical_target` was stated as "the identity computed from the resolved path", and the caller's sanitized pre-resolution path was named in `requested_target` — the same identity form the sibling docs row records at `:156`.
- Restatements of the amended decisions, corrected in the same change so the ADR is internally consistent (owner-approved full-consistency option): `Security Consequences` audit bullet at `:127` (single `finally` emission through `AuditEmission`, a disabled-tool or argument-validation rejection included, identity rather than an absolute path — matches `docs/22_mcp/mcp_04_05_git.md:156` and `scripts/mcp_servers/git/git_server.py:538`), `INV-05`, `INV-07`, and the `Data Ownership and Persistence` citation at `:159`.
- Identifier labeling required by the governance rule on amended lists: `DD-01` to `DD-10` on every item of `### Decision Details`, and the seven `Decision Details #NN` citations in `Invariants`, `Data Ownership and Persistence`, and `Review Triggers` rewritten as `ADR-012 DD-NN`.
- Approval: three `Current Decision Approval (amendment, 2026-12-12)` bullets recorded as a task-level approval decision (repository owner) given as part of the documented task `gitreview007_git-tests-docs-sync`, following the 2026-12-06 precedent bullets at `:202-204`.
### Method
Statement-level amendments inside the existing decision list; decision numbering, section headings, invariant numbering, and the ADR acceptance-evidence standard per `docs/00_governance/governance_01_documentation-policy.md` stay unchanged. Governance rules read before editing (UNK-02): the amendment carries `DD-NN` identifiers on the whole list, and the approval record is written in the same change as the decision text.
### Details
Sites at HEAD `31b542d65`: decisions 5, 6, 7 at `:59-61`; no pending-approval bullet; decision 2 unchanged; decision 5's `allow_detached_head` clause and the Stage-order decision 9 are untouched. Measured at implementation time against HEAD `0a7b61bc0`: the same anchors held, and `:127`, `:135`, `:137`, `:159`, `:189` carry the restatements this change aligns. All 13 test citations in the `Verification` section resolve to exactly one definition each in `tests/mcp_servers/git/`, so the verification table needs no change. `docs/10_adr/adr_01_index.md` cites `ADR-012 INV-01` to `INV-04` only, so the amended `INV-05`/`INV-07` need no index row. The decision-list body grew 28157 to 31411 bytes (`-11.6%` reported as an increase), because the statements state the delivered contracts rather than shorten wording.

## Compatibility considerations
The ADR has 62 scan consumers, citation-only; the structure checker and the governance documents are read before editing. The decision statements must agree with the `docs/` row, which is the current-specification record; this row does not re-edit that row.

## Security considerations
None added: the change amends documentation statements.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_docs_quality.py` | Pass (measured: "No issues found" over 179 files) |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_adr_structure.py` | Pass (AC-7): measured clean for this file; the three pre-existing warnings belong to `adr_02_01_002_platform-config-isolation.md` |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_adr_invariant_matrix.py` | Pass: measured "No issues found" after the citation form was widened to the full `scripts/mcp_servers/audit.py::path_identifier()` path |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Checker | `uv run python tools/check_adr_authority.py`, `uv run python tools/check_adr_reference.py` | Pass: measured "Authority model OK: no findings." and "No issues found." |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Preservation gate | `uv run python tools/check_adr_preservation.py --base HEAD` | Reports exactly the item-level findings this owner-approved decision change intends — `INV-05 text changed`, `INV-07 text changed`, the added `scripts/mcp_servers/audit.py::path_identifier()` citation, and the `Approval` section change — plus the `Decision`/`Invariants` WARNINGs and the eight citation-attribution WARNINGs, whose sentence-level mapping Procedure records. The gate targets rewording that does not intend a decision change; this change is a decision change with its approval recorded in the same commit. |
| ADR-012 cited tests | Test | `uv run python .github/run_cited_adr_tests.py` | Measured: the cited Git nodes are reached and only the two baseline-registered reds in `tests/mcp_servers/git/test_git_approval_independence.py` (`test_protected_branch_denied_with_no_approval_state`, `test_non_protected_branch_allowed_with_no_approval_state`, baseline entries `:9-10`) fail, and `issues/20261211-225748_gittest001_git-guard-test-assertions.md` owns their conversion. No row 9 change is involved: this row edits no test file and the failing module is not one of its targets. |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass |

## Completion criteria
Decisions 5, 6, and 7 agree with the delivered contracts and with the corrected `docs/22_mcp/mcp_04_05_git.md` row, the statements that restate them (`:127`, `INV-05`, `INV-07`, `:159`) carry the same contracts, every decision item and decision citation uses a `DD-NN` identifier, the Approval Record carries the amendment approvals, and the ADR checkers report no unresolved finding for this file.

## Out of Scope
Decision 2's branch-argument rule; the `docs/22_mcp/mcp_04_05_git.md` corrections owned by the sibling docs row; the governance documents, which are read-only Reference Files rows; the test modules, which are other rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | 21-pair statement script plus the citation-form widening; `DD-01` to `DD-10` labeling, three amended decisions, four restated sites, three approval bullets. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | Verification rows: the ADR checkers and the cited Git tests. All 13 cited nodes resolve to one definition each. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Docs-only row; the ADR checkers, `check_docs_quality.py`, and the batch gate run cover it. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | This document is the documentation row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | UNK-02: governance approval entry for the decision amendments — recommended option: none required, pending the governance read at implementation time | yes | 2026-12-12 |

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

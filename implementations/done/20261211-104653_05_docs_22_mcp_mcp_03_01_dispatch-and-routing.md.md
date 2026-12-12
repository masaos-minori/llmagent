## Goal
State the Git retry rule in the dispatch and routing document: the five Git write tools declare `never`, and the store-failure exception no longer covers them by classification (REQ-007; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The Plan's UNK-03 recommended option proceeds, pending owner confirmation: the dispatch document states that Git writes fall outside the approved ADR-004 storeless fail-open exception by classification, without adding a new exception entry.
- The docs task mapping in `docs/00_index.md` names this file for the retry-class scope (:47 in the reference list); no other document is edited.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the sibling Git MCP plans edit `docs/22_mcp/mcp_04_05_git.md`, not this file.

## Design decisions
- The document stays current-specification-only English and does not restate the write-outcome vocabulary, which is defined only in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` per the existing links.
- The existing retry-classification bullet keeps its structure; the Git case is added as the named example that the rule now enforces in code, replacing the GitHub-only example as the illustration of a `never` declaration.

## Alternatives considered
- Adding a separate Git paragraph: rejected — the rule is the declared-policy rule already stated at `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:79`; a second paragraph would duplicate it and split the proof references.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
### Procedure
In the retry-classification bullet at `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:79`, name the five Git write tools as tools that declare `never` and are therefore never replayed. In the store-failure bullet at `:81`, state that Git writes fall outside the approved ADR-004 fail-open exception by classification, so a degraded-store Git call fails closed.
### Method
Only existing bullets change, keeping the proven-by test references: the store-failure bullet keeps `tests/mcp_servers/test_mcp_dispatch.py::test_store_error_retryable_proceeds_non_retryable_fails_closed` as the proof, and the Git names are the declaration the test row asserts.
### Details
Current shape at HEAD `31b542d65`: the retry-classification bullet at `:79` names only GitHub as the `never` example; the store-failure bullet at `:81` records the exception for retryable tools generally.

Step 3a re-verification at the current revision: the claims hold at the same lines (`:79` retry classification names only GitHub, `:81` store failure). The claims about `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (link-only references, no edit) were re-read and still hold.

## Compatibility considerations
The statements must agree with the code rows of this Plan at the same revision; the docs checker runs against the changed lines.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the retry-class section names the Git rule |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The retry-class section names the Git declarations and the store-failure exclusion, and the docs checks pass.

## Out of Scope
The Git document row of this Plan (`docs/22_mcp/mcp_04_05_git.md`), which states the reconciliation-evidence rule.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-081156 | 20261212-084710 | Files: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` Both bullet edits applied; line drift recorded in Details. |
| 2 | Add or update tests per Validation plan | Completed | 20261212-090348 | 20261212-090348 | No test change; docs checkers pass on the changed file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-090348 | 20261212-090348 | Docs gates Pass (check_docs_quality, contract drift, content policy, stale references). Full suite run 2: 21 failures, all baseline-known; run 1's 3 new failures were load flaky and not baselined. diff-cover: no measurable lines in the diff. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-090348 | 20261212-090348 | This row is the documentation change: the retry-class bullet now names the five Git write tools as `never`, and the store-failure bullet states that Git falls outside the ADR-004 fail-open exception by classification. |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-104653
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

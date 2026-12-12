## Goal
State the completion-audit failure policy the Plan adopts for an applied Git write, replacing the report-through-the-counter statement, and add the Git call boundary to the exactly-once list (REQ-004, REQ-007; AC-4, AC-7).

## Scope
**Release unit**: completion-failure policy

## Assumptions
- The two paragraphs this row changes are the exactly-once list at `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:73` and the audit-write failure policy paragraph at `:75`; the health paragraph at `:77` stays as it is because the counter continues to be published.
- The policy stated is the Plan's recommended option for UNK-01 (follow the other write servers and report `applied_audit_failed`), confirmed by the owner on 20261212; the paragraph records the decision the code implements, not an unconfirmed preference.
- Documentation is current-specification-only English, per `rules/skill-runtime.md` Output language.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed write-outcome-evidence plan wrote the outcome vocabulary referenced here, and no sibling plan edits this file.

## Design decisions
- The Git sentence in the policy paragraph is replaced rather than appended, so the document states one policy per server and does not carry both the retired and the adopted form.
- The existing distinction between the unreachable Writer and a persist refused after the work landed is kept, because the Git boundary reports the second for a landed write; the wording names which of the two the Git boundary reports.
- The outcome vocabulary is not restated here; it stays defined by the outcome table this paragraph already cites.

## Alternatives considered
- Keeping the report-through-the-counter statement and adding the structured outcome as an extra sentence: rejected — the code stops reporting only the count for a landed write, so a paragraph that says only the counter would read as stale.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
At `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:73`, add git-mcp to the servers whose exactly-once guarantee holds at a single boundary, naming the guard created at the start of the call and the single `finally` emission. In the audit-write failure policy paragraph at `:75`, replace the git-mcp sentence with: a refused append is reported through `count_and_report()` as it is today, and when the append was refused after a Git write landed the boundary reports `applied_audit_failed` on the structured field, so a call whose completion record is missing is never reported as a plain success; the guard's refusal is reported rather than raised over an in-flight exception.
### Method
One sentence per paragraph, with the guard named by its module path (`scripts/mcp_servers/audit.py`) and the reported value named by the existing vocabulary citation, so no new term or rule is introduced.
### Details
Current shape at HEAD `31b542d65`: the exactly-once paragraph at `:73` lists web-search-mcp, cicd-mcp, mdq-mcp, and shell-mcp and says other servers record what their server documents state; the policy paragraph at `:75` describes git-mcp as reporting the refusal through the counter only. The Git boundary's code row of this Plan is what makes both statements need the change.

Line drift recorded at execution (20261212): both paragraphs sit at `:75` and `:77` in the current file (172 lines), because earlier cycles added lines above them; the health paragraph that this row leaves unchanged is at `:79`. The git-mcp sentence in the policy paragraph now names the guard, the reported refusal name `audit_unavailable`, and `applied_audit_failed` for a landed write, which is what the code row implements; the paragraph's closing split between `audit_unavailable` and `audit_persist_failed` is unchanged, and the Git case falls on the first side of it because the guard's refusal is an append-time failure.

## Compatibility considerations
The statement must agree with the code row of this Plan at the same revision, and with the completed write-outcome-evidence plan's outcome attribution; the docs checker runs against the changed lines. No other server's sentence changes.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the paragraph names the Git policy and the guard |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The document states the Git completion-audit failure policy the Plan adopts and names the guard at the Git boundary, and the docs checks pass.

## Out of Scope
The Git server document row of this Plan (`docs/22_mcp/mcp_04_05_git.md`), which states the guard at the Git boundary in the server's own audit section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | Part of the declared release unit. Both paragraphs rewritten; the exactly-once list names git-mcp and the guard, and the policy paragraph states the completion-failure reporting the code implements. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change; the docs checker covers this row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | `check_docs_quality.py` and `check_docs_consistency.py --domain mcp` pass; `check_docs_structure.py` needs a glob argument, so the file-level check is the docs gate the Plan's row reports. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212 | 20261212 | This row is the documentation change. |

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
- **Requirement ID**: `REQ-004`, `REQ-007`
- **Source issue**: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082427_gitreview005_git-audit-exactly-once.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111758
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

## Goal
Replace the Preview item with the parity rule, so the document that owns the shell execution contract states that preview applies the same policy decisions as applied execution and skips only the execution-side steps (REQ-011).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the shell execution contract. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- **Step 3a correction (2026-12-09)**: the numbered Preview item at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:91` no longer states the stale claim. It already states that the preview text is built from the normalized vector and the validated `cwd`, and that policy checks run before the preview text is built so a call an applied run would refuse cannot be previewed. The parity rule is therefore already stated; the remaining gap is the enumeration of what preview skips (process creation, resource-limit application, side effects, audit emission, the dedup terminal state) and the key-name-only display sentence. The item is completed, not rewritten.
- Correction, 2026-12-09: audit emission is not one of the skipped steps, so the enumeration this row writes does not name it. The Audit item in the same list (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92`) states one record per authenticated call on every path, including a path that returns before the command runs, and that is the state the code keeps: the per-call guard at the HTTP route appends the record for a preview call too (`scripts/mcp_servers/shell/shell_server.py:351`), while the preview path itself appends nothing (proven by plan row 7). The written item therefore lists the four skipped steps and says which record a preview call gets, so it does not contradict item 9.
- The decision order this row names is the plan builder's stage order (`scripts/mcp_servers/shell/shell_execution_plan.py:301-324`), which evaluates the environment key policy before limit clamping, while the numbered items above list Limits before Environment. The items describe the contract, not the order, so the parity sentence states the order explicitly and the two readings do not conflict. Recorded 2026-12-09.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The enforceability wording depends on UNK-01: the parent observes only the exit result, so the document must say that preview reports the effective values and does not prove enforcement. The proposed wording was confirmed as proposed on 2026-12-09, so the pending-confirmation condition is lifted and the clause may be written.
- The execution-mode statement that a preview takes no dedup acquisition already exists in `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, so this document references that rule instead of restating it (plan Documentation Impact).
- The approval-preview statement in `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` already matches the parity rule, so that document is not a target.
- The same file is written by the frozen shellmcp001, shellmcp002, and shellmcp003 Plans and the active auditsql004 Plan; those rows write the input form and policy contract, the result contract, the audit event contract, and the File delete reference correction. Apply them in plan order (shellmcp001, shellmcp002, shellmcp003) and write only the Preview item here (plan Assumptions, Step 8b judgment).
- This file is the highest-churn documentation target in the Plan (8 commits in 30 days, plan Historical analysis).

## Design decisions
- State parity as one rule over the numbered items the document already owns, so the Preview item reads as the exception-free rule rather than as a weaker path: the same decisions apply, and only process creation, limit application, side effects, audit emission, and the dedup terminal state are skipped.
- Keep the key-name-only display rule in one sentence here, because REQ-009 is the shell display contract, while the masking rule belongs to the Agent document.
- Name the skipped steps in the same order the Plan lists them, so the item cannot be read as skipping a policy decision.

## Alternatives considered
- Keep the current item and add a sentence that a preview now denies refused requests: rejected, because AC-9 requires the Preview item to state the parity rule, and keeping the existing sentence would leave a claim the code contradicts.
- Move the parity rule into the dispatch and routing document: rejected, because `docs/00_index.md`'s task mapping assigns the shell execution contract, including the Preview item, to this document.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Complete the numbered Preview item (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:91`) as the parity rule: preview applies the same decision order as the numbered items above it — normalization, argument shape, executable resolution, working directory, environment key policy, limit clamping, sandbox backend, and identity — and reports the same decision for the same request (REQ-011, AC-9). The parity half of the item is already stated in current source (re-verified 2026-12-09); this step completes it by enumerating the decisions the item does not name. Corrected reading, 2026-12-09.
2. State the skipped steps in one clause: process creation, resource-limit application, side effects, audit emission, and the dedup terminal state, and name the dispatch document as the owner of the dedup statement rather than restating it (REQ-011).
3. State that a request refused by these decisions produces no preview and is reported as the denial the applied path reports (REQ-011, AC-2).
4. State that preview displays environment key names only and the resolved effective working directory, and that the reported limits are the effective values, not a proof that they are enforceable (REQ-009, REQ-011, AC-6, AC-8). Write this clause using the UNK-01 wording, confirmed as proposed on 2026-12-09.
5. Retire the claim that a preview can show a call an applied run would refuse, so no current documentation states it (AC-9). Re-verified 2026-12-09: the claim is already absent from this file, so the step is a confirmation that no other document states it; `grep -rn "can be previewed" docs/` is the check.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document must match the code rows of the same plan at the same release unit; otherwise it states a rule the dry-run branch does not implement.
- The numbered items above the Preview item are owned by the frozen shellmcp001 Plan; this row restates none of them, so the rewrite stays inside the Preview item and one added clause.
- `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` are read-only references here; the wording must not disagree with them.

## Security considerations
- The documented parity rule is the statement that keeps an approval from being granted for a request the policy refuses at the ADMIN tier (plan Reason for Change).

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py` (plan Validation plan, documentation structure gate).

## Completion criteria
- The Preview item states the parity rule, the skipped steps, the denial behavior, and the key-name-only display, and no current documentation states that a preview can show a call an applied run would refuse (REQ-011, AC-9).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The policy decisions themselves, which the frozen shellmcp001 Plan owns and this row consumes.
- The execution-mode and dedup statement, which `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` owns.
- The approval-preview statement, which `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` owns.
- The generated-schema statement, which plan row 14 records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-193500 | 20261209-193500 | Enforceability wording is pending owner confirmation per UNK-01. Applied 2026-12-09. The Preview item at docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:91 now states the parity rule, the decision order as the plan builder's stage order, the four skipped execution-side steps (process creation, resource-limit application, side effects, dedup terminal state), that audit is not skipped and which record a preview call gets, and the key-name-only display with the non-enforceability qualifier. Audit is not listed as skipped, per the recorded correction, so the item does not contradict the Audit item at :92. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. Documentation-only row; the tests are plan rows 6 and 7. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-193500 | 20261209-195000 | Highest-churn documentation target in the Plan (8 commits in 30 days). check_docs_quality, check_docs_structure for this file, check_docs_content_policy, check_docs_consistency --domain mcp, check_docs_japanese, generate_reference_table.py --check and run_validation_gates pass. detect_stale_references reports one pre-existing finding on the target document, source_missing for the backticked /health route in the File delete Security Posture paragraph, present at HEAD before this row. Full-suite run pending at end of batch. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation change; apply after the frozen shellmcp001, shellmcp002, shellmcp003 rows on the same file. This row is the documentation change; the plan rows that write this file are row 13 only. |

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
- **Requirement ID**: REQ-011
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

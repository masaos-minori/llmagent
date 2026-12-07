## Goal
Rewrite the canonical shell execution contract so it states the single normalized input form and the fail-closed behaviors this Plan implements, and add the capability-posture policy statement (REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-008, REQ-013).

## Scope
**Release unit**: fail-closed posture set
One source Markdown document, the canonical definition other documents refer to. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The audit sentence of the execution contract (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92`) and the Layer3 audit references at `:101` and `:108` are the legacy cutover Issue's documentation scope; this row does not rewrite them, and the audit event shape belongs to `shellmcp003`.
- The symlink and duplicate-basename rules written here are the same rules the resolver implements (`UNK-04`), so rows 4 and 25 must be written in the same cycle from the same owner decision; no rule is invented in this document.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep the numbered execution-contract structure (items 1-9) and change the content of the items this Plan redefines, so cross-document references to "the Execution contract" stay valid.
- State the capability posture as policy with its location recorded as absent, because no `init.d/` or `conf.d/` entry exists and no deployment artifact is created (REQ-013).

## Alternatives considered
- Record the behavior change as a Migration Notes entry: rejected, because the document owns the canonical contract and must describe the enforced behavior, and the quality gate forbids migration wording inside an active section.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Item 1 Command (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:84`): state that `argv` is the only request form, that there is no tokenization fallback, and list the REQ-002 rejections (empty vector, NUL and control characters, oversized input, unsupported token forms).
2. Item 2 Argument shape (`:85`): state that an allowlisted base name without a contract entry is denied, so the contract is mandatory rather than optional.
3. Item 3 Working directory (`:86`): state that a validated CWD is required and that inheritance is not a fallback.
4. Item 5 Environment (`:88`): state that `PATH` is server-owned and cannot be overridden by the request, and that loader and interpreter variables (`LD_PRELOAD`, `LD_LIBRARY_PATH`, `PYTHONPATH`, and the platform equivalents) are removed whatever their source.
5. Item 7 Execution user (`:90`): state that an identity that cannot be applied fails startup through the Security Posture rather than logging a warning, and that root is prohibited as the execution identity.
6. Item 8 Preview (`:91`): state that the preview runs after the policy checks, so a call an applied run would refuse cannot be previewed.
7. Add the capability-posture policy statement: the shell process is a Nuitka binary started through the SUBPROCESS startup mode (`config/agent.toml:293`, `deploy/deploy.sh:96`), no service unit or capability setting exists in the repository, and `CAP_SETUID` is required when `execution_user` is used (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:76`).
8. Add the executable-resolution rule for `shell_path` matching the resolver in row 4, including the symlink and duplicate-basename decision.

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Cross-document references must keep working: `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` refer to this document, and `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` is not modified (its `none` statement is already correct).
- Executed 2026-12-08. Items 1, 2, 3, 5, 7, 8 were rewritten as current-state rules; items 4, 6, 9 keep their content. Item 1 states the token and byte limits (128 tokens, 8192 bytes) that row 3 pins as constants, and the token forms `;`, `|`, `&`, `<`, `>`, `(`, `)`, `$`, backtick, backslash, and a quote. Item 5 records that `req.env` is merged below the identity variables and `PATH`, so `PATH` is never overridden, and names the loader set row 4 implements. The executable-resolution and capability-posture statements were added after the numbered contract, and the capability statement names the config and deploy sources without a repository capability grant (REQ-013).
- Derived change confirmed by the owner: the Command-specific guard bullet in the same file said `shell_run` takes a free-form command string, which contradicted the rewritten contract, so it was rewritten to the vector form and the mandatory-contract rule. It is outside the line range this procedure cites.
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document is the single definition callers rely on; the code side must match it at the same release unit, otherwise the documentation asserts behavior the service does not enforce.
- No generated aggregate document carries the shell tool `inputSchema`, so no generated block drifts (`docs/22_mcp/mcp_01_tool_ownership_matrix.md:97`).

## Security considerations
- The documented contract is what an operator reads as the safety guarantee; a statement that a contract entry is optional is what allows an allowlisted command to run (REQ-003).

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same release unit must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for the retired-behavior wording, `uv run python tools/generate_reference_table.py --check`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The canonical contract states the single normalized input form, the mandatory argument contract, the protected environment, the required CWD, the fail-closed identity, preview after checks, and the capability-posture policy statement (REQ-001..REQ-008, REQ-013, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The audit statements of this document (legacy cutover Issue) and the audit event shape (`shellmcp003`).
- The allowlist and startup-check tables in the neighboring documents (rows 26, 27).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; the audit statements in this document are that Issue's scope and are not changed here. Executed 2026-12-08: items 1, 2, 3, 5, 7, 8 written as current-state rules, plus the executable-resolution and capability-posture statements; the Guard bullet was rewritten by owner decision; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; documentation-only row, no test. Executed 2026-12-08: items 1, 2, 3, 5, 7, 8 written as current-state rules, plus the executable-resolution and capability-posture statements; the Guard bullet was rewritten by owner decision; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: items 1, 2, 3, 5, 7, 8 written as current-state rules, plus the executable-resolution and capability-posture statements; the Guard bullet was rewritten by owner decision; docs quality, consistency, content-policy, reference-table, and structure gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - this row is the documentation change. the documentation change this row describes; docs gates pass (2026-12-08). |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-005, REQ-006, REQ-007, REQ-008 (the behaviors the canonical contract states), REQ-013 (capability-posture policy statement)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

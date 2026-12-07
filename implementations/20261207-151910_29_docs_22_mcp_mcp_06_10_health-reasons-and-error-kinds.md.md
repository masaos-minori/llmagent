## Goal
List the reason codes this Plan emits and the shell fail-closed conditions, with the test provenance for both, in the document that owns the reason-code vocabulary (REQ-004, REQ-009).

## Scope
**Release unit**: fail-closed posture set
One source Markdown document. Documentation-only.

## Assumptions
- `scripts/shared/security/result_dto.py` is the single definition of the vocabulary; this document names the codes this Plan emits and points to the source, so it does not become a second authority.
- The existing vocabulary table (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:84-90`) lists the codes the `/health` body reports; the shell codes are the codes the startup flow and the tool-call denial carry, so they are added as a shell-scoped list rather than merged into the health-body table.
- The Verification section records test provenance, so the new statements cite `tests/shared/test_security_result_dto.py` (row 12), which pins the vocabulary, and `tests/mcp_servers/shell/test_shell_security_validation.py` (row 19), which pins the emitted checks.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` rejects Migration Notes wording inside an active section.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Keep the producer/consumer split of the document: the producer emits codes, the consumer may infer from them, and the new shell content is written in the same voice as the existing sections.
- Cross-reference `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` for the check ids instead of restating the startup-validation table (row 27 owns it).

## Alternatives considered
- Copy the full 37-code vocabulary into the document: rejected, because the document states what the producer must emit, and a full copy would drift against the module every time a code is added.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
1. In the Capability States And Reason Codes section (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:71-101`), add the shell-scoped codes this Plan emits: the empty and oversized vector, the NUL and control-character rejection, the unsupported token form, the missing argument-contract entry, the unvalidated CWD, the unappliable execution identity, and the unknown configuration key, with the pointer to `scripts/shared/security/result_dto.py` as the single definition.
2. State the shell fail-closed list as the conditions that make the posture fail before bind, and point to the startup-validation table in `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` for the check ids.
3. Add the test provenance for both statements to the Verification section (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:259-278`).

### Method
Prose and list additions in existing sections; the existing capability-state table is unchanged, so no table-format change.

### Details
- Code names are written in the module's convention (lowercase snake case), matching `scripts/shared/security/result_dto.py:16-45`; the names must match the constants row 1 adds, so this row is written after row 1 names them.
- No code value in the document may carry a command, path, or secret-shaped text, consistent with `assert_non_secret` in `scripts/shared/security/posture_contract.py`.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The pinned count in `tests/shared/test_security_result_dto.py:80` is the guard on the vocabulary; the document lists the codes, the test pins the size, and both must agree after row 1.

## Security considerations
- A denial that reports no code is not attributable to a rule, so the documented vocabulary is what makes a refusal auditable (REQ-004, AC-10).

## Rollback considerations
N/A: revert the commit together with the codes it documents (row 1).

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/generate_reference_table.py --check`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document lists the codes this Plan emits and the shell fail-closed list, with test provenance for both (REQ-004, REQ-009, AC-7, AC-10).

## Out of Scope
- Defining the codes in `scripts/shared/security/result_dto.py` (row 1).
- The startup-validation table (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, row 27).
- Audit-record query guidance, which the document explicitly does not own.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - this row is the documentation change. |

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
- **Requirement ID**: REQ-004 (the closed reason-code vocabulary), REQ-009 (the shell fail-closed conditions)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

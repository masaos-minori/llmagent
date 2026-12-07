## Goal
State the extended write-outcome vocabulary, the shell codes as registry members, `error_type` as the code carrier, and the one rule that derives the audit record's outcome from the code (REQ-005, REQ-009, REQ-010, REQ-011, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the closed vocabularies, the tool-level results table, and the status classification. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The write-outcome table is the section at `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:119` with its table rows at `:123-127` (`outcome_unknown`, `applied_audit_failed`, `confirmed_not_applied`); the plan's line range names the whole section, so the added rows are placed in that table.
- The `Retry` column states the no-auto-retry rule, so only `partially_applied` and `termination_unconfirmed` are described as never auto-retried; `applied` keeps the declared-policy behavior, which is what `scripts/shared/write_outcome.py:33-35` implements (plan row 1).
- The outcome vocabulary row (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:50`) lists the servers that produce `rejected`; shell-mcp joins that list because its record's outcome is now derived, so the row is rewritten rather than appended.
- The tool-level results table (`:91-100`) and the status classification (`:104-115`) are the plan's rows 90-99 and 101-111; the verified current positions are used here, and no row of either table is redefined by this plan.
- The result-fields sentence (`:117`) states `error_type` as `tool`, `transport`, `routing`, or empty; the plan keeps those as fallbacks, so the sentence gains the reported-code case without removing the fallbacks.
- The closed sets themselves are not re-listed here as a shell-specific list: the document states that the shell set is a subset of `ERROR_CODES` defined in `scripts/mcp_servers/shell/shell_error_codes.py`, which is the pattern the mdq subset module already follows (`scripts/mcp_servers/mdq/mdq_error_codes.py:33-45`), so the registry statement stays the single definition.

## Design decisions
- State the derivation rule once, in this document, and have the shell document reference it (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, row 29), so the vocabulary document remains the single definition of the outcome values and the rule that produces them.
- Keep the three-rule branches as one sentence with its three conditions (refusal before the tool's work, failure after it, completed success), so the rule reads as a contract rather than as a per-server behavior list.
- Describe `error_type` as the carrier of a code that is a registry member, and keep the display `detail` separate, because the plan states the code replaces message parsing (AC-5).

## Alternatives considered
- Add a shell-specific table for the fifteen codes: rejected, because the document already declares `ERROR_CODES` as the single closed set every consumer reads, and a per-server table would let the two lists disagree.
- Record the added outcomes as a Migration Notes entry: rejected, because the quality gate forbids migration wording inside an active section and this document must describe the enforced vocabulary.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
1. Write-outcome table (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:123-127`): add `applied`, `partially_applied`, and `termination_unconfirmed` with their meanings, and state the retry column for the two members that join `NO_AUTO_RETRY_OUTCOMES` (REQ-005, AC-4, AC-9).
2. Vocabularies row (`:28`): state that a server's code set is a subset of `ERROR_CODES` and that the shell set is defined in `scripts/mcp_servers/shell/shell_error_codes.py`, with `validate_event()` refusing a value outside the registry (`scripts/audit_store/events.py:266-267`) (REQ-009, AC-5).
3. Result-fields sentence (`:117`): state that `error_type` carries the code the server decided, with `tool`, `transport`, and `routing` as the fallbacks when the server reports nothing (REQ-010, AC-4, AC-5).
4. Add the derivation rule as its own statement: a refusal before the tool's work is `rejected`, a failure after it is `error`, a completed success is `ok`, and both the server writer and the Agent-side writer use the same rule (REQ-011, AC-3).
5. Rewrite the outcome vocabulary row (`:50`) so shell-mcp is named as a producer of `rejected` through the rule, without changing the meaning of `allowed` or `error` for the other servers.

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document is the single definition callers rely on; the code rows of the same plan must match it at the same release unit, otherwise the documentation asserts behavior the store does not enforce.
- `tests/mcp_servers/test_audit_redaction.py` and the docs-tree regression tests read this document's tables; the added rows must keep the table shape the checkers parse.
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (row 29) and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (row 32) reference the rule stated here, so the wording must be settled before those rows are written.

## Security considerations
- The documented outcome derivation is what keeps a partially applied execution from being recorded as a clean success, and the registry statement is what keeps raw exception text and secrets out of a reported code (AC-3, AC-5).

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The write-outcome table lists the three added values with the correct retry column, the registry statement names the shell subset, `error_type` is documented as the code carrier with its fallbacks, and the derivation rule is stated once (REQ-005, REQ-009, REQ-010, REQ-011, REQ-014, AC-4, AC-5, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The shell-specific result contract, which is plan row 29.
- The response-shape statement, which is plan row 31.
- The `CONTROL_ERROR_CODES` vocabulary, which this plan does not change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation-only row; must be written from the same owner decision as the code rows that produce the values. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This row is the documentation change. |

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
- **Requirement ID**: REQ-005, REQ-009, REQ-010, REQ-011, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

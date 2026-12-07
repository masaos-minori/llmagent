## Goal
State which values of the typed result the tool loop reads: the code, the outcome, and the no-auto-retry gate, so the retry decision is documented as the decision the guard makes from a decided value rather than from a response flag (REQ-007, REQ-010, REQ-011, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that documents the loop's retry decision. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The document has no result-value section today (121 lines, headings at `docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md:15-114`); the retry decision is documented in Two-Layer Retry Landscape (`:37-48`) and Consecutive Tool Errors (`:100-103`), so the result-value statement is added rather than corrected.
- The loop reads the outcome today at `scripts/agent/tool_runner.py:425`, where `record_no_auto_retry()` is called, and the guard records only members of `NO_AUTO_RETRY_OUTCOMES` (`scripts/agent/tool_loop_guard.py:330`); the failed-call set is built from `is_error` (`scripts/agent/tool_runner.py:426`, `scripts/agent/tool_loop_guard.py:467-531`), which is the plan's "reads only `is_error` and the outcome set".
- The two new outcome members join the set through plan row 1, so the loop's gate extends without a change in the loop itself; the document states the extended set as the set the guard reads.
- The code reaches the loop through the DTO field validated by plan row 13, so this document names the code as a value the loop can read and does not restate the vocabulary (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, plan row 30).
- The workflow stage retry layer (`scripts/agent/workflow/workflow_engine.py:224,249`) reads the same set; the document's key distinction between the two layers (`:46`) is not changed, because the plan does not make the layers compose.

## Design decisions
- Add the result-value statement as a subsection under Key Constraints, next to Consecutive Tool Errors, because the loop's error counting and the outcome override are read at the same point in the run.
- State the outcome override as a gate that applies to the same (tool, args) key as the failed-call set, which is what `record_no_auto_retry()` does (`scripts/agent/tool_loop_guard.py:323-325`), so the reader sees that the two mechanisms share one key rather than two.
- Keep `is_error` documented with its current meaning, so the document does not read as a description of a change.

## Alternatives considered
- Document the result values in the audit document: rejected, because this document owns the loop's retry decision, and the retry gate is the behavior an operator reads as the guarantee that an unprovable execution is not retried.

## Implementation
### Target file
`docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md`
### Procedure
1. Add a subsection under Key Constraints (`docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md:100-103`) that names the three values the loop reads from the typed result: the code, the write outcome, and the no-auto-retry set.
2. State that the code is the machine-readable fact and the display text is separate, so a loop that reads the code does not parse the message (REQ-010, AC-5).
3. State the no-auto-retry gate as reading the extended set, with the three members the plan adds, and that the declared retry policy is not consulted at that point (REQ-007, AC-4, AC-9).
4. Keep the Two-Layer Retry Landscape table and the key distinction at `:46` unchanged, and keep Consecutive Tool Errors as the `is_error`-based counter, so the two mechanisms stay described as orthogonal.
5. Extend the Keywords list (`:114`) to name the result values the new subsection states.

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- Cross-references to `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (plan row 32) and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (plan row 30) must stay reachable, so the added subsection cites them by relative link in the document's existing form.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- `scripts/agent/tool_loop_guard.py` and `scripts/agent/tool_runner.py` must read the extended set at the same release unit (plan row 1), otherwise the document asserts a gate the guard does not apply.
- `tests/agent/test_tool_loop_guard.py` is the guard's characterization module in the baseline at `tools/test_taxonomy_baseline.txt:154`; this row changes no test, so the baseline entry is unaffected.
- The loop's retry behavior is asserted by `tests/agent/test_tool_loop_guard_wiring.py`; the documented gate must match what that module asserts, which plan rows 27 and 28 cover from the DTO and audit sides.

## Security considerations
- The documented gate is what prevents a call whose outcome cannot be proven from being retried automatically, which is the safety property AC-9 states.

## Rollback considerations
N/A: revert the commit; the document and the vocabulary row of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document states the code, the outcome, and the extended no-auto-retry set as the values the tool loop reads, with the gate applied at the same key as the failed-call set (REQ-007, REQ-010, REQ-011, REQ-014, AC-4, AC-9, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The workflow stage-retry layer and its composition with the guard, which this plan does not change.
- The vocabularies and the derivation rule, which are plan row 30.
- The dispatch-side routing statement, which is plan row 32.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation-only row; must be written from the same owner decision as plan row 1. |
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
- **Requirement ID**: REQ-007, REQ-010, REQ-011, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md`

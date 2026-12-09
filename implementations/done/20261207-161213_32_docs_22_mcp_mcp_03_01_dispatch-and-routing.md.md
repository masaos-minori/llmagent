## Goal
State the handler result as the value the dispatcher reads, and state that outcome-based routing reads the extended no-auto-retry set, so the dispatch document describes the decision the dispatcher makes rather than only the response it builds (REQ-004, REQ-007, REQ-010, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns dispatch and outcome-based routing. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The document has no handler-result statement today: the dispatch flow block (`docs/22_mcp/mcp_03_01_dispatch-and-routing.md:36-49`) ends at the transport result, and the Execution modes section (`:90-97`) defines `execution_mode` and `side_effect_applied` without naming the handler's return shape. The statement is therefore added, not corrected.
- The outcome-based routing bullet (`:74`) is the plan's cited line; it already reads `NO_AUTO_RETRY_OUTCOMES`, so the change is that the set it reads is extended by plan row 1 and the two new members must be named as refused values.
- `side_effect_applied` is already documented as the execution-evidence field (the sentence at `:99`; the mode definitions are `:94-97`), so this row states that its value comes from the mapping's spawn evidence and does not redefine the field. `:74` defers the outcome vocabulary to `mcp_02_03` and states that it is not restated here, so this row keeps that deferral and names no members.
- The code meaning is defined in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (plan row 30), so this document references it rather than restating the vocabulary.

## Design decisions
- Put the handler-result contract in the Tool Call Dispatch Flow section, where the dispatcher's own steps are listed, so the reader sees the shape at the point the dispatcher consumes it.
- Keep the pair form described as accepted, because the existing dispatch tests pin it (`tests/mcp_servers/test_mcp_dispatch.py:186-201`) and plan row 10 accepts both shapes; the document must not state that only the typed form is valid.
- Name the refused outcomes by their membership in the set rather than by a per-server list, so the routing rule stays one rule.

## Alternatives considered
- State the handler result only as a Python dataclass description: rejected, because the document's role is the contract the handler and the dispatcher share, and a shape description without the separation of display text and code would leave the plan's central distinction undocumented.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
### Procedure
1. Tool Call Dispatch Flow (`docs/22_mcp/mcp_03_01_dispatch-and-routing.md:36-49`, the prose after the block starting at `:51`): add the handler-result statement — a handler returns the display text, the classified outcome, the code, and the execution evidence, and the dispatcher normalizes both the pair form and the typed form (`scripts/mcp_servers/dispatch.py`, `_split_handler_result()` at `:285-293`) (REQ-004, AC-4, AC-6).
2. State that the display text and the code are separate values, so a response that embeds the code in the text does not satisfy the contract (REQ-004, AC-5).
3. Outcome-based routing bullet (`docs/22_mcp/mcp_03_01_dispatch-and-routing.md:74`): state that the refusal reads the extended `NO_AUTO_RETRY_OUTCOMES` set, keeping the existing deferral of the vocabulary to `mcp_02_03` (row 30), so no member is named here, and that the served value is read from the persisted `result_code` through `StoredResult` (`scripts/shared/mcp_dedup_rows.py:66`, read at `:104`), which is stated in the response-fields sentence at `:99` (REQ-007, AC-9).
4. Keep the Execution modes definitions (`:94-97`) unchanged, and state in the same section at `:99` that `side_effect_applied` is read from the handler result's execution evidence (REQ-008, AC-6).

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- The pointer to `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` at `:72` stays as it is: row states and replay rules are defined only there, so this document states the routing decision without restating the row definitions. The `result_code` column semantics are plan row 33.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- `scripts/mcp_servers/dispatch.py` must accept both handler shapes at the same release unit (plan row 10), otherwise the documented normalization is not what the dispatcher does.
- `tests/mcp_servers/test_mcp_dispatch.py` (plan row 23) asserts the pair form and the typed form, so the document's wording must match the accepted shapes.
- The response fields are documented in `docs/22_mcp/mcp_02_01_endpoints-and-transport.md:71,74` and read by `scripts/shared/transport_dto.py`; the code field is added there by plan row 31, so the two documents must not describe different field sets.

## Security considerations
- The routing rule is what keeps an execution whose outcome is not provable from being replayed automatically; the documented set is what an operator reads as the never-auto-retried list (AC-9).

## Rollback considerations
N/A: revert the commit; the document and the dispatch rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The dispatch document states the handler result as text plus outcome plus code plus execution evidence with both forms accepted, and the outcome-based routing bullet reads the extended set (REQ-004, REQ-007, REQ-010, REQ-014, AC-4, AC-6, AC-9, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The response-body shape, which is plan row 31.
- The `result_code` column semantics, which are plan row 33.
- The tool loop's consumption of the typed result, which is plan row 34.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-09 | 2026-12-09 | Step 3b recorded before implementation. Citation findings corrected during verification: `_split_handler_result()` at :285-293 was the pre-execution position and row 10 replaced it, so the current normalization is `_normalize_handler_result()` at `scripts/mcp_servers/dispatch.py:305` and the typed result is `HandlerExecutionResult` at `:69`; the step-3 carrier is wrong as written, because `StoredResult` classifies the stored payload, while the served `result_code` is a field of `DedupRow` (`scripts/shared/mcp_dedup_rows.py:66`, read from the row at `:104`) and is projected through `CallStateView` (`:198`), so the document names that read path; and `:99` is the `side_effect_applied` sentence in Execution modes, not a response-fields sentence, so no response-fields statement was added here. Implemented: a new `### Handler result` subsection after the dispatch flow block states the four values, the three accepted shapes, and the separation of display text from the code; the outcome-based routing bullet gained the read path for the served value and states that the refusal reads the set as a whole without naming members, keeping the deferral to `mcp_02_03`; the Execution modes sentence states that the value is the execution evidence read from the handler result. Requirement and AC markers are kept only in this row's Notes because `config/doc_quality_rules.json` `history_marker_in_active_doc` reports `REQ-\d{3}` in an active document. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. The wording was read against the asserted shapes: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` passes, 191 tests, and the pair form is still asserted by `test_pair_handler_carries_the_outcome`, which is the pin cited at :186-201 (now :199-215). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-09 | 2026-12-09 | The four documentation checkers pass, plus `detect_stale_references.py`, `generate_reference_table.py --check` (the generated block in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` was not touched), `check_docs_japanese.py`, and `run_validation_gates.py` with `git add -N`. No test suite run: this row is not part of a release unit and changes no runtime behavior. Every symbol cited is an existing symbol, so no new-symbol marking was needed. The `source_missing: /v1/call_tool` finding is a false positive present on the pre-change file as well. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is itself the documentation change. The response-body shape is row 31, the `result_code` column semantics are row 33, and the tool loop's consumption of the typed result is row 34, so this row states only the read path and defers the vocabulary and the column meaning to `mcp_02_03` and `db_09`, keeping the existing pointer at :72 unchanged. Covered by `docs/00_index.md` task-scope mapping. |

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
- **Requirement ID**: REQ-004, REQ-007, REQ-010, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

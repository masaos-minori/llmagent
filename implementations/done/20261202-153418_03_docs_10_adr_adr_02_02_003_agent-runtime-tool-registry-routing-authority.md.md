# Implementation Procedure: docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md

## Goal
- Rewrite ADR-003's Summary and Decision Detail #18 and add one `### State and Effect` subsection so the ADR states one decision with explicit owners, no implementation history, and the evaluation order (`REQ-004`: one decision with explicit owners; `REQ-005`: the state/effect subsection). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md` on this file: compatible, sequencing dependency — the editorial pass runs after this Plan and may not reverse the wording recorded here.
- A new `### State and Effect` subsection inside `## Decision` is allowed: `tools/check_adr_structure.py` validates the level-2 heading sequence plus the `### Approval Record` heading and `#### AAL-NNN` entry structure, so a level-3 subsection elsewhere in `## Decision` is not validated (Plan Assumption, narrowed on re-check against the tool 2026-12-02; conclusion unchanged).
- The Approval Record content is preserved verbatim; only the normative Summary and Decision Detail #18 wording change (Plan Assumption).
- `docs/10_adr/adr_01_index.md` is regenerated only by `tools/generate_adr_authority.py`; do not hand-edit it (`UNK-05`: regenerate only if drift is reported).

## Design decisions
- The rewritten Summary must stay inside `config/adr_authority.toml`'s limit for ADR-003 ("RuntimeToolRegistry, Tool ownership, and Routing authority within the control plane"); owners named in the Summary must match the Responsibility Boundaries (AC-003).
- The state/effect table is written from the code-verified construction-time reasons (`unavailable`, `disabled`, `posture`, `capability`) so it cannot contradict `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` or `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`; those two docs are checked for drift, not edited (Plan Risk).

## Alternatives considered
N/A: content-policy and authority-limit constraints fix the shape; no alternative wording plan was needed.

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
- Rewrite the Summary so each concept (routing, Dynamic Health, approval, visibility, execution eligibility) has exactly one named owner matching the Responsibility Boundaries (REQ-004).
- Restate Decision Detail #18 as a current prohibition without naming the deleted configuration key as history (REQ-004).
- Add one `### State and Effect` subsection covering the six states, each stating registration, LLM visibility, routability, execution behavior, and restart requirement, plus the posture, construction, and startup-abort evaluation order (REQ-005).

### Method
- Evidence locations in the current file: `:36` (Summary), `:86`, `:88`, `:94-95`, `:333-337` (re-verified 2026-12-02); `config/adr_authority.toml:21`.
- Owners carried into the Summary: routing and discovered metadata to `RuntimeToolRegistry`; reachability and circuit state to `McpServerHealthRegistry` and `ToolExecutor`; per-call approval to `agent/tool_policy.py` and `agent/tool_approval.py`; execution eligibility to the policy and runtime gates (Plan Design).
- Read `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` (startup-abort consequence, single normative authority) and `docs/10_adr/adr_02_01_002_platform-config-isolation.md` before restating Detail #18; do not modify them.

### Details
- Keep one normative statement per rule; map each changed sentence against HEAD in the change report if `tools/check_adr_preservation.py` reports a normative-keyword-count WARNING (Plan Risk, `UNK-06`).
- Do not change invariant IDs or the Approval Record.

## Compatibility considerations
- 69 files reference this ADR; the generated index graphs depend on `config/adr_authority.toml`, which this document does not change. Run the authority check after the rewrite (`UNK-05`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_authority.py` — pass; a Decision-section wording change or a normative-keyword count decrease is a WARNING answered by the sentence-level mapping (Validation plan row for this file).
- `uv run python tools/generate_adr_authority.py --check` — no drift reported (`UNK-05`).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` (`rules/tool-gates.md` docs rows).
- Word search: no current-section occurrence of `fallback|reserved|primary registry` in the changed rows (AC-002, AC-010).

## Completion criteria
- ADR-003 states one decision; the five concepts each have one named owner matching `config/adr_authority.toml`'s limit (AC-003).
- The state/effect subsection states the five effect columns for each of the six states and the evaluation order (AC-004).
- The Approval Record is byte-identical to HEAD except the approved wording changes; all validation commands pass.

## Out of Scope
- The deleted-configuration-key history rows assigned to issue `stalekeydocs001` (Plan Risk, `UNK-04`).
- Any change to `config/adr_authority.toml`, the generated index graphs, or the Approval Record.
- `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` — checked for drift only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Files: docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md (Summary paragraph 2, Decision Detail #18, new `### State and Effect` subsection). Sentence-level mapping for the two check_adr_preservation WARNINGs: (a) Decision section - Detail #18 history parenthetical "(The former config/mcp_dedup.toml [retry_class] dispatcher mirror is removed.)" replaced by the current prohibition "No configuration key supplies the retry class."; the added `### State and Effect` subsection is new text, no decision item removed or reworded; (b) `config/mcp_dedup.toml [retry_class]` no longer appears in the ADR - intended per REQ-004. Approval Record byte-identical to HEAD. Size finding: the file was 31804 B at HEAD against the 32768 B docs limit; the Summary and table were compacted to 33418 B and the per-file exception recorded in tools/_docs_size_exceptions.py at the accepted size with owner approval (2026-12-02). |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | — | End-of-batch full-suite run (single run for the batch): 17375 passed, 4 skipped, 1 failed, coverage TOTAL 96%; diff-cover coverage.xml --compare-branch=master --fail-under=90 = 100% (1 measurable changed diff line). The failure is pre-existing and environment-caused, not produced by this batch: tests/tools/test_inprocess_checks.py globs plans/*.md and plans/ contains only plans/done at HEAD (git ls-tree HEAD plans/ shows plans/done only). One earlier impact-based-run failure, tests/agent/test_repl_input_controller.py::TestMultiline::test_empty_line_and_eof_end_the_continuation, is classified flaky: it failed in the testmon run and passed on re-run and in the full suite. Validation results for this row: check_adr_structure pass; check_adr_preservation 2 WARNINGs mapped in Step 1 Notes; check_adr_authority pass; generate_adr_authority --check no drift; check_docs_quality pass; check_docs_structure pass after the size-exception entry; check_docs_content_policy --strict: no finding in this file; word search clean on the changed sections. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-004` (ADR-003 one-decision rewrite), `REQ-005` (state/effect subsection and evaluation order)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

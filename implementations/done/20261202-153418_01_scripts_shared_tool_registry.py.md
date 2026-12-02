# Implementation Procedure: scripts/shared/tool_registry.py

## Goal
- Reword the module docstring, the `ToolRegistry` class docstring, and the `ToolDefinition` docstring so the module is described as the static ownership reference and drift-validation seed, not a primary registry or route resolver (`REQ-001`: static ownership framing; `REQ-002`: remove history and speculative field purpose). Docstring text and the two `description` / `input_schema` inline field comments only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md` on this file: compatible, sequencing dependency — this document changes docstring wording only; `tooldef001` performs the field removal later.
- Plan cross-plan overlap with `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md` on this file: sequencing dependency — the editorial pass runs after this Plan is implemented and must not reverse its wording.
- No test asserts docstring content (Plan Assumption, verified by searching the related tests for the asserted phrases).

## Design decisions
- Keep the ownership-fact sentence in the `ToolRegistry` class docstring; replace only the "primary registry" and route-resolver framing (`REQ-001`, Plan Risk).
- `ToolDefinition` is documented as exactly the fields validation reads (`name`, `server_key` per `scripts/shared/tool_routing_validation.py`), with no deprecation or future-removal commentary (`REQ-002`).

## Alternatives considered
N/A: wording-only change; no design alternative.

## Implementation
### Target file
`scripts/shared/tool_registry.py`

### Procedure
- Rewrite the module docstring as the reference seed for tool ownership and drift validation.
- Rewrite the `ToolRegistry` class docstring: static ownership reference, one verified production role (drift-detection input), no primary-registry framing.
- Rewrite the `ToolDefinition` docstring: fields with a current consumer only, no speculative purpose.
- Describe `get_server_for_tool()` as a static ownership lookup, not a runtime route resolver.
- Reword the two `# reserved for future use; not populated today` inline field comments on `description` (`:65`) and `input_schema` (`:68`) to state the current contract without a future purpose (adversarial-verification finding 2026-12-02: these comments are the file's only remaining `reserved` occurrences after the docstring rewrite, so the AC-002 word-search condition cannot be met from docstring text alone; text-only comment change, no behavior change).

### Method
- Replace the dated history sentences (the 2026-08-25 and 2026-09-02 statements) with the current-contract wording required by `REQ-002`.
- Evidence locations in the current file: `scripts/shared/tool_registry.py:5`, `:18`, `:14-15`, `:24`, `:49-58`, `:65`, `:68`, `:74`, `:254-259` (re-verified 2026-12-02).

### Details
- `get_server_for_tool()` behavior itself must not change; only its description changes.
- Line numbers shift after the rewrite; verify against the post-change file, not the recorded evidence lines.

## Compatibility considerations
- Several documentation checks and tests cite the current docstring phrases as evidence; rewording changes citation text without changing behavior (`rules/coding.md` conventions apply). Re-run `tools/check_docs_consistency.py` after the change.

## Security considerations
N/A: docstring text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/shared/tool_registry.py` — no findings.
- `uv run mypy scripts/shared/tool_registry.py` — no findings.
- `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py` — pass unchanged (Plan Tests, AC-001/AC-002 impact-based run).
- Word search: `rg -n "primary registry|fallback|reserved" scripts/shared/tool_registry.py` must return no current-section occurrence (AC-002, AC-010 word-search condition).

## Completion criteria
- No current section of the file describes the module as a primary registry or `get_server_for_tool()` as a runtime route resolver (AC-001).
- No current section contains dated history, deprecation, future-removal, or zero-caller commentary (AC-002).
- All validation commands pass.

## Out of Scope
- Any behavior change to `ToolRegistry`, `ToolDefinition`, or `get_server_for_tool()`.
- Removal of `description` / `input_schema` (issue `tooldef001`, out of this Plan's scope).
- The deleted-config-key wording (issue `stalekeydocs001`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-164924 | 20261202-164924 | module/class/ToolDefinition docstrings + the two field comments reworded; module docstring given the em-dash separator required by tools/check_docstrings.py, which made the grandfathered baseline entry stale and it was removed via --update-baseline Files: scripts/shared/tool_registry.py; Step 3a finding: the only remaining `reserved` occurrences after the docstring rewrite were the field comments at :65/:68, so they were added to the Procedure scope |
| 2 | Add or update tests per Validation plan | N/A | — | — | no new test required; impact-based run of existing tests only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-164924 | 20261202-164924 | End-of-batch full-suite run (single run for the batch): 17375 passed, 4 skipped, 1 failed, coverage TOTAL 96%; diff-cover coverage.xml --compare-branch=master --fail-under=90 = 100% (1 measurable changed diff line). The failure is pre-existing and environment-caused, not produced by this batch: tests/tools/test_inprocess_checks.py globs plans/*.md and plans/ contains only plans/done at HEAD (git ls-tree HEAD plans/ shows plans/done only). One earlier impact-based-run failure, tests/agent/test_repl_input_controller.py::TestMultiline::test_empty_line_and_eof_end_the_continuation, is classified flaky: it failed in the testmon run and passed on re-run and in the full suite. Validation results for this row: ruff + ruff format clean; mypy clean; check_docstrings pass; check_docs_consistency --domain shared clean; impact-based selection run: tests/shared/test_tool_registry.py + tests/shared/test_tool_registry_counts.py 16 passed, and tests/shared/test_tool_spec.py + tests/shared/test_route_resolver.py + tests/agent/services/test_routing_drift.py 39 passed in the combined run. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | the documentation change is other rows of the Plan |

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
- **Requirement ID**: `REQ-001` (static ownership framing), `REQ-002` (remove history and speculative field purpose)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `scripts/shared/tool_registry.py`

# Implementation Procedure: scripts/shared/tool_spec.py

## Goal
- Reword the `ToolSpec` docstring as the per-call scheduler projection of a `RuntimeTool` entry, with `is_write` stated as the producer-declared boolean carried unchanged (`REQ-003`: scheduler-projection framing). Docstring text only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap on the paired documentation row is recorded in `implementations/20261202-153418_04_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md`; this file itself is targeted by this Plan only.
- `UNK-02` is resolved: `is_write` is not derived from `side_effect_class`; the value is copied unchanged from the producer-declared field (code-verified).

## Design decisions
- Document exactly the scheduler inputs `ToolSpec` carries and state that it carries no retry policy, reconciliation policy, approval tier, or full tool definition (`REQ-003`).

## Alternatives considered
N/A: wording-only change; no design alternative.

## Implementation
### Target file
`scripts/shared/tool_spec.py`

### Procedure
- State that `ToolSpec` is built per approved call from a `RuntimeTool` entry (the scheduler projection).
- State that `is_write` covers non-filesystem side effects and is carried unchanged from the producer declaration.
- State that `RuntimeTool` is the metadata authority for retry policy, reconciliation policy, tier, and the full definition.

### Method
- Evidence locations in the current file: `scripts/shared/tool_spec.py:14-26` (the docstring); the build path `scripts/shared/runtime_tool_registry.py:225-240`; the non-filesystem example `scripts/mcp_servers/shell/shell_tools.py:58` (`is_write: True`) and `:60` (`side_effect_class: "local_write"`) — the Plan's `:59-60` range omits the `is_write` line, `:59` is `agent_safety_tier` (adversarial-verification finding 2026-12-02).
- Reference the reference files `scripts/shared/runtime_tool.py` and `scripts/shared/resource_scope.py` for the authority and per-call resolution facts; do not modify them.

### Details
- No behavior, fields, or imports change; only the docstring body changes.

## Compatibility considerations
- The paired shared-layer doc row must state the same facts; keep wording consistent with `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` (Plan step 3).

## Security considerations
N/A: docstring text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/shared/tool_spec.py` — no findings.
- `uv run mypy scripts/shared/tool_spec.py` — no findings.
- `uv run pytest tests/shared/test_tool_spec.py` — pass unchanged (Plan Tests, AC-005 impact-based run).
- Word search: `rg -n "filesystem" scripts/shared/tool_spec.py` must return no current-section occurrence of the filesystem-only `is_write` wording (AC-005).

## Completion criteria
- `is_write` is not limited to filesystem writes; `ToolSpec` is described as the per-call scheduler projection and `RuntimeTool` as the metadata authority (AC-005).
- All validation commands pass.

## Out of Scope
- Any change to `ToolSpec` fields, construction, or scheduling behavior.
- The shared-layer documentation rows (Plan rows 4 and 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-170126 | 20261202-170126 | Step 3a verified against source (build path copies is_write unchanged; shell_tools.py :58/:60, Plan :59-60 corrected in Method per Step 3b; no test asserts docstring text). Files: scripts/shared/tool_spec.py |
| 2 | Add or update tests per Validation plan | N/A | — | — | no new test required; impact-based run of existing tests only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-170126 | 20261202-170126 | End-of-batch full-suite run (single run for the batch): 17375 passed, 4 skipped, 1 failed, coverage TOTAL 96%; diff-cover coverage.xml --compare-branch=master --fail-under=90 = 100% (1 measurable changed diff line). The failure is pre-existing and environment-caused, not produced by this batch: tests/tools/test_inprocess_checks.py globs plans/*.md and plans/ contains only plans/done at HEAD (git ls-tree HEAD plans/ shows plans/done only). One earlier impact-based-run failure, tests/agent/test_repl_input_controller.py::TestMultiline::test_empty_line_and_eof_end_the_continuation, is classified flaky: it failed in the testmon run and passed on re-run and in the full suite. Validation results for this row: ruff + ruff format clean; mypy clean; tests/shared/test_tool_spec.py 4 passed; word search: no filesystem-only is_write wording. |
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
- **Requirement ID**: `REQ-003` (ToolSpec as the per-call scheduler projection)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `scripts/shared/tool_spec.py`

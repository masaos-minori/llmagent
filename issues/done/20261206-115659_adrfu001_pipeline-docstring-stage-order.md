# Correct the stage-order statement in the write-protection pipeline docstring

## Priority
Medium

## Summary
The `WriteProtectionPipeline` class docstring says Stages 1 to 3 are handled before the pipeline is constructed. Stage 3 (authorization) actually runs first inside `run()`, after the Stage 4 snapshot. Correct the docstring so it matches ADR-012 Decision Detail 9 and INV-09 as restated on 2026-12-06. No behavior changes.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: `GitService._run_tool` in `scripts/mcp_servers/git/git_service.py` validates the repository path and the write guard (Stages 1 and 2), opens the snapshot with `RepositoryState.snapshot(...)` (Stage 4), and only then builds `WriteProtectionPipeline(state)` and calls `run()`.
- `Explicit in code`: `WriteProtectionPipeline.run()` in `scripts/mcp_servers/git/write_protection_pipeline.py` starts with Stage 3, `RepositoryState.verify_authorization`, which reads state taken from the snapshot (the active branch and the ref-validity flag). Stage 3 therefore cannot run before the snapshot.
- `Explicit in code`: the class docstring of `WriteProtectionPipeline` states that Stages 1-3 (repo path validation, write guard, authorization) are handled before pipeline construction. That is true of Stages 1 and 2 only.
- `Verified by test`: `TestCompletePipelineCoverage` in `tests/mcp_servers/git/test_git_security_compliance.py` passes (three tests) and asserts the order of the stages that the pipeline records, from Stage 3 onward. No test pins the relation between Stage 3 and Stage 4.
- Approved decision: ADR-012 Decision Detail 9 and INV-09 now state the executed order (Stage 1, Stage 2, Stage 4 snapshot, Stage 3 authorization, Stage 5, Stage 5b, Stage 6, Stage 7) and that the stage numbers are labels (owner approval of 2026-12-06).

## Problem
The code comment contradicts the approved ADR and the implementation on where the authorization stage runs. A maintainer reading the docstring could move the authorization step ahead of the snapshot, which the data dependency does not allow, or could conclude that authorization is outside the pipeline.

## Reason for Change
The ADR was corrected on 2026-12-06 and the docstring is now the only remaining statement of the old order. It is a non-critical documentation and code mismatch with no operational trigger, so it is Medium.

## Implementation Intent
Reword the class docstring so it states the responsibility split: the caller validates the path and the write guard and takes the snapshot, the pipeline runs authorization first and then the remaining stages, and audit and structured result are produced after the pipeline completes. Keep the stage numbers as labels, as ADR-012 Decision Detail 9 does. Change only the docstring.

## Target Files or Areas
- `scripts/mcp_servers/git/write_protection_pipeline.py` (the class docstring of `WriteProtectionPipeline`; also check the module docstring for the same statement)

## Required Changes
- Replace the "Stages 1-3 ... handled before pipeline construction" sentence with a statement that matches the executed order above.
- Search the module and `git_service.py` for any other comment that repeats the old order and align it.
- Keep the docstring within the line-length, docstring-format and module-size gates.

## Constraints
- No behavior change: no reordering of stages, no change to stage names or labels recorded in `rejected_at_stage`.
- Comments and docstrings are English only (`rules/coding.md`).
- ADR-012 and the authority model are not edited here.

## Acceptance Criteria
- The class docstring states that Stages 1 and 2 run before the snapshot and that Stage 3 runs first inside the pipeline because it evaluates the snapshot.
- No comment in `write_protection_pipeline.py` or `git_service.py` states that authorization runs before the pipeline is constructed.
- The docstring agrees with ADR-012 Decision Detail 9 and INV-09.
- The git MCP tests still pass and the docstring and module-size checks pass.

## Testing Expectations
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k TestCompletePipelineCoverage` and the rest of `tests/mcp_servers/git/` as a regression run.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the changed file, `uv run python tools/check_docstrings.py` and `uv run python tools/check_module_size.py`.
- Report the exact commands run and any check that could not run.

## Documentation Impact
None beyond the code comment. ADR-012 already states the executed order, so no `docs/*.md` change is needed.

## Out of Scope
- Reordering the pipeline stages or changing which stage authorizes a request.
- Editing ADR-012, its Approval Record, or the authority model.
- Renumbering the stage labels.

## Dependencies
N/A: none. The open plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` lists `scripts/mcp_servers/git/write_protection_pipeline.py` only as a read-only consumer of the outcome constants, so it does not edit the docstring; re-read the file before editing.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change only the docstring and any comment that repeats the old stage order. Do not change code, stage names or labels. Keep the text consistent with ADR-012 Decision Detail 9. Run the git MCP tests and the docstring checks and report exact results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261206-115659
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`

# Generate implementation procedures from a spec and make the batch tools easy to find

## Priority
Medium

## Summary
Writing 12 procedures in one session needed four ad hoc generator scripts, hand-typed `(new)` markers, and a bash loop over `set-step-status`, although `mark_procedure_new_symbols.py`, `build_batch_close_records.py`, and `set_step_status_batch.py` already exist. Add a spec-driven procedure generator and point the workflows at the existing batch tools.

## Background
- `generate_workitem.py --kind implementation-procedure` produces an empty skeleton; the content of 12 procedures was written with scratch scripts built around one shared section builder (Operationally observed).
- `finalize_procedures.py` repeatedly reported `symbol_missing ... suggested: add (new)`; the markers were added with `sed`, while `tools/mark_procedure_new_symbols.py mark --all` exists for exactly that (Operationally observed; `skills/code-implementation/workflow.md` Step 2 names it).
- `generate_issue_batch.py` already creates issues from one Markdown spec file, and `generate_repeated_procedures.py` writes rows with an identical responsibility from one body template (Explicit in code and `tools/TOOL_DESCRIPTIONS.md`).
- At close, 12 `set-step-status` calls were issued in a loop; `build_batch_close_records.py` plus `set_step_status_batch.py` are described in `skills/code-implementation/workflow-edge.md` Batch mode but were not used (Operationally observed). `uv run python tools/find_tool.py batch` lists them, so the gap is the pointer in the step that needs them.

## Problem
Procedure generation, marker insertion, and batch closing are each possible with existing pieces, but no single path connects them, so the executor rebuilds the glue every time.

## Reason for Change
The work is repeated for every Plan (four Plans in one batch needed 12 documents), which `AGENTS.md` Global Rule 7 says to turn into a tool.

## Implementation Intent
Add `tools/generate_procedures_from_spec.py` that reads one Markdown or JSON spec (one section per target row, mirroring `generate_issue_batch.py`) and writes the documents with the shared pass timestamp; make `finalize_procedures.py` offer the `mark_procedure_new_symbols.py` command for each `(new)` suggestion; add one-line pointers to the batch close tools in the code-implementation steps that need them.

## Target Files or Areas
- `tools/generate_procedures_from_spec.py`
- `tools/finalize_procedures.py`
- `tests/tools/test_generate_procedures_from_spec.py`
- `tests/tools/test_finalize_procedures.py`
- `tools/TOOL_DESCRIPTIONS.md`
- `skills/code-implementation/workflow.md`

## Required Changes
- Create the generator with validation of the whole spec before any write (as `generate_issue_batch.py` does) and a `--dry-run`.
- Print the exact `mark_procedure_new_symbols.py mark` command from `finalize_procedures.py` when it suggests `(new)`.
- Add the tool row to `tools/TOOL_DESCRIPTIONS.md` and the one-line batch-tool pointers to the code-implementation workflow.
- Add unit tests, including a spec that fails validation and writes nothing.

## Constraints
- A new tool follows `routing.md` "Adding a new tool" (lighter validation sequence).
- The generated documents use the template unchanged; no field is invented.
- The skill file edit stays within its size ceiling (`tools/check_skill_size.py --headroom`).

## Acceptance Criteria
- One spec of N rows produces N documents that pass `check_workitem_structure.py` and `detect_stale_references.py`.
- `finalize_procedures.py` prints the marker command for each suggestion.
- The code-implementation workflow names the batch close tools where a batch is closed.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` (new row and changed row) and one sentence in the code-implementation workflow.

## Out of Scope
- Changing `templates/implementation-procedure.md`.
- Writing the procedure content automatically from a Plan.

## Dependencies
- N/A: none.

## Unresolved Questions
- Spec format: Markdown as in `generate_issue_batch.py` or JSON (`不明`; the proposal follows the existing Markdown precedent).

## AI Implementation Instruction
Follow the existing batch generator's validation style. Add the tool via the new-tool sequence. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104224
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tools/finalize_procedures.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tests/tools/test_finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/code-implementation/workflow.md`

## Goal
Make `render_document` in `tools/generate_procedures_from_spec.py` write `Related target files` as the block's target followed by each path of its `### Companion test files` section, so a generated companion document passes `tools/check_workitem_traceability.py` (`REQ-001`: target-then-companions value; `REQ-002`: no-companion output unchanged; `REQ-003`: tests that fail on the old behavior; `REQ-004`: the module docstring states the new value).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the import and the value built in `render_document`, the module docstring, and the companion test file listed below.
- The `tools/TOOL_DESCRIPTIONS.md` rows are covered by the seq 03 procedure of the same Plan.

## Assumptions
- The body's `### Companion test files` section is the only source of companion paths (`REQ-001`). A companion listed twice, or equal to the target, is written as is; `check_workitem_traceability.py --plan-coverage` reports such a case, so the generator does not validate it.
- Importing `extract_companion_files` from `tools/check_workitem_traceability.py` is acceptable: other `tools/*.py` files already import from `check_*` modules, and the Issue forbids changing the checker.
- Another generator, `tools/generate_repeated_procedures.py:151`, has the same single-path value. It is not a target of this Plan (Plan UNK-01) and is not changed here.

## Design decisions
- Build the value with `", ".join(f"`{path}`" for path in [block.path, *companions])`, the same expression as `tools/generate_workitem.py:361`. With an empty companion list the result equals the current `` f"`{block.path}`" ``, so `REQ-002` holds without a branch.
- Write the tests before the code change, and confirm that the two companion tests fail first (`REQ-003`).

## Alternatives considered
- Move the extractor into a shared `_workitem_*` module: rejected, it changes the checker, which the Issue forbids.

## Implementation
### Target file
`tools/generate_procedures_from_spec.py`
### Procedure
1. Complete the companion tests first (see `### Companion test files`) and run them: the two companion tests fail against the current code.
2. Add `from tools.check_workitem_traceability import extract_companion_files` to the import block, in the position `uv run ruff check --fix` gives it.
3. In `render_document`, compute `companions = extract_companion_files(block.body)` and replace the `"Related target files"` value with the target-then-companions string.
4. Update the module docstring (the paragraph that lists the rewritten bullets and the sentence about companion rows) and the `render_document` docstring.
5. Re-run the tests: all pass.
### Method
- Current code: `values["Related target files"]` is `` f"`{block.path}`" `` (line 109 of the file before the change).
- New code, inside `render_document` before the `values` dict:
  `companions = extract_companion_files(block.body)` and
  `related = ", ".join(f"`{path}`" for path in [block.path, *companions])`;
  then `"Related target files": related`.
- `extract_companion_files` (`tools/check_workitem_traceability.py:262`) reads top-level bullets after the `### Companion test files` heading up to the next heading and takes each bullet's first backticked token, so the order is the section order.
### Details
- The substitution already uses `pattern.sub(lambda _m: line, text)`, so backticks and commas in the value need no escaping.
- Docstring wording to add: `Related target files` lists the block's target and then each path of its `### Companion test files` section, in section order; a block without that section keeps the single target path.
- No change to `parse_spec`, `validate_blocks`, `_generate`, or the checkers it runs.

### Companion test files
- `tests/tools/test_generate_procedures_from_spec.py`
  - Procedure: Add a body helper with a `### Target file` and a `### Companion test files` section, and tests for two companions, one companion, no companion (byte-identical to the old output), and checker acceptance through `find_target_file_mismatches` on a `WorkItemDocument` of kind `implementation`.
  - Validation: `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v` fails the two companion tests before the code change and passes everything after it.

## Compatibility considerations
- Output for a block without a companion section is byte-identical (`REQ-002`). Output for a block with companions changes in the one bullet that was previously rejected by the checker. Documents already generated are not touched.

## Security considerations
N/A: the change reads text from the spec file the operator supplies and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v`
- `uv run ruff format tools/generate_procedures_from_spec.py` and `uv run ruff check tools/generate_procedures_from_spec.py --fix`, then `uv run ruff check tools/generate_procedures_from_spec.py`
- `uv run mypy tools/generate_procedures_from_spec.py`
- `uv run bandit tools/generate_procedures_from_spec.py`
- Smoke on live data: call `render_document` with a `Block` whose body is this document (it has companions) and compare the produced `Related target files` line with the line in this document; then `uv run python tools/check_workitem_traceability.py --active-only` reports no new finding.
- `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file)

## Completion criteria
- A generated document with companions lists the target first and each companion in section order, and `find_target_file_mismatches` returns no finding for it.
- A document without companions is generated exactly as before.
- The two companion tests fail on the previous `render_document` and pass on the new one.
- Ruff, mypy, bandit, and the validation gates report no finding for the touched files.

## Out of Scope
- Changing `tools/check_workitem_traceability.py` or `templates/implementation-procedure.md`.
- Changing `tools/generate_repeated_procedures.py` or any other generator.
- Fixing already generated documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests and confirm the two companion tests fail on the current code (Companion test files) | Completed | 20261218-095319 | 20261218-095430 | Files: tools/generate_procedures_from_spec.py, tests/tools/test_generate_procedures_from_spec.py; Step 2 stale check clean red run: 4 failed/9 passed; Files: tests/tools/test_generate_procedures_from_spec.py |
| 2 | Change `render_document` and the import (Implementation > Procedure steps 2-3) | Completed | 20261218-095430 | 20261218-095430 | Files: tools/generate_procedures_from_spec.py |
| 3 | Update the module and function docstrings (Implementation > Procedure step 4) | Completed | 20261218-095430 | 20261218-095430 | module and render_document docstrings; docs: the docs/00_index.md tools/ row maps to tools/TOOL_DESCRIPTIONS.md, updated by the seq 03 procedure of the same Plan |
| 4 | Run the validation sequence (Validation plan; `rules/toolchain.md`) | Completed | 20261218-095430 | 20261218-095828 | ruff, mypy, bandit, gates, 13 targeted tests, traceability, smoke passed; end-of-batch full suite 19923 passed, 1 skipped; coverage and diff-cover N/A: no scripts/ change; the batch tool set N/A by template row number, corrected |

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
- **Requirement ID**: `REQ-001` (target-then-companions value), `REQ-002` (no-companion output unchanged), `REQ-003` (tests fail on old behavior), `REQ-004` (docstring)
- **Source issue**: issues/20261217-195112_wfimp001_companion-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-093203_wfimp001_companion-related-targets.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-093718
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`

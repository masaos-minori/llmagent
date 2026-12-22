## Goal
Replace the two broken citations in the `_recorded_call` docstring: the line-number reference to `scripts/agent/tool_preparation.py` becomes a symbol reference, and the plan path points at its archived location (REQ-001; REQ-002; REQ-003, docstring text only).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-01 proceeds with the Plan's recommendation: keep the path form, corrected to `plans/done/20261023-004538_plan.md`.
- Line numbers were re-checked at pass time (Plan Step 3a): the fragments are now at `scripts/agent/tool_runner.py:136` and `:137`, one line later than the Plan first recorded; locate them by text, since the open mcpcallrev003 and mcpcallrev004 procedures edit other functions of this file.
- The producer is `_reject()` in `scripts/agent/tool_preparation.py`, returning the `_PrepFailure` tuple (`tuple[str, str, dict, str, bool, str]`), the same six-field shape `_recorded_call` returns.

## Design decisions
- Cite the symbol with its file (`scripts/agent/tool_preparation.py::_reject()`) and name the `_PrepFailure` shape; no line number appears in the docstring.
- No other docstring sentence changes; the lines about the audit intent, the state vocabulary, and `BaseException` stay verbatim.

## Alternatives considered
- A plan citation by id only (UNK-01 override): survives future moves but breaks the existing in-source path style; not chosen.

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- In the `_recorded_call` docstring replace `(scripts/agent/tool_preparation.py:37)` with `(scripts/agent/tool_preparation.py::_reject(), the _PrepFailure shape)`.
- In the same docstring replace `(plans/20261023-004538_plan.md)` with `(plans/done/20261023-004538_plan.md)`; keep the sentence's wording and re-wrap the lines within the file's line-length setting.

### Method
- Two text edits inside one docstring; no code line changes.

### Details
- `rg "tool_preparation.py:37" scripts/agent/tool_runner.py` must return nothing, and `ls plans/done/20261023-004538_plan.md` must succeed.
- Adjacent finding, not fixed here: the `_reject()` docstring in `scripts/agent/tool_preparation.py` cites `scripts/agent/tool_runner.py:92-102`, which now lands on `_commit_intent`.

## Compatibility considerations
N/A: docstring text only.

## Security considerations
N/A: no code, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check scripts/agent/tool_runner.py`, `uv run python tools/check_docstrings.py` (no new violation), `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 (the docstring lines execute when `tests/agent/test_tool_runner.py` runs `_recorded_call`).

## Completion criteria
- The docstring names `_reject()` and `_PrepFailure` and contains no line citation (AC-1); the plan path resolves (AC-2); `check_docstrings.py` and ruff report nothing new and no behavior, test, or gate file changed (AC-3).

## Out of Scope
- The `_reject()` docstring citation in `scripts/agent/tool_preparation.py`, any repo-wide citation sweep, and a new gate for in-source references.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two citation fragments in the `_recorded_call` docstring | Completed | 20261222-215801 | 20261222-215801 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Run the validation sequence (`rules/toolchain.md`): ruff, `check_docstrings.py`, fast gates, diff-cover | Completed | 20261222-215801 | 20261222-215801 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-001` (symbol citation, no line number), `REQ-002` (plan path resolves), `REQ-003` (docstring text only)
- **Source issue**: issues/20261221-025653_mcpcallrev005_stale-docstring-refs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-112226_mcpcallrev005_stale-docstring-refs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171934
- **Related target files**: `scripts/agent/tool_runner.py`

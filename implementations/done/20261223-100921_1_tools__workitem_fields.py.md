## Goal
`clean_path` returns the exact path of a backticked citation even when the backticks hold a trailing space or an annotation (REQ-001: exact citation path).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/_workitem_fields.py`.
- Out of scope: Any other reader of `Source *` values, and the generator.

## Assumptions
- `clean_path` is the single reader of `Source *` values (`rg -n "clean_path" tools tests`).
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf002 and wf004 Plans; compatible (different rows), and the three are implemented one after another.

## Design decisions
- When the value starts with a backtick, take the text inside the first backtick pair and return its first token; otherwise keep the current rule.

## Alternatives considered
Rejected: write the annotation rule into the generator (it emits none; the template already requires the exact path).

## Implementation
### Target file
`tools/_workitem_fields.py`

### Procedure
Replace the body of `clean_path` so the backtick pair is unwrapped before the first token is taken.

### Method
Edit one function; keep the escaped-backtick (`\`) handling and the trailing `.,;` strip.

### Details
- If `cleaned` starts with `` ` `` and a closing backtick exists after index 0: `inner = cleaned[1:close]`; return `inner.split(None, 1)[0]` (empty inner returns `""`), with the escaped pair and `rstrip(".,;")` applied as today.
- An unterminated leading backtick keeps the current behavior (first whitespace token).
- A value without a leading backtick is unchanged, so `plans/x.md (Frozen)` still returns `plans/x.md`.

### Companion test files
- `tests/tools/test_workitem_fields.py`
  - Procedure: Add parameters to `test_clean_path`: `` `plans/x.md ` `` and `` `plans/x.md ` (moved after generation) `` return `plans/x.md`; an unterminated `` `plans/x.md `` keeps its current result.
  - Validation: `uv run pytest tests/tools/test_workitem_fields.py`: all pass.

## Compatibility considerations
Every existing `test_clean_path` case keeps its result; only values with a space inside the leading backtick pair change.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_workitem_fields.py tests/tools/test_check_workitem_traceability.py`: all pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the exact, trailing-space, and annotated forms resolve to the same path.

## Out of Scope
- Any other reader of `Source *` values, and the generator.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 2 | Add or update tests per the companion test file | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-101340 | 20261223-101340 | Implemented; gates pass |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100107_wf001_traceability-citation-exact-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-100921
- **Related target files**: `tools/_workitem_fields.py`, `tests/tools/test_workitem_fields.py`

## Goal
- Fix `tools/check_plan_target_rows.py`: strip the backticks of the path cell, number rows from 1, print one line per row, split `Related Tests` on `,` and `;` (`REQ-001` to `REQ-004`), and create its test module (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/check_plan_target_rows.py` and its companion test file.

## Assumptions
- Reproduced in Step 2 on the flowopt014 Plan: `companion test rows: 0` and `documents to generate: 4` instead of 1 and 3.
- The tool stays read-only and exits 0.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 8 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Normalize in `parse_rows` so every consumer sees clean values; keep the summary lines and their order.

## Alternatives considered
Leave `seq` 0-indexed and only strip backticks, rejected: a procedure's `seq` is the 1-indexed row position, so the companion line named the wrong rows.

## Implementation
### Target file
`tools/check_plan_target_rows.py`

### Procedure
Edit `parse_rows` (`:22-44`) and `main` (`:47-77`), then create the test module.

### Method
Use Edit.

### Details
1. In `parse_rows` change `"seq": str(len(rows)),` to `"seq": str(len(rows) + 1),` and `"path": cells[0],` to `"path": cells[0].strip("`"),`.
2. In `main` replace `row["tests"].split(",")` with `re.split(r"[,;]", row["tests"])` and add `import re` with the other imports.
3. After `print(f"rows: {len(rows)}")` add a loop that prints `row {seq} {path} | tests: {Related Tests cell}` for every row (for example `row 1 tools/a.py | tests: tests/tools/test_a.py`).
4. Leave the companion, document-count, and duplicate lines as they are.

### Companion test files
- `tests/tools/test_check_plan_target_rows.py` (new)
  - Procedure: create unit tests that write a Plan table to `tmp_path` and call `main` through `sys.argv`: a backticked Plan with one companion (1 companion, documents = rows minus 1); the same Plan unbackticked; a test row named by two rows (not a companion); a row whose test cell is the `itself` marker; a `;`-separated test list naming two tests; a duplicate `File Path`; the 1-indexed seq in the `row` lines and in the `companion:` line.
  - Validation: `uv run pytest tests/tools/test_check_plan_target_rows.py`.

## Compatibility considerations
N/A: the per-row lines are new output; no script parses the tool's output (`rg`, checked in Step 3a), and the summary lines keep their text.

## Security considerations
N/A: reads one Plan file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_plan_target_rows.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on both files.
- `uv run python tools/check_plan_target_rows.py plans/done/20261129-092431_flowopt014_append-work-items-current-formats.md` prints `companion test rows: 1` and `documents to generate: 3`.
- Comparison: the reported document count against the archived procedure count for the last 150 archived Plans that have procedures: at least 68 of 111 match (56 before).

## Completion criteria
The tool reads backticked Plans, numbers from 1, prints per-row lines, splits on `,` and `;`; the tests pass; the reproduction and the comparison hold.

## Out of Scope
- The companion eligibility rules; the exit code; `tools/TOOL_DESCRIPTIONS.md` (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix `parse_rows` and `main` | Completed | 20261129-143500 | 20261129-143500 | Fixed tools/check_plan_target_rows.py: backticks stripped, 1-indexed seq, per-row lines, , and ; separators; stale check clean |
| 2 | Create `tests/tools/test_check_plan_target_rows.py` (companion) | Completed | 20261129-143500 | 20261129-143500 | Created tests/tools/test_check_plan_target_rows.py (companion); 7 pass |
| 3 | Run ruff, mypy, bandit, pytest, the reproduction, and the comparison | Completed | 20261129-143500 | 20261129-143500 | ruff, mypy, bandit pass; flowopt014 Plan now prints companion test rows: 1 and documents to generate: 3; archived-Plan comparison 68 of 109 match (56 before); full suite 16598 passed; the 3 failures and 25 errors of tests/eventbus/test_eventbus_auth.py (missing table retention_participants) are the same as on origin/master e0acbdd3e and unrelated |
| 4 | Docs owned by row 3 (`N/A`) | Completed | 20261129-143500 | 20261129-143500 | N/A: row 3 owns the docs |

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
- **Requirement ID**: `REQ-001` to `REQ-004` (parsing and output), `REQ-005` (new tests)
- **Source issue**: issues/20261129-101701_flowopt016_plan-target-rows-backticks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-131627_flowopt016_plan-target-rows-backticks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-140147
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`

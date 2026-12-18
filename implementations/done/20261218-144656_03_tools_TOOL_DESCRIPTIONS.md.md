## Goal
- `REQ-004`: add the companion refusal to the index and detail rows of `generate_repeated_procedures.py`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two rows whose first cell is `generate_repeated_procedures.py` (index row, detail row), located by content.
- Not in scope: other rows (the wfimp012 documents edit theirs).

## Assumptions
- Both rows already list the refusals; add the new one to each list.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_request` is C (17) and `run` C (11) as the Plan says; the rows at lines 163 and 386 of `tools/TOOL_DESCRIPTIONS.md` are still the two rows of the tool; the Plan's citation `tools/check_workitem_traceability.py:545-560` is the checker rule, whose symbol is not `check_request` (that symbol belongs to the generator).
- Overlap judgment: the Plan for wfimp012 also edits rows of `tools/TOOL_DESCRIPTIONS.md` (other rows); compatible, edit the two rows by content.
- UNK-01: the refusal message names `tools/generate_procedures_from_spec.py`, which supports companions, so a user of such a template is told what to do.

## Design decisions
- Append to the index row a clause after `refuses rows whose Change Responsibility differs`, and insert into the detail row's refusal sentence the new reason before `or the rows' `Change Responsibility` texts differ`.

## Alternatives considered
N/A: the Plan's Design records the alternative (write companions into `Related target files`) and why it is out of scope.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Edit the index row and the detail row as Method says (keep each on one line).
2. Run `uv run python tools/check_tool_descriptions_sync.py`.
3. Run the Plan's validation sequence: the tests of document 01, `uv run python tools/run_validation_gates.py` (after `git add -N` of new files).

### Method
- Index row: replace `refuses rows whose Change Responsibility differs` with `refuses rows whose Change Responsibility differs and a template that has a `### Companion test files` section (use `generate_procedures_from_spec.py`)`.
- Detail row: replace `the template has a `## Traceability` heading or an unknown placeholder, or` with `the template has a `## Traceability` heading, a `### Companion test files` heading (the tool cannot write companions into `Related target files`; use `generate_procedures_from_spec.py`), or an unknown placeholder, or`.

### Details
- Keep the rows on one line; the sync checker reads by line.
- If a replace string is not found exactly once, re-read the row and keep the intent.

## Compatibility considerations
N/A: a template without the heading generates the same documents; only a template with it is newly refused (exit 1, nothing written).

## Security considerations
N/A: the check reads the template text the operator supplies and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0; `git diff tools/TOOL_DESCRIPTIONS.md` shows two changed lines.

## Completion criteria
- Both rows name the refusal and the alternative tool; the sync check passes.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two rows | Completed | 20261218-151311 | 20261218-151311 | Files: tools_TOOL_DESCRIPTIONS.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the sync check and the Plan's validation sequence | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261218-094123_wfimp014_repeated-procedures-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-132052_wfimp014_repeated-procedures-related-targets.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-144656
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

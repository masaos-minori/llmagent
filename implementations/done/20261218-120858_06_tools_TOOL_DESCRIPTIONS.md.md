## Goal
- `REQ-007` (tool rows): describe `--drift`, its statuses, and its exit status in the two rows of `check_plan_citations.py`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the index row and the detail row of `check_plan_citations.py`. Other rows belong to sibling Plans.

## Assumptions
- Compatible with the wfimp005, wfimp006, and wfimp008 Plans, which add or edit other rows; `tools/check_tool_descriptions_sync.py` guards the two tables.

## Design decisions
- Extend the existing sentences; state that the default mode is unchanged.

## Alternatives considered
- N/A: documentation only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Index row: add that `--drift` reports each citation that has a backticked symbol in its table cell or line as `at`, `near` (signed offset within `--near`, default 25), `far`, `absent`, or `unchecked` (no symbol), exits 1 on any drift or finding, and leaves the default output and exit codes unchanged.
2. Detail row: add the context rule (cell or line), the symbol rule (identifier-like backticked tokens that are not paths, a short stop list, a dotted name by its last component), the best-result rule and its limit, the options, the exit codes, the use (`plan-to-implementation-procedure` Step 3a), and the command `uv run python tools/check_plan_citations.py {plan-or-issue}.md [--drift [--near N]] [--root DIR]`.

### Method
- Locate with `rg -n "check_plan_citations.py" tools/TOOL_DESCRIPTIONS.md`; edit only the two rows; run `uv run python tools/check_tool_descriptions_sync.py`.

### Details
- Do not edit other rows.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `AC-8` of the Plan: both rows describe the mode and the sync checker passes.

## Out of Scope
- Rows of other tools; the tool itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the index row and the detail row | Completed | 20261218-124426 | 20261218-124426 | Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195118_wfimp007_plan-evidence-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115044_wfimp007_plan-evidence-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120858
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

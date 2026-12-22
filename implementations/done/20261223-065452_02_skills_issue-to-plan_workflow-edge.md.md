## Goal
Name the mock search in the consumer scan section (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `### Step 3: consumer scan` section.
- Out of scope: `tools/scan_change_consumers.py`.

## Assumptions
- `scan_change_consumers.py` lists imports and `patch(...)` targets in its `patch-or-import` category.

## Design decisions
- A mock-shaped `rg` pattern, not a plain attribute search: for `execute` it gives 388 lines instead of 1812.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/issue-to-plan/workflow-edge.md`

### Procedure
Extend the trigger sentence and add one bullet after the paragraph of the section.

### Method
Edit Markdown text only; keep the heading text.

### Details
Change the trigger in the first bullet so it reads: `a change to a persisted schema, a public API, or a shared constant, a method that a mocked class gains or changes, or the removal or rename of ...`.

Add this bullet after that bullet:

```markdown
- **Mocked methods**: for a class that tests mock, also run the search below once per gained or
  changed method, and classify each hit like a scan candidate. It finds mocks and hand-written
  fakes that do not name the class.

  ```bash
  rg -n "\.<method>(\.(return_value|side_effect|assert\w*|call\w*|await\w*))|\.<method> = |def <method>\(|[\"']<method>[\"']|\b<method>=(Async|Magic)?Mock" tests/
  ```
```

## Compatibility considerations
Guidance only; it does not block a Plan, like the existing scan.

## Security considerations
N/A: instruction text only; no runtime input.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Run the documented command with `<method>` replaced by `execute`; it exits 0 and prints matches.
- `uv run python tools/view_md_sections.py skills/issue-to-plan/workflow-edge.md --section "### Step 3: consumer scan"` prints the new bullet.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
The section names the mock search and its trigger (AC-1).

## Out of Scope
Other sections; `skills/issue-to-plan/quickref.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-070637 | 20261223-070637 | Files: skills/issue-to-plan/workflow-edge.md |
| 3 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261223-070637 | 20261223-070637 | Full suite 20417 passed, 1 skipped, 0 failed; gates pass (tree shared with a parallel session) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-070637 | 20261223-070637 | N/A: no docs/00_index.md task-scope mapping |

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
- **Source issue**: issues/20261222-225613_wfflow003_widen-test-impact-scan.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231229_wfflow003_widen-test-impact-scan.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065452
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`

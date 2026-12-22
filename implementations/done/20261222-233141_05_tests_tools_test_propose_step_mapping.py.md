## Goal
Pin the template's verb lists (REQ-003) and `AC-n` example (REQ-001) to the tools.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: two new tests.

## Assumptions
- The `templates/plan.md` procedure of this Plan (seq 01) lands first.

## Design decisions
- Read the real template from the repository root; write nothing.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`tests/tools/test_propose_step_mapping.py`

### Procedure
Append the two tests.

### Method
- Locate the template by `Path(__file__).resolve().parents[2] / "templates" / "plan.md"`.
- Import `acceptance_ids_for` from `tools._workitem_markdown`.

### Details
- Verb test: for each prefix `- Accepted modify verbs:` and `- Accepted check verbs:`, assert exactly one line, split the rest on `,`, strip, and compare the set with `set(tool.MODIFY_VERBS)` and `set(tool.CHECK_VERBS)`.
- AC test: take the template lines that start with ``- `AC-1` `` and assert `acceptance_ids_for(lines, "REQ-001") == ["AC-1"]`.

## Compatibility considerations
N/A: test only.

## Security considerations
N/A: test only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_propose_step_mapping.py`.
- Both new tests fail against the template before seq 01.

## Completion criteria
Both tests pass with the updated template (AC-1, AC-3).

## Out of Scope
Changing the tool or its existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-234214 | 20261222-234214 | Files: tests/tools/test_propose_step_mapping.py |
| 2 | Add or update tests per Validation plan | Completed | 20261222-234214 | 20261222-234214 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-234214 | 20261222-234214 | Full suite 20369 passed, 3 failed (pre-existing host failures: mdq allowed_dirs /opt/llm/docs absent, wfflow002); gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261222-234214 | 20261222-234214 | N/A: no docs/00_index.md task-scope mapping |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261222-225615_wfflow005_align-workitem-tools-templates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231132_wfflow005_align-workitem-tools-templates.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-233141
- **Related target files**: `tests/tools/test_propose_step_mapping.py`

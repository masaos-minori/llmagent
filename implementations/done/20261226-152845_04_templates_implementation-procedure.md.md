## Goal
State the Plan-backed exception in the rule for names a procedure creates (`REQ-004`: rule text).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence of the "Names this document creates" bullet under "### Names a procedure creates or cites".

## Assumptions
- The file is 10,290 B against a 20,480 B ceiling (Plan Design), so one clause fits.

## Design decisions
- Keep the bullet's sentence order; add the exception as a clause after "requires the containing directory of a created file".

## Alternatives considered
N/A: a one-clause wording change.

## Implementation
### Target file
`templates/implementation-procedure.md`

### Procedure
1. Change "requires the containing directory of a created file," to "requires the containing directory of a created file unless the source Plan lists that exact path as a `Create` row,".

### Method
- Keep the line wrapping of the surrounding bullet within the file's style.

### Details
N/A: one clause.

## Compatibility considerations
N/A: documentation.

## Security considerations
N/A: documentation.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom templates/implementation-procedure.md` reports headroom.
- `uv run python tools/run_validation_gates.py` reports no `Fail` for the file.

## Completion criteria
- The sentence names the exception and the gates pass.

## Out of Scope
- Other bullets of the section.

- The detector's other checks (symbols, imports, line citations, `# Before:` blocks), creating directories from any tool, and the binmod001 Plan and its procedures (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the created-file sentence | Completed | 20261226-154109 | 20261226-154109 |  |
| 2 | Run the size check and the documentation gates | Completed | 20261226-154109 | 20261226-154109 | full pytest Pass; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-004` (rule text)
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-151927_stalenewdir001_new-package-target-dir.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-152845
- **Related target files**: `templates/implementation-procedure.md`

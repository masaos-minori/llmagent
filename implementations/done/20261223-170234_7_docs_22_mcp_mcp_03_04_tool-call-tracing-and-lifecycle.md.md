## Goal
The lifecycle document describes both manual command forms (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.
- Out of scope: Other paragraphs.

## Assumptions
- `os.getpgid()` failing for an unreaped child is very rare on Linux; the change does not depend on how often it occurs (UNK-01, non-blocking).
- A confirmed exit on the `getpgid()` failure path removes the record, so setting `failed_start` at creation has no effect there (AC-4).
- `ensure_ready()` does not consult `failed_start` for a live process; that applies to every failed start and is out of scope.

## Design decisions
- Set `failed_start` once, when the record is created, and put the manual-command text in one method on the record used by both log sites.

## Alternatives considered
Rejected: setting `failed_start` in each failure branch, because a branch is easy to miss (Plan Design).

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Procedure
Update the manual-action sentence of the Process Ownership paragraph.

### Method
Edit the file.

### Details
Replace `The error log names the server key, pid and pgid with the manual action (`kill -TERM -<pgid>`)` by wording that gives `kill -TERM -<pgid>` when the record has a pgid and `kill -TERM <pid>` when it has none. The failed-start sentence of the same paragraph already matches REQ-001 and is unchanged.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-5`.

## Out of Scope
- Other paragraphs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-144714_startref015_getpgid-failure-process-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-150127_startref015_getpgid-failure-process-reuse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170234
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

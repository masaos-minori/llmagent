## Goal
- The REPL I/O document states the wired job seam and the Ctrl-C behavior for a not_cancelable job (REQ-005 the document matches the behavior).

## Scope
**Release unit**: N/A: not part of a release unit
- In-Scope: the Ctrl-C bullet.
- Out-of-Scope: the rest of the page and the code wiring (document `20261223-093838_01_scripts_agent_commands_cmd_session.py.md`).

## Assumptions
- The page currently says "the job seam is wired by the maintenance-job work"; that forward-looking sentence is dropped.

## Design decisions
- State the behavior in the present tense once the wiring lands (REQ-005).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

### Procedure
1. Drop the sentence that the seam is wired by later work.
2. State that Ctrl-C during a maintenance job requests that job's cancellation, and that for a `not_cancelable` job the refusal is printed and the job and the awaiting command run to their real result.

### Method
- Bullet-level edit in English.

### Details
- Land after document 01 is implemented so the page describes shipped behavior (same commit).

## Compatibility considerations
- N/A: documentation text.

## Security considerations
- N/A: documentation text.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The page matches the implemented behavior including `not_cancelable` jobs and the documentation gates pass (Plan AC-5).

## Out of Scope
- The SIGTERM shutdown path section.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the Ctrl-C bullet | Completed | 20261223-114739 | 20261223-114739 | Land with documents 01 and 02 forward-looking seam sentence dropped; the not_cancelable refusal and the untouched awaiting command are stated; TestCmdSessionJobInterrupt cited |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261223-120505 | 20261223-120646 | check_docs_quality, check_docs_content_policy --strict, check_docs_japanese and check_docs_consistency --domain agent pass; full run at the end of the plan batch; end-of-batch full run: pytest Pass (uv run pytest tests/ -n logical --cov=scripts --cov-report= -m not integration and not production_paths_allowed and not repo_scan, then tests/mcp_servers/mdq/test_mdq_rag_boundary.py) and diff-cover Pass (100 percent of the 7 measured added lines in scripts/agent/commands/cmd_session.py) Files: docs/23_agent/agent_07_05_cli-and-commands-repl-io.md |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261223-002440_replref006_unused-input-job-seam.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014351_replref006_unused-input-job-seam.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093838
- **Related target files**: `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

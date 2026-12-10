## Goal

- `REQ-005` (state the rejected-line behavior): the deployment guide's section on loading MCP tokens from a `.env` file states that a line not in `KEY=value` form is skipped with a warning that gives its line number and never its content.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: one sentence in section 2.5.1 of `docs/90_deployment/deployment_01_deployment.md`.
- Executed after the two script procedures, so the statement describes behavior that exists.

## Assumptions

- The sentence documents behavior of `deploy/start_agent.sh` and `deploy/load_env.sh` after their procedures are executed; it MUST NOT be written before them.
- The section does not describe what happens to a rejected line today (checked: the loader paragraph mentions only comment and blank lines and the no-override rule), so this adds a statement and corrects none.

## Design decisions

- Add the sentence to the existing paragraph that describes what the loader reads, immediately after the clause about variables already set in the shell, so the rule sits with the other loader rules.
- State behavior and the reason only (it can hold a secret); no function name, message text, or line inventory, per the documentation content policy.

## Alternatives considered

N/A: single-sentence documentation change.

## Implementation

### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure

1. In section 2.5.1, find the paragraph that begins with the sentence about the loader reading only simple `KEY=value` lines.
2. Insert one sentence after the clause stating that variables already set in the shell are never overridden.

### Method

- Sentence (English): a line that is not in `KEY=value` form is skipped with a warning that names its line number; the warning never prints the line, because the line can hold a secret.
- Keep the surrounding sentences, the example block, and the `chmod 600` advice unchanged.

### Details

- Do not add the warning's exact text, the function names, or any file inventory.
- The document is English; keep the existing style of the paragraph (plain sentences, `KEY=value` in code formatting).
- Do not touch generated blocks of the document.

## Compatibility considerations

N/A: documentation only; the statement matches the behavior after the script procedures.

## Security considerations

N/A: the sentence states that secrets are not logged and contains no sensitive value.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_consistency.py --domain deployment`, and `uv run python tools/check_docs_structure.py docs/90_deployment/deployment_01_deployment.md` exit 0.
- `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The guide states that a rejected `.env` line is reported by number and never printed.
- The documentation checkers above report no new finding for this document, and no other part of the document changed.

## Out of Scope

- The scripts and the tests (other procedures of the same Plan).
- Any inventory of environment variables or messages, and any other section of the guide.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the sentence in section 2.5.1 (Implementation > Procedure/Method/Details) | Completed | 20261210-105536 | 20261210-105603 | Run after the two script procedures Step 2 stale check clean; freshness unchanged; Files: docs/90_deployment/deployment_01_deployment.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261210-105603 | 20261210-105603 | N/A: documentation-only change; replaced by run_validation_gates.py, check_docs_consistency --domain deployment, check_docs_structure, check_docs_content_policy (all exit 0) |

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
- **Requirement ID**: `REQ-005` (state the rejected-line behavior)
- **Source issue**: issues/20261210-095529_envsec001_env-loader-secret-leak.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-100633_envsec001_env-loader-secret-leak.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-103944
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`

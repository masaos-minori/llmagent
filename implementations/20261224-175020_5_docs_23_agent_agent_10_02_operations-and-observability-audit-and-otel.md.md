## Goal
Rewrite the "Mandatory and Best-Effort Records" section of the Agent audit and OTel operations document so it states one rule that matches the code, for `REQ-005`. Plan: `plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md`.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: the three bullets of that section, and the two sentences elsewhere in the same file that repeat the old rule (the "Reading Audit Logs" bullet on unreachable Writers and the sentence on calling `audit_approval` outside a workflow context).

## Assumptions
- The code change of the Plan has landed first (rows 1 to 4), so the document describes the code as it then is.
- The current text calls `tool_approval` best-effort in all cases; under the maintainer decision of 2026-12-24 it is mandatory for a side-effecting, non-denied operation, so the text is corrected in both directions.

## Design decisions
- State the rule once: a record is mandatory only when it belongs to a side-effecting, non-denied operation (the `tool_exec` record and the `tool_approval` record of that operation); every other record (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`, the approval and exec records of a read-only or denied call, and the session-title fallback record) is best-effort.
- Describe failure behavior per class: mandatory refuses the operation with `AuditUnavailableError` before it runs; best-effort counts and reports one warning naming the writer and the tool and never reports success.

## Alternatives considered
- N/A: the wording follows the Plan; no alternative structure is needed.

## Implementation
### Target file
`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

### Procedure
1. Replace the first two bullets of "Mandatory and Best-Effort Records" with the single rule and the two classes.
2. Replace the third bullet ("The writers do not catch an exception ... with one approved exception") with a statement that the writers do not catch append failures; best-effort records are counted inside the append path, and the session-title and `turn_end` handlers only keep the surrounding task or turn alive.
3. Adjust the "Reading Audit Logs" bullet and the workflow-context sentence so they use the same terms (audit-required versus best-effort).

### Method
- Keep the existing links to the MCP and DB documents unchanged and keep file lists and per-call-site tables out of the text (`skills/DESIGN.md` "Avoid implementation-reference duplication").
- Do not cite line numbers; name symbols only where the old text already does (`AuditUnavailableError`, `audit_tool_exec`).

### Details
- Write in the document's existing English style and heading level; no new headings.

## Compatibility considerations
- N/A: documentation only; no document is renamed, so inbound links are unaffected.

## Security considerations
- N/A: no secrets or paths are added.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no Fail (docs gates, including `check_adr_reference.py`).

## Completion criteria
- The section states one consistent rule; no sentence says the lifecycle records or the approval of a side-effecting call contradicts the code.

## Out of Scope
- Other documents, ADR text, and any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the three bullets of the section to one rule (`REQ-005`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 2 | Align the two repeated sentences in the same file (`REQ-005`) | Completed | 20261224-184621 | 20261224-184621 |  |
| 3 | Run `uv run python tools/run_validation_gates.py` (`rules/tool-gates.md`) | Completed | 20261224-184621 | 20261224-184621 |  |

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
- **Source issue**: issues/20261224-170116_auditrec001_lifecycle-audit-best-effort.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-172235_auditrec001_lifecycle-audit-best-effort.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175020
- **Related target files**: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

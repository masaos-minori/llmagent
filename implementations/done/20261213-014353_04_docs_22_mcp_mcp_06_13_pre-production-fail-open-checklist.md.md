## Goal
- Replace the audit log path item with the check that matches the current boundary: the audit Writer is running and
  reachable, because an audit-required operation is refused while it is not (REQ-004, REQ-006; AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the checklist item at line 28 of `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`.
- Out of scope: the other checklist items, the health-threshold and watchdog notes, and the section's recovery-action
  wording for the states it already covers.

## Assumptions
- The per-server `audit_log_path` keys are removed: `reject_removed_keys` rejects them in
  `scripts/mcp_servers/git/git_models.py` line 174, `scripts/mcp_servers/github/github_models_config.py` line 101, and
  `scripts/mcp_servers/shell/shell_models.py` line 255, so a pre-production check for a configured path cannot be
  satisfied.
- The current operator check is Writer availability: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
  "Audit Boundary And Query Delegation" states that a process whose Writer cannot be reached is refused for an
  audit-required operation, which is the rule the item relies on.
- The item's form follows the file's existing pattern: state, condition to confirm, and the citation for the rule.
- UNK-01 resolved during this cycle: one `rg` over `docs/` outside `docs/22_mcp/` found no stale audit-destination
  wording. The hits are correct statements about EventBus operational log records, which `scripts/eventbus/audit.py`
  emits as JSON lines through the standard logger and are not audit-store records (`docs/91_security/security_01_architecture-and-trust-boundaries.md`,
  ADR-006 INV-18), and `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` line 53 already says
  there is no Agent-side audit log path. No follow-up Issue is needed.

## Design decisions
- Keep an audit item in the checklist rather than deleting it, since the audit dependency is a static prerequisite for
  audit-required operations.

## Alternatives considered
- Naming the store file path and permissions as the check: rejected, the store is owned by the Writer process and the
  operator confirms reachability, not a path the MCP servers read.

## Implementation
### Target file
`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

### Procedure
- Replace the item at line 28 with one item: the audit Writer is running and reachable from the MCP servers, and the
  item cites the rule it relies on, that an audit-required operation is refused while the Writer cannot be reached,
  through `[mcp_06_10_health-reasons-and-error-kinds.md](mcp_06_10_health-reasons-and-error-kinds.md)`.
- Remove the words "audit log path" and any wording that suggests a configured path or a writable file.
- Keep the item in the same position in the list and the checkbox form used by the rest of the section.

### Method
- State the condition the operator confirms, not the mechanism that enforces it, which the cited document owns.

### Details
- Document size 6792 B; the item grows by the citation only.

## Compatibility considerations
- `check_docs_content_policy.py --strict` reports no hit for the removed wording after the change; the checkers listed
  in the Validation plan are the gate.
- No document cites this item by line number, so the replacement does not move a citation.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; the maintainer reviews the wording of the item, per the Plan's Assumptions.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `rg -n -i "json-lines|github-mcp\.log|audit log path" docs/22_mcp` reports only the intentionally kept hits
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The item checks that the audit Writer is running and reachable, cites the refusal rule, and no "audit log path"
  wording remains.

## Out of Scope
- Health polling and process monitoring, which the section's watchdog note already covers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the audit log path item with the Writer reachability check | Completed | — | 20261213-133425 | Files: docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md; structure and stale checks clean; freshness: docs/91_security changed since the plan revision, claims re-verified (reject_removed_keys at git_models.py:174, github_models_config.py:101, shell_models.py:255 reject the removed per-server audit_log_path keys; INV-18 still active; mcp_06_10 Audit Boundary section states the refusal rule and no process writes an audit log file). Line 28 replaced with the Writer-running-and-reachable item citing mcp_06_10, position and checkbox form unchanged, one line as the other items (Step 3b note) |
| 2 | Run the documentation checkers and the AC-6 search | Completed | — | 20261213-133425 | checkers pass; the AC-6 search reports no hit in docs/22_mcp except the intentionally kept application-log line in mcp_04_01, and the remaining stale-wording hits in the other documents are owned by procedures 01/02/03. Steps 3-6 N/A: this procedure is the documentation row itself |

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
- **Requirement ID**: `REQ-004` (the Writer reachability checklist item), `REQ-006` (no configured audit path wording remains)
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-014353
- **Related target files**: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

## Goal
- Add the logging-port decision record to section 3 of `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`: the chosen contract per module class, the no-root-handler outcome, exempt classes, migration constraints, and the import-verified inventory — the repository's recorded answer to the `Logger` versus `logging.getLogger` ambiguity (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: no release unit (Plan: a decision record validated by the unchanged behavior suite and the gate run)

## Assumptions
- Owner decisions from the Plan Assumptions: no root handler is added; the banner-stage destination stays an open owner preference (memo policy: proceed with the recommended proposal).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: section 3 (`:59-77`) mechanics bullets (`propagate=False`, same-name no-op, structured JSON lines, contextvars, `OSError` fallback) and the redaction bullets are unchanged at the quoted lines; the section still contains no usage-scope statement.
- The decision is recorded here rather than as an ADR because the Issue's Acceptance Criteria accept "ADR or shared-infra rule section" and `config/adr_authority.toml` governs no logging target (Plan Background governance record); the ADR/registry registration route is named in the record as an owner-revisable follow-up.

## Design decisions
- Record the contract in the Plan's verbatim shape (same paragraph as the sibling procedures for `logger.py` and `agent_10_01`) so the three locations cannot drift (Plan Design).
- Inventory presentation: the 13 agent `Logger`-side modules as an explicit list (the startup-observability set the Issue is about); other groups as counts with the two named library-side examples (`mcp_servers/server.py`, `agent/startup_banner.py`); every number labeled with method, measurement date 2026-12-21, and HEAD `6177a79e267a311f7fed86a0394bd9ac8350ca78` (Plan Design: a full 74-name list would rot and read as the per-module catalog the docs content policy forbids).

## Alternatives considered
- Creating a new ADR: rejected (numbering, `adr_01_index.md` regeneration, and an authority entry are heavier than the Issue's bar and need owner sign-off; recorded as follow-up) (Plan Background).
- Registering the deferred items as `Needs confirmation` inventory entries: deferred as an owner action (Plan Unknowns NC-F1); the record phrases them as open owner decisions without the marker phrase so `check_needs_confirmation_inventory.py` stays clean.

## Implementation
### Target file
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Procedure
1. After the last bullet of section 3 (`Extending coverage: ...`), before the section's closing `---`, add a `### Logging-port decision (2026-12-21)` subsection containing:
   - The contract paragraph (verbatim Plan shape): `Logger` is the entry-point logging port and the port for modules whose records must persist in that process's log file, constructed through the shared path constants (`AGENT_LOG_PATH` for the agent process, `server_log_path` for MCP servers); library modules that do not own a process log file use `logging.getLogger(__name__)` (REQ-001; AC-001).
   - The decision statement: the agent process configures no root handler; `logging.getLogger`-side records in the agent process reach only the handler-less root, so the standard library lastResort handler emits WARNING-or-higher on stderr and INFO records are dropped — only `Logger`-side records reach `agent.log`. Adding a root handler is a separate future owner decision, not approved here (REQ-001).
   - Exempt classes: process entry scripts (`if __name__ == "__main__":` server and pipeline scripts that construct the process's `Logger`), tools that own their own log file (MCP server entry scripts under `server_log_path`), and per the Issue's Out of Scope the event bus and MCP server process ports are not covered by this record (REQ-001).
   - Migration constraints for any later per-module conversion: `AGENT_LOG_PATH` stays the single agent-log path literal (no new literals), the conversion creates no new destination for secrets or secrets-masked content (the redaction model is value-based; see the Known Limitations bullets above), and each conversion is an owner-reviewed change (REQ-001; AC-001).
   - The import-verified inventory, labeled "measured 2026-12-21 at HEAD `6177a79e267a311f7fed86a0394bd9ac8350ca78` by AST classification of import statements (not text grep)": `scripts/agent/` 171 modules — 13 import `shared.logger` (named list: `agent/bg_task_monitor.py`, `agent/capacity_monitor.py`, `agent/orchestrator.py`, `agent/services/mcp_health.py`, `agent/services/routing_drift.py`, `agent/services/tool_validation.py`, `agent/services/workflow_schema.py`, `agent/shared/retry_helper.py`, `agent/startup.py`, `agent/startup_component_init.py`, `agent/startup_mcp_starter.py`, `agent/startup_reporter.py`, `agent/startup_validation.py`), 74 call `logging.getLogger` only (example: `agent/startup_banner.py`), 84 use neither, 0 use both, 0 receive a logger by injection; `scripts/mcp_servers/` — 10 of 12 `__main__` entry scripts use `Logger` (`mcp_servers/mdq/__main__.py` logs neither way), the shared runtime library `mcp_servers/server.py` and 39 helper modules use `logging.getLogger`; `scripts/rag/` — 11 `shared.logger` importers, 20 `logging.getLogger` only; `scripts/shared/security/startup_flow.py` imports `shared.logger` for `AGENT_LOG_PATH`; 23 non-agent modules import `shared.logger` in total (REQ-002; AC-003).
   - A follow-up sentence: moving this decision to an ADR or a canonical-source registry entry is an owner-revisable option, not implemented here (Plan Background governance record).
2. Extend the front matter `related:` list with `agent_10_01_operations-and-observability-startup-and-health.md` (plain `.md` basename, no duplicate) (REQ-004 cross-link; `check_related_links` verifies the basename exists).

### Method
- One appended subsection inside section 3 plus one front-matter line; existing bullets untouched.

### Details
- The subsection names the section as "the contract the repository follows" without asserting canonical authority (avoiding the `check_canonical_document_prose.py` unregistered-canonical warning; Plan Background governance record).
- The wording never uses the literal "Needs confirmation" phrase (gate mapping in `rules/tool-gates.md`; REQ-004/AC-004 applies to this file's deferred-items sentence too).

## Compatibility considerations
- The plan's Phase order is this record first, then `agent_10_01` (`20261221-210340_03`), then the `scripts/shared/logger.py` docstring (`20261221-210340_01`); all three land in one change carrying the same contract wording.
- Docs content policy: the record states contracts, module classes, and a dated closed inventory — not a per-module logger catalog (Plan Documentation Impact; `skills/DESIGN.md`).
- File grows from 8445 B; docs files are not size-gated by `check_module_size.py`.

## Security considerations
- The record explicitly forbids creating a new destination for secrets or secrets-masked content through a future root handler (REQ-001), keeping the value-based redaction model's limits visible to future changers.

## Rollback considerations
- Revert the single commit; the subsection and front-matter line are recoverable from git history.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` — pass (REQ-006).
- `uv run python tools/check_needs_confirmation_inventory.py` — exit 0, no new finding (AC-004).
- `uv run python tools/run_validation_gates.py` — exit 0 (fast mode; AC-005).
- Inventory consistency: the subsection's numbers match the Plan Background inventory (AC-003).

## Completion criteria
- Section 3 carries the decision-record subsection with the contract, no-root-handler outcome, exempt classes, migration constraints, and the labeled import-verified inventory; the numbers match AC-003; the front matter links `agent_10_01`; docs gates and the marker inventory exit 0 (AC-001, AC-003, AC-004, AC-005).

## Out of Scope
- Converting any module between ports, root-handler creation, event bus and MCP server process ports, ADR creation or `config/adr_authority.toml` / `config/documentation_canonical_sources.toml` registration, NC inventory registration of the deferred items (Plan Out of Scope; Unknowns NC-F1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:52 | 2026-12-21 21:54 | Appended the `### Logging-port decision (2026-12-21)` subsection to section 3 (contract paragraph, no-root-handler bullet, exempt classes, migration constraints, labeled import-verified inventory with HEAD `6177a79e2...`, ADR-revisability note) and the reciprocal front matter `related` entry |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:54 | 2026-12-21 21:58 | `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_needs_confirmation_inventory.py` all pass; `run_validation_gates.py` fast: all gates pass; inventory numbers match the Plan Background (AC-003) |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004, REQ-006
- **Source issue**: `issues/20261220-235029_startuprev003_agent-log-port-decision.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-085436_startuprev003_agent-log-port-decision.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-210340
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

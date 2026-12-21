## Goal
- Amend the usage-scope docstring lines of `scripts/shared/logger.py` so the documented usage agrees with the logging-port decision recorded in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` and with the shipped imports (REQ-003; Issue Acceptance Criteria item 3).

## Scope
**Release unit**: N/A: no release unit (Plan: a decision record validated by the unchanged behavior suite and the gate run)

## Assumptions
- The chosen contract is settled by owner decision (Plan Assumptions): no root handler is added; the `Logger` contract text is amended (memo owner-confirmation policy: proceed with the recommended proposal).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: the docstring lines (`scripts/shared/logger.py:4-10`: "Shared logging setup for entry-point scripts.", "Usage (entry-point scripts only):", "Library modules should use:") are unchanged at the quoted lines.
- The sibling procedures `20261221-210340_02` (decision record in shared_03_01) and `20261221-210340_03` (agent operations constraint) land in the same change, so the docstring may restate the recorded contract as settled.

## Design decisions
- Use the Plan's verbatim contract shape in the docstring (identical wording to the two docs targets) so all three locations carry one paragraph and cannot drift (Plan Design: "all three carry the same one-paragraph contract wording").
- Keep the docstring's existing structured-log usage examples (JSON-lines / context) — only the three usage-scope lines change.

## Alternatives considered
- Adding a root handler and converting modules to `logging.getLogger`: rejected by the Plan Assumptions owner decision (root handler would route third-party and partially-redacted content into a new destination; Issue Constraint forbids it).

## Implementation
### Target file
`scripts/shared/logger.py`

### Procedure
1. Replace the module docstring's usage-scope lines (`:4-10`) so they state the recorded contract: `Logger` is the entry-point logging port and the port for modules whose records must persist in that process's log file, constructed through the shared path constants (`AGENT_LOG_PATH` for the agent process, `server_log_path` for MCP servers); library modules that do not own a process log file use `logging.getLogger(__name__)`; the agent process configures no root handler (REQ-001, REQ-003).
2. Remove the contradictory "Usage (entry-point scripts only):" framing so the docstring no longer forbids the port the 13 `Logger`-side agent modules depend on (AC-001).
3. Keep the module docstring header line (`scripts/shared/logger.py`), the structured-log usage examples, and every import, signature, class, and behavior line byte-identical (REQ-003, REQ-005; AC-002: the diff is docstring lines only).

### Method
- Docstring-only edit in the first 16 lines of the file; no code line touched.

### Details
- `tests/shared/test_logger.py` exercises `Logger` behavior (handlers, redaction, structured output), not the docstring text, so it passes unchanged (REQ-006).
- The new wording names the shared path constants rather than literal log paths, matching the AGENT_LOG_PATH single-literal constraint (REQ-001 migration constraints).

## Compatibility considerations
- The docstring is imported nowhere; no tool or test reads the module docstring text (Plan Design fallout check). `docs/40_shared/shared_01_overview.md` states only the English-only log-message rule and needs no edit (Plan Documentation Impact).
- The `check_module_size.py` gate runs on the changed scripts file; the edit is text-only (8045 B, no baseline entry).

## Security considerations
- N/A: docstring wording only; no logging behavior or redaction path changes.

## Rollback considerations
- Revert the single commit; text-only change.

## Validation plan
- `uv run pytest tests/shared/test_logger.py -v` — pass unchanged (REQ-006; AC-005).
- `git diff scripts/shared/logger.py` — docstring lines only; overall `git diff --name-only` covers exactly the three target files and no `scripts/agent/` module (AC-002).
- `uv run python tools/run_validation_gates.py` — exit 0 (fast mode) (REQ-006; AC-005).

## Completion criteria
- The docstring states the same split as the shared-infra decision record (`Logger` for entry points and log-file-owning modules via the shared path constants; `logging.getLogger(__name__)` for library modules; no root handler in the agent process), contains no "entry-point scripts only" prohibition contradicting shipped imports, the diff is docstring-only, and the logger suite plus gates pass (AC-001, AC-002, AC-005).

## Out of Scope
- Any module conversion between ports, any logger construction/verbosity/rotation change, root-handler creation, event bus and MCP server process ports (Plan Out of Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:55 | 2026-12-21 21:57 | `scripts/shared/logger.py`: usage-scope docstring replaced with the recorded contract wording (constants-based usage example, no-root-handler statement, decision-record citation); diff is a single docstring hunk `@@ -4,6 +4,12 @@`, no code line touched |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:57 | 2026-12-21 21:58 | `pytest tests/shared/test_logger.py`: 38 passed unchanged; `run_validation_gates.py` fast: all gates pass incl. `check_docstrings` and `check_module_size.py` |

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
- **Requirement ID**: REQ-001, REQ-003, REQ-005, REQ-006
- **Source issue**: `issues/20261220-235029_startuprev003_agent-log-port-decision.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-085436_startuprev003_agent-log-port-decision.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-210340
- **Related target files**: `scripts/shared/logger.py`

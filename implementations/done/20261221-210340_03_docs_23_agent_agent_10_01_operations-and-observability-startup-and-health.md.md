## Goal
- Reflect the logging-port decision in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`: a diagnostics-destination constraint in `## Key Constraints` and the two deferred owner decisions in `## Known Limitations / Unresolved Issues`, so operators can tell which startup diagnostics land in `agent.log` and which land on stderr (REQ-004).

## Scope
**Release unit**: N/A: no release unit (Plan: a decision record validated by the unchanged behavior suite and the gate run)

## Assumptions
- Owner decisions from the Plan Assumptions: no root handler is added (future option stays open); the banner-stage destination is recorded as an open owner preference without inventing a preference (memo policy: proceed with the recommended proposal).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: `## Key Constraints` (`:47-55`, six bullets) and `## Known Limitations / Unresolved Issues` (`:106-110`, three bullets) are unchanged; the document states startup/health behavior without saying where diagnostics land.
- The sibling procedure `20261221-210340_02` lands the shared-infra decision record in the same change and is the link target.

## Design decisions
- Two bullets added (one per target section), each linking to the shared-infra decision record by basename (`shared_03_01_runtime_and_execution-config-and-logging.md`) — the constraint states the observable outcome (which port reaches `agent.log`), the limitations name the two open owner decisions (future root handler; banner-stage destination) as open decisions without the "Needs confirmation" marker phrase (Plan Design: `rules/tool-gates.md:25` marker gate mapping).
- Front matter `related:` gains `shared_03_01_runtime_and_execution-config-and-logging.md`; the shared doc gains the reverse link in its own procedure (reciprocity is convention, `check_related_links` only verifies the basename exists).

## Alternatives considered
- Registering the two deferred items as `Needs confirmation` inventory entries: deferred to an owner action (Plan Unknowns NC-F1); the wording here must not contain the marker phrase.

## Implementation
### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure
1. Append one bullet to `## Key Constraints`: the agent process configures no root logging handler, so agent diagnostics written through `Logger` (the startup sequence modules: `startup.py`, `startup_validation.py`, `startup_mcp_starter.py`, `startup_component_init.py`, `startup_reporter.py`, `services/routing_drift.py`, and the other modules named in the shared-infra inventory) reach `/opt/llm/logs/agent.log`, while modules using `logging.getLogger` (for example `agent/startup_banner.py`) reach only stderr at WARNING or higher and drop INFO records; the contract is recorded in `shared_03_01_runtime_and_execution-config-and-logging.md` (REQ-004; AC-004).
2. Append two bullets to `## Known Limitations / Unresolved Issues`: (a) whether the agent process should configure a root logging handler so `logging.getLogger` diagnostics reach `agent.log` is an open owner decision, not approved by the recorded contract (the value-based redaction model limits what such a handler would capture); (b) the destination owners want for banner-stage diagnostics (`agent/startup_banner.py`, today stderr-only at WARNING+) is an open owner preference; neither is changed by the recorded decision (REQ-004; AC-004).
3. Extend the front matter `related:` list with `shared_03_01_runtime_and_execution-config-and-logging.md` (plain `.md` basename, no duplicate) (cross-link verification).
4. Do not use the literal phrase "Needs confirmation" anywhere in the new text (AC-004; `check_needs_confirmation_inventory.py`).

### Method
- Two appended bullets and one front-matter line; existing bullets and sections untouched.

### Details
- The constraint bullet names `/opt/llm/logs/agent.log` because the section already documents operator-facing file behavior; the shared-infra record keeps the contract itself path-constant-based (Plan Background: the path literal is centralized by the predecessor).
- Phrase the deferred items as "open owner decision" / "open owner preference" — settled-record style, matching the section's existing "Explicit in code" pattern rather than the NC marker (Plan Background governance record).

## Compatibility considerations
- No other docs file mentions a logging port (Plan Background whole-`docs/` search), so no further documentation edits are needed; `docs/40_shared/shared_01_overview.md` is untouched.
- The startup tests are not re-run (no startup module or logger construction changes; Plan Tests).

## Security considerations
- The limitation bullet deliberately records the redaction caveat (value-based coverage limits) so a future root-handler decision cannot be made without seeing it (Plan Risk mitigation).

## Rollback considerations
- Revert the single commit; bullets and front-matter line recoverable from git history.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` — pass (REQ-006).
- `uv run python tools/check_needs_confirmation_inventory.py` — exit 0, no new finding (AC-004).
- `uv run python tools/run_validation_gates.py` — exit 0 (fast mode; AC-005).

## Completion criteria
- `## Key Constraints` carries the diagnostics-destination bullet, `## Known Limitations / Unresolved Issues` carries the two open-decision bullets, the front matter links `shared_03_01_...`, no "Needs confirmation" phrase appears in the new text, and the docs gates plus marker inventory exit 0 (AC-004, AC-005).

## Out of Scope
- Editing `agent/startup_banner.py` or any other module, choosing the banner destination, adding a root handler, NC inventory registration (Plan Out of Scope; Unknowns NC-F1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:54 | 2026-12-21 21:55 | Appended the diagnostics-destination bullet to `## Key Constraints`, the two open-owner-decision bullets (root handler; banner-stage destination) to `## Known Limitations / Unresolved Issues`, and the reciprocal front matter `related` entry to `shared_03_01_...`; no "Needs confirmation" phrase in the new text |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:55 | 2026-12-21 21:58 | `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`, `check_needs_confirmation_inventory.py` all pass (no new finding); `run_validation_gates.py` fast: all gates pass |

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
- **Requirement ID**: REQ-004, REQ-006
- **Source issue**: `issues/20261220-235029_startuprev003_agent-log-port-decision.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-085436_startuprev003_agent-log-port-decision.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-210340
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

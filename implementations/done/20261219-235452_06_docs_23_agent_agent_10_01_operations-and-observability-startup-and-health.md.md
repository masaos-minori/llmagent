## Goal

- Add one sentence to the exit-sequence section of `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` recording the coordinator fallback keep decision: the no-budget step bound and the settle guard are construction-path guards, not legacy paths (REQ-002: the kept fallbacks get their documentation statement next to the sequence that uses them).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: one sentence in the shutdown-sequence (exit sequence) section of `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`.
- **Out-of-Scope**: the numbered step list, the Known Limitations section, and every other section of the document.

## Assumptions

- Repository evidence (verified again in this cycle): the section describes the armed deadline (`shutdown_deadline_seconds`), the settling window (`shutdown_settle_seconds`), and each step's bounded outcome, but names neither fallback constant; `rg -n "_SHUTDOWN_TIMEOUT_S" docs/` and `rg -n "_SETTLE_TIMEOUT_S" docs/` both return no match, so this sentence is the only documentation statement of the two constants' role.
- The overlap on this document with the startuprev001 and startuprev005 Plans is compatible: those Plans target the routing-drift check text and stale stage comments in other sections of the same document, not the exit-sequence section (recorded in the three Plans' Assumptions; the `check_plan_target_overlaps.py` finding is judged here).
- The document currently sits in the known docs-length warning band; adding one line keeps it inside the same band, so no length restructuring is needed.

## Design decisions

- The sentence names the constants as code symbols so the docs checker can resolve them against `scripts/agent/resource_shutdown_coordinator.py`; it states both production guarantees (budget always armed, settle value config-validated) so a reader does not mistake the fallbacks for reachable production behavior.

## Alternatives considered

- Recording the decision only in the coordinator comments (row 2's document): rejected as sufficient by the Plan — item 2 was the one kept fallback with no documentation statement at all, so the Plan's target table adds this row precisely because code comments alone leave the docs silent.

## Implementation
### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure
1. In the exit-sequence section, append one sentence to the introductory paragraph that describes the armed deadline, just before "The steps run in this order:": a coordinator built without an armed budget bounds every blocking step by its own `_SHUTDOWN_TIMEOUT_S` fallback, and `_SETTLE_TIMEOUT_S` guards a non-numeric `shutdown_settle_seconds`; the production `AgentREPL` construction always arms a budget and the config path validates the settle value, so both fallbacks are kept construction-path guards, not legacy paths (the decision is recorded in `scripts/agent/resource_shutdown_coordinator.py`).

### Method
- One sentence insertion into an existing paragraph; the numbered step list and its wording stay unchanged.

### Details
- Keep the sentence declarative and free of line-number references so it stays valid after code edits shift lines.

## Compatibility considerations

- The sentence must agree with row 2's rewritten coordinator comments; implement this document's row after row 2 lands so the code and docs statements are worded consistently.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` is also targeted by the startuprev001 and startuprev005 procedures; each edits a distinct section, so their docs-checker results stay independent.

## Security considerations

- N/A: documentation text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_quality.py` through `uv run python tools/run_validation_gates.py` reports no new finding for this document (Plan Phase 4, AC-7).
- `rg -n "_SHUTDOWN_TIMEOUT_S|_SETTLE_TIMEOUT_S" docs/` now reports this sentence (it returned no match before the change).

## Completion criteria

- The exit-sequence section names both fallback constants and their keep rationale, and the docs quality gate reports no new finding.

## Out of Scope

- Any other `docs/` statement of the five kept paths (items 1, 4 and 5 are recorded in code per the Plan's decision table).
- The Known Limitations section's existing deadline bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the decision sentence into the exit-sequence paragraph | Completed | 20261220-082943 | 20261220-082943 | Plan Phase 4; execute after row 2's comment rewrite for consistent wording Decision sentence inserted into the exit-sequence paragraph before the numbered step list |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docs-only row; the docs checker is the verification |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Plan Phase 4; docs gate included |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation change itself |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (coordinator fallbacks documented in the sequence that uses them)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

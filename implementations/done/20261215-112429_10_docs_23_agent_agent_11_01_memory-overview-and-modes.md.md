## Goal
State the wiring once in `agent_11_01` (`REQ-007`, `REQ-009`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the Episodic Memory section (lines 51-60). English only.

## Assumptions
- Owner decision of 2026-12-15 (Option A, wire the layer; quote "Episodic Memoryを本番環境で利用します") recorded in the Issue. Quote it at the top of the implemented change.
- Documentation-only row; verify each claim with `rg` against `scripts/` in the same pass and edit through `skills/python-documentation/SKILL.md`.

## Design decisions
- Add a short `### Wiring` subsection: the facade is constructed in `scripts/agent/factory.py` when `use_memory_layer` is true and reached as `ctx.services_required.memory`; extraction runs in the persist step and at session transitions; the per-turn consumer is `ConversationStateManager.handle_memory_injection`.

## Alternatives considered
N/A: a wording addition.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
1. Add the subsection. 2. Run the doc gates.

### Method
Do not restate claims about per-turn injection as already live; the injection Plan lands next.

### Details
Section `agent_11_01...:51-60`.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The subsection names the construction site, the extraction points, and the per-turn consumer; the doc gates pass.

## Out of Scope
- The per-turn block building (injection Plan), `/stats` counters, plumbing the remaining `MemoryConfig` keys into policies (config Plan), the dedup threshold, deleting any memory module, the production-enablement calibration.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the wiring subsection | Completed | 20261215-144517 | 20261215-144517 | Step2 clean; Files: docs/23_agent/agent_11_01_memory-overview-and-modes.md (new Wiring subsection) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261215-144517 | 20261215-144517 | ruff, mypy, lint-imports, bandit, check_docstrings, module size, docs consistency, reference --check clean; full suite 19756 passed; diff-cover 93% (5 of 83 changed lines uncovered) |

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
- **Requirement ID**: `REQ-007`, `REQ-009` (document the wiring)
- **Source issue**: issues/done/20261214-192201_memrev001_resolve-memory-layer-wiring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112429
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

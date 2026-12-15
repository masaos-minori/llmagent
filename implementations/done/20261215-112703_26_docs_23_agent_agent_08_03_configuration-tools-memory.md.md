## Goal
Update `docs/23_agent/agent_08_03_configuration-tools-memory.md` at lines 56-75 (key table and not-supported paragraph) (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: lines 56-75 (key table and not-supported paragraph). English only.

## Assumptions
- Owner decision of 2026-12-15 (plumb the keys) recorded in the Issue, with per-key exceptions derived from evidence: `memory_min_importance` (no canonical reader since the cutover) and `agent_memory_max_startup_snippets` are deleted (Plan Problem).
- Procedures of this Plan are gated: they wait for the wiring Plan (phase 1) and the dedup threshold Plan (phase 2); the owner clears the marker in each Notes cell.
- Shared constants live in `scripts/shared/memory_defaults.py` (leaf module) so `agent.config_dataclasses` does not import the memory package.
- Documentation-only row; verify each claim with `rg` and edit through `skills/python-documentation/SKILL.md`.

## Design decisions
- Remove the `memory_min_importance` statement, state the content-chars bound and the events-per-session behavior, and note that `memory_fts_limit` governs FTS only.

## Alternatives considered
N/A: wording.

## Implementation
### Target file
`docs/23_agent/agent_08_03_configuration-tools-memory.md`

### Procedure
1. Edit lines 56-75 (key table and not-supported paragraph). 2. Run the doc gates and the generator `--check`.

### Method
Name the code that applies each key.

### Details
Remove the `memory_min_importance` statement, state the content-chars bound and the events-per-session behavior, and note that `memory_fts_limit` governs FTS only.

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
- The passage matches the code and the doc gates pass.

## Out of Scope
- The wiring and the embedding client configuration (wiring Plan), the dedup decision (threshold Plan), counters, injection, module merges, retention keys, `memory_embed_url`, `memory_embed_dim`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the passage | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there Step2 clean; Files: docs/23_agent/agent_08_03_configuration-tools-memory.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there; ruff, mypy, lint-imports, bandit, check_docstrings, module size, docs consistency, reference --check clean; full suite 19744 passed; diff-cover 100% |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: issues/20261214-192202_memrev002_fix-inert-memory-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110727_memrev002_fix-inert-memory-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112703
- **Related target files**: `docs/23_agent/agent_08_03_configuration-tools-memory.md`

## Goal
Read the shared constants in `InjectionPolicy` and delete `min_importance` (``REQ-002`, `REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Read the shared constants in `InjectionPolicy` and delete `min_importance`. Not in scope: other keys and the other documents of this Plan.

## Assumptions
- Owner decision of 2026-12-15 (plumb the keys) recorded in the Issue, with per-key exceptions derived from evidence: `memory_min_importance` (no canonical reader since the cutover) and `agent_memory_max_startup_snippets` are deleted (Plan Problem).
- Procedures of this Plan are gated: they wait for the wiring Plan (phase 1) and the dedup threshold Plan (phase 2); the owner clears the marker in each Notes cell.
- Shared constants live in `scripts/shared/memory_defaults.py` (leaf module) so `agent.config_dataclasses` does not import the memory package.

## Design decisions
- One definition per default; deleted keys go with all their plumbing in the same commit.

## Alternatives considered
Per-key alternatives are in the Plan Design.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
1. Import the constants; set `max_episodic` and `max_snippet_length` defaults from them. 2. Delete the `min_importance` field. 3. Drop the `policy.min_importance == 0.3` assertion in the companion test.

### Method
Edit only the named declarations; run the named tests after each step.

### Details
Lines `injection.py:98-103`; no reader of `min_importance` exists.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Drop the `min_importance` assertion at `:221`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py` passes.

## Compatibility considerations
N/A: values at construction are restart-only; deleted keys ship with the deployment that overwrites `/opt/llm/config/agent.toml`.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_production_config_validator.py tests/agent/commands tests/integration/test_standard_config_integration.py tests/agent/memory tests/agent/test_agent_factory.py`
- `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py tests/agent/services/test_config_reload.py`
- `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_config_fields.py`, `uv run python tools/check_module_size.py`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The wiring and the embedding client configuration (wiring Plan), the dedup decision (threshold Plan), counters, injection, module merges, retention keys, `memory_embed_url`, `memory_embed_dim`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there Step2 clean; Files: scripts/agent/memory/injection.py, tests/agent/memory/test_memory_injection_security.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there |
| 3 | Update documentation: covered by the documentation documents of this Plan | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261214-192202_memrev002_fix-inert-memory-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110727_memrev002_fix-inert-memory-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112703
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`

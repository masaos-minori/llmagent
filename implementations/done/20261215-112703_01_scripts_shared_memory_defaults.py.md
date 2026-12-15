## Goal
Create the leaf module holding the eight shared default constants (``REQ-001``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Create the leaf module holding the eight shared default constants. Not in scope: other keys and the other documents of this Plan.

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
`scripts/shared/memory_defaults.py` (new)

### Procedure
1. Create the module with a `path — description` docstring and the constants `MEMORY_MAX_INJECT_EPISODIC = 3`, `MEMORY_MAX_CONTENT_CHARS = 500`, `MEMORY_EMBED_TIMEOUT_SEC = 5.0`, `MEMORY_FTS_LIMIT = 50`, `MEMORY_RRF_K = 60`, `MEMORY_RECENCY_DAYS = 7.0`, `MEMORY_MAX_EVENTS_PER_SESSION = 20`, `MEMORY_DEDUP_THRESHOLD = 0.3`. 2. Import nothing.

### Method
Edit only the named declarations; run the named tests after each step.

### Details
New file under `scripts/shared/`; `.importlinter` keeps `shared` a leaf.


Names this document creates: `MEMORY_MAX_INJECT_EPISODIC` (new), `MEMORY_MAX_CONTENT_CHARS` (new), `MEMORY_EMBED_TIMEOUT_SEC` (new), `MEMORY_FTS_LIMIT` (new), `MEMORY_RRF_K` (new), `MEMORY_RECENCY_DAYS` (new), `MEMORY_MAX_EVENTS_PER_SESSION` (new), `MEMORY_DEDUP_THRESHOLD` (new).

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
| 1 | Apply the change in this file | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there Step2 clean; Files: scripts/shared/memory_defaults.py (new); OUT-OF-SCOPE FALLOUT (plan archived, owner precedent): tests/agent/test_config_effective_snapshot.py (equal count 28 to 29), tests/agent/services/test_config_reload.py and test_config_reload_parity.py (memory_max_content_chars classification rows), regenerated registry/manifests/agent_api.yaml, registry/manifests/config_ownership.yaml, docs/23_agent/agent_14_reference-api-subpackages-generated.md |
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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261214-192202_memrev002_fix-inert-memory-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110727_memrev002_fix-inert-memory-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112703
- **Related target files**: `scripts/shared/memory_defaults.py`

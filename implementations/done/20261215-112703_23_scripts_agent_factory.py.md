## Goal
Plumb the configured values in the memory construction function (``REQ-006`, `REQ-007``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Plumb the configured values in the memory construction function. Not in scope: other keys and the other documents of this Plan.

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
`scripts/agent/factory.py`

### Procedure
1. Write the per-key tests first in the companion file (they fail until this step). 2. In the memory construction function (added by the wiring Plan) pass `InjectionPolicy(max_episodic=cfg.memory_max_inject_episodic, max_snippet_length=cfg.memory_max_content_chars)`, `ExtractionPolicy(max_events_per_session=cfg.memory_max_events_per_session, max_entries=cfg.memory_max_events_per_session)`, `DedupPolicy(threshold=cfg.memory_dedup_threshold)`, ingestion `max_content_chars=cfg.memory_max_content_chars`, and `HybridRetriever(fts_limit=..., rrf_k=..., recency_days=...)`. 3. Assert `memory_embed_enabled`, `memory_embed_timeout_sec`, `memory_local_only` reach the embedding client.

### Method
Edit only the named declarations; run the named tests after each step.

### Details
Depends on the wiring Plan's function; the legacy builder at `git show 34e285b12^:scripts/agent/factory.py` passed these values.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Add one test per retained key proving the configured value reaches the policy, retriever, ingestion, or embedding client attribute.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py` passes.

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
| 1 | Apply the change in this file | Completed | 20261215-150132 | 20261215-150132 | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the memory construction function this Plan extends is added by that Plan; plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md phase 2 - the single threshold source in `enums.py` is decided there Step2 clean; Files: scripts/agent/factory.py, tests/agent/test_agent_factory.py |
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
- **Requirement ID**: `REQ-006`, `REQ-007`
- **Source issue**: issues/20261214-192202_memrev002_fix-inert-memory-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110727_memrev002_fix-inert-memory-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112703
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`

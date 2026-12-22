## Goal
Read `mdq_rag_mode` from the configuration mapping into `AgentConfig` (`REQ-003`), and prove the round trip through the reload payload.

## Scope
**Release unit**: mdq-vocabulary-and-override

## Assumptions
- Depends on seq 01.
- `agent_config_payload` renders every top-level `AgentConfig` field not listed in `_PAYLOAD_AGENT_FIELDS` (`scripts/agent/config_builders.py:298-304`), so the new field round-trips with no payload change; confirm it by test, do not edit the payload code.

## Design decisions
- Use `_get_str_or_default` (already imported at `scripts/agent/config_builders.py:49`), the string getter the sibling builders use; the default is `AgentConfig.mdq_rag_mode`, so the dataclass owns the default.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-01 to UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/config_builders.py`

### Procedure
- In `_assemble_agent_config`, add `mdq_rag_mode=_get_str_or_default(cfg, "mdq_rag_mode", AgentConfig.mdq_rag_mode),` directly after the `pending_timeout_minutes=...` argument (`:221-226`).

### Method
- Edit the keyword arguments of the `AgentConfig(...)` call only.

### Details
- Do not add a `CONFIG_FIELD_REGISTRY` entry: registry entries are section-scoped (`scripts/agent/services/config_outcome_classification.py:111-112`) and a top-level key is `[RESTART]` (Plan Background).

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: Add three tests after `test_pending_timeout_minutes_read_from_mapping` (`:543-545`): `test_mdq_rag_mode_default_when_absent` (new) (new; `build_agent_config(_MIN_CFG).mdq_rag_mode == AgentConfig.mdq_rag_mode == "auto"`), `test_mdq_rag_mode_read_from_mapping` (new) (new; `{**_MIN_CFG, "mdq_rag_mode": "mdq"}` gives `"mdq"`), and `test_mdq_rag_mode_survives_the_reload_payload_round_trip` (new) (new; `build_agent_config(agent_config_payload(cfg)).mdq_rag_mode == "rag"` for a config built with `"rag"`).
  - Validation: `uv run pytest tests/agent/test_config_builders.py -q`.

## Compatibility considerations
N/A: the only behavior changes are the ones recorded in the Plan (classifier-only terms keep the MDQ hint; an explicit override is honored; an invalid override value is rejected at load).

## Security considerations
N/A: no input, path, or trust boundary changes; the new value is checked against a closed set at load.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py -q`
- mypy and the fast gates; diff-scoped coverage `--fail-under=90`.

## Completion criteria
- The builder maps the key, the default is `"auto"`, and the payload round trip keeps the value.

## Out of Scope
- Validation of the value (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the builder read | Pending | — | — | |
| 2 | Add the three builder tests | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-003` (builder read), `REQ-005` (builder key test)
- **Source issue**: issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-102614_replrev006_mdq-keyword-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-105643
- **Related target files**: `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py`

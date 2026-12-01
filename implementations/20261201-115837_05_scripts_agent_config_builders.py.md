## Goal
Make the Repository Context section visible to the assembly and reload paths: assemble it in `_assemble_agent_config` and render it in the reload payload (REQ-001, REQ-004: a section change must reach the reload candidate).

## Scope
- Add the section to the assembly loop and to `_PAYLOAD_SECTIONS`.
- Add the model to the payload-rendering section tuple.
- No change to production validation, tool-registry resolution, or any existing section.
**Release unit**: N/A: not part of a release unit

## Assumptions
- `build_agent_config()` (`scripts/agent/config_builders.py:222`) is the candidate-build entry the reload path calls with `cfg_override`, so assembling the section here is the same path `/reload` uses.
- The section is reached only through the row 4 builder; this module adds no key reading of its own.

## Design decisions
- The new section joins the existing per-section validation loop rather than getting its own call, so `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`) remains the single validation entry point.
- `_PAYLOAD_SECTIONS` is the single source of the flat payload shape, so the section is rendered by `agent_config_payload` (`scripts/agent/config_builders.py:238`) only after it is added there.

## Alternatives considered
- Rendering the section as a nested payload key. Rejected: the payload contract is flat keys, and a nested value would make the reload candidate differ from the startup build.

## Implementation
### Target file
`scripts/agent/config_builders.py`

### Procedure
1. Add `repository_context` to `_PAYLOAD_SECTIONS` (`scripts/agent/config_builders.py:61`).
2. Add `RepositoryContextConfig` (row 1) to the `_PayloadSection` tuple (`:63`) that `_section_payload()` accepts.
3. In the assembly loop at `:171-176`, append the `("repository_context", repository_context)` pair after `("approval", approval)`; keep the tuple order so the diff stays in the module's existing shape.
4. Pass `repository_context=_build_repository_context_config(cfg)` in the `AgentConfig(...)` construction (`:161-176`), and build it before the loop so the loop can validate it.

### Method
- Order the new assembly line with the other section builders (the module builds each section, then validates, then constructs), so no section is validated before it is built.

### Details
- Module size stays under the 24576 B gate (9999 B now).
- `_run_production_validation()` (`scripts/agent/config_builders.py:146`) is unchanged; it accepts the new keys only after row 28 registers the model in the derived key set, so row 6 cannot land before row 28.

## Compatibility considerations
- `AgentConfig` gains one optional field, so the 30 `tests/` and 14 `scripts/` consumers are unaffected.
- `tests/agent/test_config_builders.py` (row 19, not this row's companion) asserts payload rendering for the existing sections; the new case follows that pattern.

## Security considerations
N/A: this module performs no file access and prints no value; the message it raises names the failing key, never a value.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py -v` (Validation plan row 1).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- A config dict containing the new keys produces a `RepositoryContextConfig` on the built `AgentConfig`, and `agent_config_payload()` renders those keys back into the flat payload, so a changed key is visible to the reload candidate.

## Out of Scope
- The accepted production key set (row 28) and the reload commit step (row 13).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the section to `_PAYLOAD_SECTIONS`, `_PayloadSection`, the assembly loop, and the `AgentConfig` construction | Pending | — | — | — |
| 2 | Tests: row 19 (`tests/agent/test_config_builders.py`) is not this row's companion (two rows name it) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-001` (assembly of the section), `REQ-004` (the reload candidate must render it)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/config_builders.py`

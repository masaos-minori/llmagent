## Goal
The rag_pipeline package declares its config file name once, in its leaf module (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`.
- Out of scope: Config keys and defaults.

## Assumptions
- The mcpconv008 and mcpconv005 Plans and the srvref003, 006, 001, 009, 007 and 008 Plans are implemented, so every module is in its final shape for this change.
- The git command name `git` and the mdq capacity key `MDQ_STORE_KEY` are different concepts from the server key and stay.
- Server keys stay in the server modules and `server_key` is not resolved by the launcher: launcher keys keep coming from `server_name` as pinned.

## Design decisions
- Teach the launcher to resolve a constant-valued `own_config_file`, then use constants everywhere in Python; the leaf module of each package owns the file name.

## Alternatives considered
Rejected: constants that refer to the class attribute, because import-time posture builders run before the class definition.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Procedure
Define `RAG_PIPELINE_OWN_CONFIG_FILE` (new) and use it for every config file name literal in the module.

### Method
Edit the file.

### Details
- Add `RAG_PIPELINE_OWN_CONFIG_FILE = "rag_pipeline_mcp_server.toml"` at module level (above the first use, after the imports).
- Replace the literal in `ConfigLoader().load(...)` and the `"own_config_file"` value of the config view with `RAG_PIPELINE_OWN_CONFIG_FILE`.
- Docstrings and comments that only mention the file name stay as prose.

## Compatibility considerations
The file name value is unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n 'rag_pipeline_mcp_server.toml' scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`: only the constant definition remains in code (docstrings excluded).
- `uv run pytest tests/mcp_servers/rag_pipeline -q -p no:randomly`: pass.
- `uv run mypy scripts/mcp_servers/rag_pipeline`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: one string literal of the file name remains in code.

## Out of Scope
- Config keys and defaults.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-163053 | 20261223-163053 | Implemented; tests pass |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024929_srvref002_server-key-config-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-162105
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

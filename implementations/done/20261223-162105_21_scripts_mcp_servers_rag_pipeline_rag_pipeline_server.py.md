## Goal
The rag_pipeline server class uses the declared file name and key constants (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`.
- Out of scope: Routes, posture and tool dispatch.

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
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
Import `RAG_PIPELINE_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `RAG_PIPELINE_SERVER_KEY` for the class `server_key`, including the `build_tools_response` argument.

### Method
Edit the file.

### Details
- Delete the local `RAG_PIPELINE_OWN_CONFIG_FILE = "..."` assignment (if the module still defines one) and import `RAG_PIPELINE_OWN_CONFIG_FILE` from `mcp_servers.rag_pipeline.rag_pipeline_models` in the existing import of that module.
- Class attribute `own_config_file = RAG_PIPELINE_OWN_CONFIG_FILE` and `server_key = RAG_PIPELINE_SERVER_KEY`.
- In `list_tools` pass `RAG_PIPELINE_SERVER_KEY` instead of the literal `"rag_pipeline"`.
- The key constant `RAG_PIPELINE_SERVER_KEY` keeps its definition in this module.

## Compatibility considerations
Discovered `own_config_file` and keys are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_launcher.py tests/mcp_servers/test_server_key_declaration.py -q -p no:randomly`: pass.
- `uv run pytest tests/mcp_servers/rag_pipeline -q -p no:randomly`: pass.
- `uv run mypy scripts/mcp_servers/rag_pipeline`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`, `AC-4`: one literal each; the launcher still finds the server.

## Out of Scope
- Routes, posture and tool dispatch.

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024929_srvref002_server-key-config-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-162105
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

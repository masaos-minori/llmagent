## Goal

Create the catalog-and-server agreement test: read every `[server.*]` entry of `config/tool_catalog.toml` and prove that its `required_capability` is published by the owning server module or recorded in an explicit legacy-body exemption map, so the catalog name and the server's published names can no longer drift unnoticed (REQ-003; Plan AC-4).

## Scope
**Release unit**: reason-and-tripwire

- In scope: one new contract-test module covering all ten `[server.*]` entries.
- Out of scope: making any exempted server publish (Issue Out-of-Scope), the producer/handler changes (rows 1, 2), and the startup reason (row 3).

## Assumptions

- This document executes after rows 1 and 2 land (Plan Phase 3 follows Phase 1), so the shell pairing (`SHELL_CAPABILITY` plus the `declared_capabilities` argument) is present in the source it reads.
- The publishers' pairings are the shipped ones: `MDQ_CAPABILITY` at `scripts/mcp_servers/mdq/health_check.py:54` passed on the handler's `make_health_response` call, and `_github_capabilities` at `scripts/mcp_servers/github/github_server.py:153` passing `capabilities=capabilities` on its health handler's call.

## Design decisions

- Evidence rule per server, applied by parsing each health-handler module with the standard-library ast module rather than substring search: publishers must contain a `make_health_response` call carrying `declared_capabilities` (shell) or `capabilities` (mdq, github) and must carry the catalog name as a string constant; exempted servers must carry neither kwarg on any `make_health_response` call nor the catalog name as a string constant. Substring search was rejected — every server module's docstring discusses `make_health_response()` and kwarg names in prose.
- The pairing maps are module-level constants in the test file: `PUBLISHERS` (new) (three catalog keys, each mapping to its health-handler module path and expected kwarg) and `EXEMPTIONS` (new) (the seven legacy-body keys, each mapping to its health-handler module path and a one-line reason: the handler calls `make_health_response` without a capability block, so the Agent reads its `ready` flag through the contract's legacy rule). A new `tools/` gate was rejected per Plan Decision D3 (pytest already covers these paths; the Issue names a Contract category).
- The literal check reads string constants only, not import paths: `from rag.pipeline import ...` at `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:101` is a library import whose text equals the `rag.pipeline` capability, and the exemption pairing points at the health-handler module (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`), which carries neither the name nor a capability kwarg.

## Alternatives considered

- Importing each server module and calling its `/health` handler: rejected — the server modules run config load, auth attach, and app construction at import; the plan's consumer scan already established the body shape is what matters, and text-level pairing is the same evidence the publishers are written in.
- Deriving each key's module from `config/agent.toml` `cmd` entries: rejected — those name the production binaries (`/opt/llm/bin/mcp_shell`), not repository modules.

## Implementation
### Target file
`tests/mcp_servers/test_catalog_capability_agreement.py`
### Procedure
Module-level: load `config/tool_catalog.toml` with the standard-library tomllib reader; define `PUBLISHERS` (new) and `EXEMPTIONS` (new) covering exactly the ten catalog keys (`file_read`, `file_write`, `file_delete`, `rag_pipeline`, `cicd`, `mdq`, `git`, `shell`, `github`, `web_search`); mark the module `pytest.mark.contract` like `tests/mcp_servers/shell/test_readiness_agreement.py`.
### Method
Cases, each asserting one pairing invariant:
1. Classification: the catalog keys equal `PUBLISHERS` (new) keys union `EXEMPTIONS` (new) keys exactly — a new or renamed server entry fails until classified.
2. Catalog self-consistency: every entry's `required_capability` is a member of its `capabilities` list (`config/tool_catalog.toml:26-146`).
3. Publishers: ast-parse each publisher module (paths relative to the repository root, the same convention the sibling shell suites use); assert a `make_health_response` call with the expected kwarg and the catalog name present as a string constant (for shell, the constant assignment `SHELL_CAPABILITY`).
4. Exempted servers: ast-parse each handler module; assert no `make_health_response` call carries `capabilities`, `declared_capabilities`, or `prerequisites`, and the catalog name is absent as a string constant.
5. Renaming tripwire for the shell pairing (Plan AC-4): assert the shell handler passes the value of its own module-level capability constant rather than an inline literal (one ast check on the call argument), so deleting the constant use fails.
### Details
- ast parsing never executes the server modules; each file is read with `open(...).read()` and `ast.parse`.
- Keep each failure message naming the catalog key and the missing evidence, so a future reader can act on the message alone.

## Compatibility considerations

- New file only; no existing test imports it. It joins the Phase-4 command `uv run pytest tests/mcp_servers/` automatically through pytest's discovery.

## Security considerations

- Reads repository source and config text only; no secrets, network, or subprocess.

## Rollback considerations

- Revert the commit (deletes the single file); no other module depends on it.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Contract as shipped | `uv run pytest tests/mcp_servers/test_catalog_capability_agreement.py` | All cases pass for the ten shipped entries |
| Rename tripwire (AC-4) | edit `config/tool_catalog.toml:111` to a perturbed name, rerun the file, then `git checkout -- config/tool_catalog.toml` | The publisher case for shell fails with the perturbed name, and the file is byte-identical after the revert |
| Drop tripwire | temporarily remove the `capabilities=capabilities` argument from the health handler's `make_health_response` call in `scripts/mcp_servers/github/github_server.py`, rerun, revert | The publisher case for github fails |

## Completion criteria

- The test passes as shipped for all ten entries, fails under each named perturbation (renamed catalog capability, dropped published name, unclassified new server), and every exempted entry carries a recorded reason string in `EXEMPTIONS` (new) (REQ-003, AC-4).

## Out of Scope

- Changing any server module, the catalog, or any other test; converting exempted servers to publishers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | New file `tests/mcp_servers/test_catalog_capability_agreement.py` (13 cases: classification, catalog self-consistency, 3 publishers, shell constant tripwire, 7 exemptions) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | Shipped-state run 13 passed; 3 perturbation checks each failed exactly the named case and reverted byte-clean: perturbed `required_capability` (shell publisher + catalog self-consistency), dropped github `capabilities=` (github publisher), appended unclassified `[server.dummy]` (classification case); fast gates Pass |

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
- **Requirement ID**: REQ-003, REQ-005 (catalog-and-server capability agreement with explicit exemptions)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `tests/mcp_servers/test_catalog_capability_agreement.py`

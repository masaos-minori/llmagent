---
title: "MCP Security and Safety Model: MDQ/RAG Boundary Enforcement and mdq-mcp Path Authorization"
area: mcp
tags:
  - mcp
  - security
  - mdq-boundary
related:
  - mcp_05_04_mdq-rag-boundary.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
---
# MCP Security and Safety Model: MDQ/RAG Boundary Enforcement and mdq-mcp Path Authorization

## Boundary Enforcement

Automated pytest checks (`tests/mcp_servers/mdq/test_mdq_rag_boundary.py`) verify the MDQ/RAG boundary during every CI run. Import direction is enforced by the three import-linter contracts (`mdq-no-rag`, `rag_pipeline-no-mdq`, `agent-no-mdq`), which prove that no module in one layer resolves to a package the rule forbids. Connection creation is enforced by an AST check of call sites, resolving each call from the parsed tree, so an aliased import and a connection created inside a wrapper function are found and text in a comment or docstring is not; importing `sqlite3` for row factories and exception types is not itself a violation, and dynamic access through `importlib` or `getattr` is not resolved, so it is a source-level guard rather than a runtime guarantee. Its cases include `test_mdq_layer_has_no_rag_sqlite_references`, `test_rag_pipeline_layer_has_no_mdq_sqlite_references`, `test_agent_layer_has_no_direct_mdq_sqlite_access`, and `test_shared_layer_has_no_direct_mdq_rag_sqlite_access`. The check reads `mcp_servers/mdq`, `mcp_servers/rag_pipeline`, `agent`, and `shared`; `db` and `eventbus` own their stores but are not read, so the checked scope is the scanned layers rather than the whole database-owning set named below.

### Allowed Access Paths

| Layer | DB | Mechanism | Context |
|---|---|---|---|
| `scripts/mcp_servers/mdq/` | `mdq.sqlite` | Its own service | Normal operation |
| `scripts/mcp_servers/rag_pipeline/` | `rag.sqlite` | Its own service | Normal operation |
| Agent Layer | `session.sqlite` | `SQLiteHelper("session")` | Normal operation |
| Agent Layer | `workflow.sqlite` | `SQLiteHelper("workflow")` | Normal operation |
| Agent Layer | `rag.sqlite` | via `RagMaintenanceService` using `SQLiteHelper("rag")` | `/session rag-consistency`, `/session rag-rebuild-fts`, `/session rag-prune-vec` commands |

#### Prohibited Access Paths

| Layer | DB | Reason |
|---|---|---|
| `scripts/mcp_servers/mdq/` | `rag.sqlite` | Cross-DB dependency |
| `scripts/mcp_servers/rag_pipeline/` | `mdq.sqlite` | Cross-DB dependency |
| Agent Layer (Normal) | `mdq.sqlite` or `rag.sqlite` | Must use MCP tools instead of direct DB access |

#### Handling False Positives

An exception is a record in `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` in the Exception Record Fields shape (section `Exception Record Fields` of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`): the rule it covers, the scanned module it names, the reason the finding is not fixed now, the owner who accepted it, and the expiration date. A record that is incomplete, expired, or names a module that no longer exists fails the check, and the failure message names the rule, the module, the owner, and the expiry. A new exception still requires a design review comment in a PR, and the module it names must be inside the scanned layers; documenting it in the Allowed Access Paths table above is not enough by itself. The two `shared` modules that create connections are records rather than violations: `scripts/shared/schema_fingerprint.py` opens only in-memory databases and the connections its callers pass, and `scripts/shared/mcp_dedup.py` connects only to its own store file (the `[dedup] db_path` contract, `dedup_db_dir()/mcp_dedup.sqlite`); neither reaches an MDQ or RAG store.

---

### mdq-mcp `allowed_dirs` Authorization (fail-closed)

Separately from the DB boundaries with other servers, mdq-mcp has a fail-closed allowlist based on file paths. The `allowed_dirs` in `config/mdq_mcp_server.toml` (default `[]`) restricts target directories for reading, and `authorize_path()` (`scripts/mcp_servers/mdq/auth.py`) performs the actual authorization.

- If `allowed_dirs` is empty, `authorize_path()` always returns `False`, denying all path access (`tests/mcp_servers/mdq/test_mdq_path_jail.py::test_empty_allowlist_denies_all`).
- Before evaluation, both the target path and the allowed root are normalized using `Path.resolve()` to prevent directory traversal via `../` or escaping the allowlist via symbolic links (`tests/mcp_servers/mdq/test_mdq_path_jail.py::test_dotdot_traversal_denied`, `test_symlink_escape_denied`).
- Authorization is applied to every tool: `MdqService.outline()` (`outline` tool), path validation functions (used by `index_paths`/`refresh_index` tools), `search_docs`, `get_chunk`, and `grep_docs` (these three re-check authorization upon reading, see below), and `stats` (root-scoped counts, see below). Violations raise `MdqAuthorizationError`, which `/v1/call_tool` in `scripts/mcp_servers/mdq/mdq_server.py` answers as HTTP 200 with `is_error=true` and the stable code `authorization_error` (the MCP tool-error contract) (`tests/mcp_servers/mdq/test_mdq_path_jail.py::test_denied_path_raises`).
- For `search_docs`, `get_chunk`, and `grep_docs`, the `source_path` of indexed chunks is re-checked against current `allowed_dirs` using `authorize_path()` before returning results. `search_docs` and `grep_docs` (when `paths` is not specified) silently exclude unauthorized lines and do not count them in totals (fail-closed, ensuring existence of unauthorized results is not leaked). `get_chunk` and `grep_docs` (when `paths` is explicitly specified) reject the entire call with `MdqAuthorizationError` if unauthorized targets are included. Proven by `tests/mcp_servers/mdq/test_mdq_read_authorization.py` (`test_narrowed_allowed_dirs_hides_indexed_content`, `test_deny_all_returns_no_matches_not_unfiltered_scan`, `test_explicit_unauthorized_path_rejected`).
- `stats` does not call `authorize_path()`, but it is scoped to the authorized roots: `MdqService.stats()` counts only documents and chunks whose stored `source_path` lies under a configured root, and with an empty `allowed_dirs` it raises `MdqAuthorizationError` before any query instead of returning database-wide counts. A caller therefore learns neither the existence nor the number of unauthorized documents through `stats`, and "no access" stays distinguishable from "nothing indexed" (see `mcp_04_04_mdq.md`). Proven by `tests/mcp_servers/mdq/test_mdq_read_authorization.py::TestStatsReadTimeAuthorization`.

#### HTTP Bearer Authentication Precedes `allowed_dirs` Authorization

mdq-mcp verifies the Bearer token on every endpoint (`/health`, `/v1/tools`, `/v1/call_tool`) through the common `attach_auth_middleware()`; the token is `MCP_MDQ_AUTH_TOKEN` (the general token rules: [mcp_05_02](./mcp_05_02_auth-profiles-and-sandboxing.md#authentication-auth_token)).

Request order: loopback-only network boundary, then Bearer authentication, then `allowed_dirs` path authorization, then input and resource-limit validation, then the MDQ operation.

- A missing, malformed, or non-matching `Authorization` header is rejected with HTTP 401 before any path decision is made, so an unauthenticated caller learns nothing about path existence, authorization state, or MDQ data.
- Authentication does not replace path authorization, and path authorization does not replace authentication. An authentication or authorization failure is a Safety/Integrity failure; it never triggers a fallback, an unauthenticated retry, or partial operation (ADR-004, ADR-007).
- The token is never written to logs, error responses, or health responses.


---

### Implementation Notes

- **Serialization:** `index_paths` and `refresh_index` acquire `MdqService._index_lock` (an `asyncio.Lock`) before execution to prevent concurrent index operations, independent of any config value. This is separate from `requires_serial: True` (a global barrier for simultaneous tool calls within an agent turn); the two mechanisms are complementary. Verified by `tests/mcp_servers/mdq/test_mdq_index_serialization.py`.
- **Config gate:** `enable_grep` is enforced in `grep_docs()` (raises `MdqValidationError` when false); there is no equivalent gate for `refresh_index()`.
- Search mode (`bm25` only), the tool surface, and chunk metadata are specified in [mcp_04_04_mdq.md](mcp_04_04_mdq.md).

## Keywords

- mcp
- security
- safety-model
- mdq-rag-boundary-enforcement
- fail-closed
- security-audit
- mdq-allowed-dirs
- authorize-path
- mdq-authorization-error

## Goal
- State the shared configuration boundary as one rule, make shared validation and logging errors safe by construction instead of by value echo, state what a live-config rollback actually restores, and keep removed-key rejection while dropping migration-only wording and archived issue names from messages.

## Priority
High

## Scope
- **In-Scope**: the shared-layer boundary statements for file authorization and path-resolution modes; the secret-safe error contract for `scripts/shared/config_utils.py`, `scripts/shared/config_field_types.py` and `scripts/shared/logger.py` including the structured `exc` field; the rollback-scope statement of `scripts/shared/config_undo.py`; message wording in `scripts/shared/config_validator.py`; the test updates and new tests named below; the owned shared documentation page.
- **Out-of-Scope**: approved ADRs and the EventBus configuration policy; routing, health, dedup and LLM streaming work; the audit-emission migration example in `scripts/shared/logger.py`; the audit store design; hand-editing aggregate or generated documents; new configuration keys; removing the repository-root development fallback.
- **Dependencies**: none for this Plan. The three consolidated sibling issues and the final documentation-cleanup issue follow this boundary.
  - **Depends on**: `issues/20261204-102137_shared002_runtime-routing-authority.md` | phase all | sibling issue that consumes the settled configuration boundary and safe error text; this Plan runs first in the consolidated execution order.
  - **Depends on**: `issues/20261204-102137_shared003_concurrency-health-error-contract.md` | phase all | sibling issue that follows this configuration boundary.
  - **Depends on**: `issues/20261204-102137_shared004_dedup-safety-api-removal.md` | phase all | sibling issue that follows this configuration boundary.
  - **Depends on**: `issues/20261204-102137_shared006_shared-docs-cleanup.md` | phase all | cleanup issue that follows all consolidated issues.

## Background
Configuration ownership, path precedence and the exceptions to them are spread across code comments, so a reader cannot tell a supported deployment mode from a compatibility leftover. Validation messages in the shared layer echo the supplied value, and the logging redaction filter covers only the formatted message, so exception text can carry a value into the log. Snapshot and undo records can be read as promising atomic rollback beyond the services that actually participate. Removed-key rejection is a current safety rule, but its messages cite archived issue file names.

## Problem
A process can be shown to read a file it is not authorized to read only by reading three modules. Value-bearing messages break the confidentiality boundary the shared layer intends. The redaction wording in the owned documentation claims universal coverage that the code does not provide. Rollback scope is not stated per participant, so restart-required fields are invisible. Removed-key messages carry history that has no operational value.

## Reason for Change
The secret-handling gap is a security-sensitive inconsistency, and the isolation and rollback statements are prerequisites for the later shared-layer issues. This is the first issue in the consolidated execution order.

## Implementation Intent
Settle ownership and path authorization first, then the error-message contract, then rollback scope, then removed-key wording. Describe boundaries and rules, not lists of paths, regular expressions or helper methods. Make messages safe by construction: field name, expected type, received type name and a safe category. Keep tool output, application logs and audit events separate. Keep the supported development and compiled deployment modes; remove a compatibility path only with caller evidence. Report any implementation-versus-design conflict separately instead of resolving it silently.

## Requirements
- `REQ-001`: File authorization is stated as one rule: a process may load only the files it was restricted to, and the rule is enforced at runtime by `ConfigLoader.restrict_to()`.
- `REQ-002`: Name authorization and file access use one normalization rule, so the permission check and the path a read resolves cannot diverge.
- `REQ-003`: Path-resolution modes are stated as supported modes in precedence order; a fallback is named compatibility-only only when caller evidence proves it.
- `REQ-004`: The tool catalog read is stated as the approved exception to file authorization: the catalog is data read outside `ConfigLoader`.
- `REQ-005`: The EventBus exception is stated: it does not call `restrict_to()` and loads through `ConfigLoader` with an explicit path.
- `REQ-006`: Shared-layer validation errors carry the field name, the expected type, the received type name and a safe category, and never the supplied value.
- `REQ-007`: `scripts/shared/config_utils.py` follows `REQ-006` without changing its message grammar beyond removing the value.
- `REQ-008`: `scripts/shared/logger.py` validates its own arguments without echoing the supplied value.
- `REQ-009`: Redaction coverage is by construction, not by filter ordering: formatted exception text reaches the log through the same redaction step as the message, and the documentation states what is covered and what is not.
- `REQ-010`: Rollback scope is stated per participant: what a snapshot restores, what no participant captures and therefore needs a restart, and the degraded behavior the coordinator reports.
- `REQ-011`: Removed keys stay rejected; messages carry no archived issue names and no migration-only wording.
- `REQ-012`: Assertions that pinned value-bearing messages are updated, not deleted, and new tests cover the untested paths named in `Tests`.
- `REQ-013`: The owned documentation page carries boundary rules and no mechanical lists, no history, and no universal redaction claim.
- `REQ-014`: Conflicts with approved ADRs are reported, not edited, and no generated block is hand-edited.

## Implementation Target Files
**Freeze status**: Frozen (issue-to-plan Step 8 Implementation Target Files Validation passed at `uv run python tools/finalize_plan.py --stage pre-freeze`; every row `Verified`, 20261210).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/runtime_paths.py` | modify | State the resolution modes as supported modes rather than a "Legacy" comment, and resolve the resolver-argument inconsistency reported in `Design` | `REQ-003`, `REQ-014`; AC-03, AC-10 | `scripts/shared/runtime_paths.py:34-35`, `scripts/shared/runtime_paths.py:68-84`, `scripts/shared/runtime_paths.py:125-144`; `deploy/start_agent.sh:312`; `deploy/init_db.sh:155` | `tests/shared/test_runtime_paths.py` | Verified |
| `scripts/shared/config_loader.py` | modify | One normalization rule shared by the permission check and path resolution, so the two cannot diverge | `REQ-001`, `REQ-002`, `REQ-005`; AC-01, AC-02 | `scripts/shared/config_loader.py:116-127`, `scripts/shared/config_loader.py:128-137`, `scripts/shared/config_loader.py:161-164` | `tests/shared/test_config_loader.py` | Verified |
| `scripts/shared/tool_catalog.py` | modify | State the approved exception in the module docstring as a boundary rule: catalog read as data outside `ConfigLoader` | `REQ-004`; AC-04 | `scripts/shared/tool_catalog.py:1-13`, `scripts/shared/tool_catalog.py:24-40`; `docs/10_adr/adr_02_01_002_platform-config-isolation.md:62`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md:186`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md:261` | `tests/shared/test_tool_catalog.py` | Verified |
| `scripts/shared/config_field_types.py` | modify | Record the module as the shared-layer message-shape contract that the other shared validators align to; no message change (already value-free) | `REQ-006`; AC-05 | `scripts/shared/config_field_types.py:56-70`, `scripts/shared/config_field_types.py:78`, `scripts/shared/config_field_types.py:278`, `scripts/shared/config_field_types.py:298` | `tests/shared/test_config_field_types.py` | Verified |
| `scripts/shared/config_utils.py` | modify | Remove the supplied value from the four validation message paths | `REQ-006`, `REQ-007`; AC-05 | `scripts/shared/config_utils.py:52`, `scripts/shared/config_utils.py:77`, `scripts/shared/config_utils.py:80`, `scripts/shared/config_utils.py:97`, `scripts/shared/config_utils.py:144`, `scripts/shared/config_utils.py:147`, `scripts/shared/config_utils.py:151`, `scripts/shared/config_utils.py:154` | `tests/shared/test_config_utils.py` | Verified |
| `scripts/shared/logger.py` | modify | Apply the redaction step to formatted exception text by construction, and remove the value from `_require_str` | `REQ-008`, `REQ-009`; AC-06 | `scripts/shared/logger.py:69-80`, `scripts/shared/logger.py:83-86`, `scripts/shared/logger.py:116-136`, `scripts/shared/logger.py:173-174`; `tests/shared/test_logger.py:72`, `tests/shared/test_logger.py:261` | `tests/shared/test_logger.py` | Verified |
| `scripts/shared/config_undo.py` | modify | State the rollback scope: captured state per participant, what no participant captures, and the degraded report | `REQ-010`; AC-07 | `scripts/shared/config_undo.py:25-56`; `scripts/shared/llm_hot_config.py:29`, `scripts/shared/llm_hot_config.py:44`; `scripts/shared/runtime_tool_registry.py:305`, `scripts/shared/runtime_tool_registry.py:316` | `tests/shared/test_config_undo.py` | Verified |
| `scripts/shared/config_validator.py` | modify | Drop the archived issue-file citations and migration-only wording; keep the rejection rule | `REQ-011`; AC-08 | `scripts/shared/config_validator.py:120-124`, `scripts/shared/config_validator.py:142-146` | `tests/shared/test_config_validator.py` | Verified |
| `tests/shared/test_runtime_paths.py` | modify | Add tests for each supported resolution mode and for the resolver-argument contract | `REQ-012`; AC-03 | `tests/shared/test_runtime_paths.py:121-147` | `tests/shared/test_runtime_paths.py` | Verified |
| `tests/shared/test_config_loader.py` | modify | Add the unexpected-path and single-normalization-rule cases; keep the existing basename pins | `REQ-012`; AC-02 | `tests/shared/test_config_loader.py:141`, `tests/shared/test_config_loader.py:153` | `tests/shared/test_config_loader.py` | Verified |
| `tests/shared/test_tool_catalog.py` | create | No test covers the catalog read path today; the boundary is asserted only by the ADR | `REQ-012`; AC-04 | `docs/10_adr/adr_02_01_002_platform-config-isolation.md:261` ("No test pins the single-r…"); `tests/agent/test_mcp_health_posture.py:744`, `tests/agent/services/test_mcp_tool_discovery.py:2549` (the reader is patched at each call site; no test calls `scripts/shared/tool_catalog.py`) | `tests/shared/test_tool_catalog.py` | Verified |
| `tests/shared/test_config_utils.py` | modify | Update the assertions that pin value-bearing messages to the value-free grammar | `REQ-012`; AC-05 | `tests/shared/test_config_utils.py:50`, `tests/shared/test_config_utils.py:54`, `tests/shared/test_config_utils.py:61`, `tests/shared/test_config_utils.py:65`, `tests/shared/test_config_utils.py:69`, `tests/shared/test_config_utils.py:89`, `tests/shared/test_config_utils.py:95`, `tests/shared/test_config_utils.py:101`, `tests/shared/test_config_utils.py:114`, `tests/shared/test_config_utils.py:122` | `tests/shared/test_config_utils.py` | Verified |
| `tests/shared/test_logger.py` | modify | Add redaction tests for exception text (registered and unregistered values), nested JSON and the validation error path | `REQ-012`; AC-06 | `tests/shared/test_logger.py:72`, `tests/shared/test_logger.py:261` | `tests/shared/test_logger.py` | Verified |
| `tests/shared/test_config_undo.py` | create | No test covers the undo records today; the reporting text must stay value-free | `REQ-012`; AC-07 | `scripts/shared/config_undo.py:14-15`, `scripts/shared/config_undo.py:41-56` | `tests/shared/test_config_undo.py` | Verified |
| `tests/shared/test_config_validator.py` | modify | Assert the message shape: key names present, no archived path, no value; keep the rejection regression | `REQ-012`; AC-08 | `tests/shared/test_config_validator.py:43`, `tests/shared/test_config_validator.py:60`, `tests/shared/test_config_validator.py:71` | `tests/shared/test_config_validator.py` | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | modify | Replace the universal redaction claim with the covered/not-covered statement, add the ownership and path-mode boundary, the error contract, the rollback scope and the current removed-key rule; remove history | `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-009`, `REQ-010`, `REQ-011`, `REQ-013`; AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:63`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:65-69` | N/A: documentation row; validated by the documentation gates in `Validation plan` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Approved file-ownership rule and its exceptions; read, never edited | `REQ-001`, `REQ-004`, `REQ-014` |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Failure classification authority for config errors | `REQ-006`, `REQ-014` |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Records the EventBus exception to `restrict_to()` | `REQ-005` |
| `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` | Names the restart-required and startup-only fields and the degraded stage | `REQ-010` |
| `config/agent.toml` | Section shape the removed-key rule applies to | `REQ-011` |
| `config/tool_catalog.toml` | Catalog data read outside `ConfigLoader` | `REQ-004` |
| `scripts/agent/production_config_validator.py` | The general unknown-key rule that exists only for the production agent section | `REQ-011`, `UNK-03` |
| `scripts/agent/services/config_reload_transaction.py` | Owns commit, reverse-order rollback and the degraded stage | `REQ-010` |
| `scripts/agent/history.py` | Agent-layer snapshot and restore participant | `REQ-010` |
| `scripts/agent/services/config_service_sync.py` | Agent-layer apply function that builds undo records | `REQ-010` |
| `scripts/agent/services/config_reload.py` | Agent-layer apply function that builds undo records | `REQ-010` |
| `scripts/agent/services/config_section_reload.py` | Agent-layer apply function that builds undo records | `REQ-010` |
| `scripts/shared/llm_hot_config.py` | Shared-layer participant; its captured attributes define what a restore reattaches | `REQ-010` |
| `scripts/shared/runtime_tool_registry.py` | Shared-layer participant; `tokenize_url` is not carried by its snapshot | `REQ-010` |
| `scripts/mcp_servers/server.py` | Entry point that calls `restrict_to()` at startup | `REQ-001` |
| `scripts/mcp_launcher.py` | Entry point that calls `restrict_to()` at startup | `REQ-001` |
| `scripts/eventbus/config.py` | The documented exception: loads through `ConfigLoader` without `restrict_to()` | `REQ-005` |
| `scripts/mcp_config.py` | Registers resolved secrets, which defines the registered-value scope | `REQ-009` |
| `scripts/rag/config_resolution.py` | Shows that default filtering drops unknown keys before validation, so a general rule cannot replace the removed-key checks | `REQ-011`, `UNK-03` |
| `tests/agent/test_removed_config_keys_rejected.py` | Pins rejection, not wording; must keep passing | `REQ-011` |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py` | Pins rejection, not wording; must keep passing | `REQ-011` |
| `tests/rag/test_config_resolution.py` | Pins rejection, not wording; must keep passing | `REQ-011` |
| `tests/agent/services/test_config_reload_transaction.py` | Covers partial apply, rollback failure and the degraded stage | `REQ-010` |
| `tests/shared/test_config_field_types.py` | Pins type-only messages that must survive the message-shape change | `REQ-006`, `REQ-012` |
| `tests/shared/test_mcp_config.py` | Pins type-only message text; must keep passing | `REQ-006`, `REQ-012` |
| `tests/agent/test_config_builders.py` | Pins type-only message text; must keep passing | `REQ-006`, `REQ-012` |
| `deploy/start_agent.sh` | The production deployment sets `LLMAGENT_CONFIG_DIR`; caller evidence for the path precedence | `REQ-003` |
| `deploy/init_db.sh` | Non-compiled deployment path that resolves the config directory through the resolver | `REQ-003` |
| `deploy/deploy.sh` | Establishes the `deploy.sh Impact` value for every target row | `REQ-003` |
| `rules/toolchain.md` | Validation sequence and the `diff-cover` baseline | `REQ-012` |
| `rules/skill-runtime.md` | Change-impact table schema and Output language for the documentation row | `REQ-013` |

## Acceptance Criteria
- AC-01 (`REQ-001`, `REQ-005`): every supported entry point is listed by its authorization rule, the EventBus exception is stated as an exception rather than an omission, and a test shows a restricted process refused for a file outside its set.
- AC-02 (`REQ-002`): authorization and file access share one normalization rule, and a test with a directory component in the supplied name shows both paths normalizing identically.
- AC-03 (`REQ-003`): the precedence order is stated in the module and the documentation, and a test covers each supported mode; no fallback is removed.
- AC-04 (`REQ-004`): the catalog read boundary is stated in the module and covered by the new test.
- AC-05 (`REQ-006`, `REQ-007`): no tested shared validation path emits a supplied value; the updated assertions still fail when a message would carry one.
- AC-06 (`REQ-008`, `REQ-009`): a registered and an unregistered value in exception text reach the log redacted, and the documentation states the covered scope.
- AC-07 (`REQ-010`): the rollback scope, the restart-required fields and the degraded behavior are stated and the existing partial-apply and rollback-failure tests still pass.
- AC-08 (`REQ-011`): every previously rejected removed key is still rejected and no message contains an archived issue name.
- AC-09 (`REQ-013`): the owned documentation page carries no universal redaction claim and no mechanical list.
- AC-10 (`REQ-014`): the documentation gates and the import-layer check pass, and any ADR conflict is reported separately.
- AC-11 (`REQ-012`): the updated and new test modules pass, and every assertion that previously pinned a value-bearing message still asserts the same contract without the value.

## Tests
- `REQ-002`, `REQ-003`: `tests/shared/test_config_loader.py` and `tests/shared/test_runtime_paths.py` — restricted name with a directory component, unexpected path, each resolution mode, resolver-argument precedence.
- `REQ-004`: `tests/shared/test_tool_catalog.py` (new) — the catalog is read through the single reader, no `ConfigPermissionError` applies to it, and a restricted process can still read it as data.
- `REQ-006`, `REQ-007`: `tests/shared/test_config_utils.py` — every message path asserted without a value; the assertions are rewritten, not deleted.
- `REQ-008`, `REQ-009`: `tests/shared/test_logger.py` — registered and unregistered secrets in `exc`, nested JSON payloads, plain and structured formatters, and the argument-validation error path.
- `REQ-010`, `REQ-011`: `tests/shared/test_config_undo.py` (new) — the records name the service and field paths only; `tests/agent/services/test_config_reload_transaction.py` — partial apply and rollback failure.
- `REQ-011`: `tests/shared/test_config_validator.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py`, `tests/rag/test_config_resolution.py` — old keys stay rejected, no unsupported key is silently accepted.
- Full-suite run before finishing, per `rules/toolchain.md`; the consumer scan was run through `testmon` and its candidates are recorded in `Design`, so the targeted set alone is not sufficient.

## Documentation Impact
Target doc named through `docs/00_index.md` "Document References by Task" → Shared infra spec row: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` is the shared-layer page the issue owns. Driven by `REQ-013`: boundary rules for file ownership and path modes, the secret-safe error contract, rollback scope and restart-required behavior, the current removed-key rule, and the corrected redaction coverage statement. No history, no REQ-style identifiers, no implementation-location mapping, signature tables, field tables or port numbers (`skills/DESIGN.md` Docs content policy). `Needs confirmation` items stay registered per the governance rules. The aggregate and generated documents are not edited here.

## Assumptions
- No external consumer parses the shared validation messages; only the test assertions that pin them are affected.
- A configuration file name is a caller-supplied identifier, not a configuration value, so `config_loader` name messages keep the name; `REQ-006` applies to supplied values, not to the caller's own argument name.
- Message grammar per module is preserved; only the value suffix is removed, so existing type-only pins in `tests/shared/test_config_field_types.py`, `tests/shared/test_mcp_config.py` and `tests/agent/test_config_builders.py` keep passing.
- The `scripts/shared/logger.py` row of the already-finished audit-emission plan (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md`, line 13, structured-log docstring example) is a compatible overlap: this Plan changes the formatter and filter, not that example. The file is re-read before editing.
- `plans/done/20261206-193117_ragrem001_rag-runtime-tool-contracts.md` lists `scripts/shared/config_utils.py` and `scripts/shared/config_validator.py` in its target files and is finished, so the one-owner rule holds; `check_plan_target_overlaps.py` reports no active overlap.
- Module size: the largest target is `scripts/shared/config_field_types.py` at 11384 B, under the 32768 B gate, so no split row is needed.
- Tool inventory, skill size ceilings and pinned counts are unchanged; `uv run python tools/generate_reference_table.py --check` reports no drift, so no generated block is hand-edited.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a logger-level or handler-level filter already redacts exception text before the `exc` field is written | None remains: no handler-level filter exists in `scripts/`; only `scripts/shared/logger.py:66` and `scripts/shared/logger.py:174` add filters, both at logger level, and both formatters emit `formatException()` text unredacted (`scripts/shared/logger.py:133-134`) | Resolved by evidence. Recommended option: make coverage construction-based — one shared redaction helper used by the filter and by both formatters (`REQ-009`) | False |
| UNK-02 | Which deployments rely on the repository-root `config/` fallback and which set `LLMAGENT_CONFIG_DIR` | Only the two recorded deployments are observable: `deploy/start_agent.sh:312` exports `LLMAGENT_CONFIG_DIR`, `deploy/init_db.sh:155` resolves without it; any third deployment is not in the repository | Recommended option: keep the repository-root branch as the supported `uv run` development mode (the issue's constraint forbids calling it obsolete without caller evidence) and state it as a mode, not as "Legacy" | False |
| UNK-03 | Whether the RAG section validated by `RagConfigValidator` is covered by an equivalent general unknown-key rule | No general rule for the RAG section exists in `scripts/shared/config_validator.py`; `scripts/rag/config_resolution.py:222-228` shows default filtering drops unknown keys before validation, so a general rule would have to run on the raw layered dict | Recommended option: keep the removed-key lists (the safety rule cannot be deleted without a proven equivalent), and hand off a RAG-declared key set to the RAG owner; do not replace the lists here | False |
| UNK-04 | Which fields are outside every rollback participant and which undo helpers have no caller | Field list outside every participant is documented in `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:45-46` and `:96`; `vulture --min-confidence 80` finds no unused helper in the undo modules, and the 60% hits are dataclass attributes read across modules, which is not evidence of absence | Recommended option: state the scope in `scripts/shared/config_undo.py` and the owned doc; remove nothing. Confirm `tokenize_url` and the MCP server definitions stay restart-required | False |
| UNK-05 | `resolve_sudachi_dict_path()` declares a `dict_path` argument its documented precedence does not honor (`scripts/shared/runtime_paths.py:125-144`; `vulture` reports it unused at 100% confidence, `scripts/shared/runtime_paths.py:126`) | No caller passes the argument (`scripts/rag/repository.py:46`, `scripts/rag/ingestion/chunk_splitter.py:215`, `tests/shared/test_runtime_paths.py:121-147`); no test pins it | Reported as an implementation-versus-design conflict per `REQ-014`. Recommended option: honor the argument as the first precedence step, consistent with the sibling resolvers, rather than narrowing a public signature without owner decision | False |
| UNK-06 | Whether the redaction change alters diagnostic value for legitimate exception text | Coverage by construction replaces only registered values and Bearer-pattern matches, so non-secret exception text is unchanged; no production log sample is available to confirm the volume | Confirm with the new tests in `tests/shared/test_logger.py` that non-secret exception text passes unchanged | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/runtime_paths.py` | Modify | 16 importers, 3 test files; the resolver is shared by every process including the deploy scripts, so a precedence change reaches all processes | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/config_loader.py` | Modify | 53 importers, 26 test files; message text only, permission behavior unchanged | 0 | High (97% single author) | not applicable (rsynced) |
| `scripts/shared/tool_catalog.py` | Modify | 4 importers, 0 test files today; docstring only | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/config_field_types.py` | Modify | 22 importers, 8 test files; docstring only, no message change | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/config_utils.py` | Modify | 17 importers; per-function test blast radius: `get_typed` 2 test files, `get_str` 1, `get_non_negative_number` 1, `get_strict_bool` 1; only `tests/shared/test_config_utils.py` pins value-bearing text | 5 | High (90% single author) | not applicable (rsynced) |
| `scripts/shared/logger.py` | Modify | 51 importers, 11 test files; the formatter change affects every structured and plain log path, including the audit-emission overlap row owned by another plan | 1 | High (89% single author) | not applicable (rsynced) |
| `scripts/shared/config_undo.py` | Modify | 9 importers, 2 test files; docstring only, no helper removed | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/config_validator.py` | Modify | 8 importers, 5 test files; existing pins cite key names only and survive the wording change | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_runtime_paths.py` | Modify | test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_loader.py` | Modify | test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_catalog.py` | Create | new test module; no existing consumer | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/shared/test_config_utils.py` | Modify | 14 pinned assertions rewritten | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_logger.py` | Modify | 2 existing tests extended, new exception-redaction cases added | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_undo.py` | Create | new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/shared/test_config_validator.py` | Modify | 3 existing pins extended to the message shape | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | 79-line shared page; read by `check_docs_structure.py` cross-links and by the ADR-002 consistency check | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- **Boundary rules, not lists.** The shared layer states: one process owns one configuration file; a name is authorized by the same normalization that resolves the file; the catalog is data read outside the authorization boundary; EventBus is the recorded exception to the enforcement mechanism. No path list, regular expression or helper-name inventory is written into the documentation.
- **Message-shape contract (D1).** `scripts/shared/config_field_types.py` is the reference: field name, expected type, received type name, safe category, never the value. `scripts/shared/config_utils.py` and `scripts/shared/logger.py` adopt the same shape while keeping their existing grammar, so only the value suffix disappears and type-only pins in other test modules keep passing. Safe categories stay: type name, `non-finite`, `negative`, `non-empty`. Environment-reference errors name the variable, not its resolved value.
- **Redaction by construction (D2).** Evidence: filters exist only at logger level (`scripts/shared/logger.py:66`, `scripts/shared/logger.py:174`), so no handler-level ordering can cover the exception path, and both formatters emit `formatException()` output directly (`scripts/shared/logger.py:133-134`). Decision: one module-level redaction helper used by the filter for the message and by both formatters for formatted exception text. The filter keeps mutating `record.msg`; the formatter path does not mutate the record, so handler and formatter order no longer determine coverage.
- **Path modes as supported modes (D3).** Precedence stays explicit argument, environment, compiled-adjacent, repository-root. Production evidence: `deploy/start_agent.sh:312` sets the environment variable; `deploy/init_db.sh:155` runs without it. The repository-root branch is the supported development mode, so the wording "Legacy" is replaced by a mode statement; nothing is removed.
- **Rollback scope (D4).** A snapshot restores only the attributes its participant captured. Shared participants capture the live service state they replace (`scripts/shared/llm_hot_config.py:29-44`, `scripts/shared/runtime_tool_registry.py:305-318`). Fields outside every participant — startup-only fields and MCP server definitions — need a process restart; the coordinator's `degraded` stage reports a failed rollback. No helper is removed: `vulture --min-confidence 80` finds no unused helper in the undo modules.
- **Removed-key rule (D5).** The rejection is a current safety rule, not a migration aid. The archived `issues/done/` citations and the migration-only wording are removed from `scripts/shared/config_validator.py`; the message keeps the key names and the refusal. The general unknown-key rule that exists for the production agent section is not extended to the RAG section here, because default filtering drops unknown keys before the RAG validator runs (`scripts/rag/config_resolution.py:222-228`).
- **Reported conflict (D6).** `scripts/shared/runtime_paths.py:125-144` declares an argument the documented precedence does not honor; no caller or test uses it. Reported per `REQ-014`; the recommended option is to honor the argument, and removal is not taken without an owner decision.
- **Consumer-scan candidates.** `tools/scan_change_consumers.py` (testmon used, `.testmondata` 0.7 days old) recorded candidates for the message-shape change: the only test files that read the affected message text are `tests/shared/test_config_utils.py` and `tests/shared/test_config_validator.py`; the ADR-cited candidates (`tests/agent/test_security_audit_config_isolation.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/shared/test_mcp_config.py`) pin behavior, not message text, and are `not affected: message text is not asserted`. `tests/shared/test_tool_catalog.py` is added because the scan found no direct consumer of the catalog read path in tests.
- **Step 3a citation correction (20261210).** The `tests/agent/test_config_builders.py:589` citation for the catalog-read gap was stale: that file contains no tool-catalog reference. The supported evidence is the call-site patching in `tests/agent/test_mcp_health_posture.py:744` and `tests/agent/services/test_mcp_tool_discovery.py:2549`, which confirms the gap rather than contradicting it. Every other cited `path:LINE` in this Plan resolves unchanged at the current source; `tests/agent/test_config_builders.py` is the only cited file that changed since the recorded `Evidence revision`, and its change does not touch the catalog read path. The value-bearing pins in `tests/shared/test_config_utils.py` are the ten cited lines plus `:106` and `:110` (`non-finite value: inf` and `-inf`) and `:126` (`got float: 1.5`); the row evidence lists a sample, and `REQ-012` requires rewriting the complete set.
- **Predictable fallout.** Module-size gate: all targets pass, no split. Skill size ceilings: N/A, no instruction file gains text. Tool inventory: unchanged. Pinned counts: none changed beyond the message assertions listed in `Tests`. Generated blocks: `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD, and the target documentation page has no generated block.
- **Validation baseline at HEAD.** `uv run lint-imports` = 10 contracts kept, including `shared-is-leaf`; `radon` grades every target file A; `vulture scripts/ --min-confidence 80` reports only unused variables, with one target-file hit recorded in `UNK-05`; `bandit -r scripts/ -c pyproject.toml` reports 44 low and 4 medium, and all 4 medium are `B608` in `scripts/db/episodic_retention.py`, owned by `plans/20261210-091835_ci001_bandit-sql-gate-failure.md` (referenced, not edited here); `diff-cover` reports "No lines with coverage information in this diff" at HEAD, so the coverage baseline is the per-file line rate in `coverage.xml`: `scripts/shared/runtime_paths.py` 0.9434, every other shared target 1.0, overall 0.9663. New tests must keep the shared targets at full line coverage.

## Implementation steps

1. **Phase 1: Path-resolution and file-authorization boundary**
   - [ ] State the supported resolution modes and precedence as boundary rules in `scripts/shared/runtime_paths.py` (REQ-003), replacing the "Legacy" wording with a mode statement; no fallback removed (`UNK-02`)
   - [ ] Resolve the resolver-argument conflict as a reported conflict with the recommended option recorded in `Design` (REQ-014, `UNK-05`)
   - [ ] Make name authorization and path resolution share one normalization rule in `scripts/shared/config_loader.py` (REQ-002)
   - [ ] State the data-read exception boundary in `scripts/shared/tool_catalog.py` (REQ-004)

2. **Phase 2: Secret-safe error contract**
   - [ ] Record the message-shape contract in `scripts/shared/config_field_types.py` as the shared-layer reference (REQ-006)
   - [ ] Remove the supplied value from every message path in `scripts/shared/config_utils.py` (REQ-007)
   - [ ] Apply the redaction step to formatted exception text by construction in `scripts/shared/logger.py` and remove the value from `_require_str` (REQ-008, REQ-009); re-read the file first for the `logger.py` overlap recorded in `Assumptions`

3. **Phase 3: Rollback scope**
   - [ ] State what each participant captures, what no participant captures, and the degraded report in `scripts/shared/config_undo.py` (REQ-010); no helper removed (`UNK-04`)

4. **Phase 4: Removed-key wording**
   - [ ] Remove the archived issue citations and migration-only wording from `scripts/shared/config_validator.py` while keeping the rejection rule (REQ-011); do not replace the lists (`UNK-03`)

5. **Phase 5: Tests**
   - [ ] `tests/shared/test_runtime_paths.py` — supported modes and resolver-argument precedence (REQ-012, AC-03)
   - [ ] `tests/shared/test_config_loader.py` — directory-component and unexpected-path cases (REQ-012, AC-02)
   - [ ] `tests/shared/test_tool_catalog.py` — new: catalog read boundary (REQ-012, AC-04)
   - [ ] `tests/shared/test_config_utils.py` — rewrite the pinned value-bearing assertions, do not delete them (REQ-012, AC-05)
   - [ ] `tests/shared/test_logger.py` — registered and unregistered values in `exc`, nested JSON, plain and structured paths (REQ-012, AC-06)
   - [ ] `tests/shared/test_config_undo.py` — new: value-free reporting text (REQ-012, AC-07)
   - [ ] `tests/shared/test_config_validator.py` — message shape plus the existing rejection regression (REQ-012, AC-08)

6. **Phase 6: Documentation**
   - [ ] Rewrite `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` as boundary rules, error contract, rollback scope and the current removed-key rule; correct the redaction coverage statement and remove history (REQ-013, AC-09)

7. **Phase 7: Deployment and verification**
   - [ ] Deployment check: every target is rsynced by `deploy/deploy.sh`; no `cp` line is added or removed, so no `deploy.sh` change is required (REQ-003, `rules/skill-runtime.md` Change-impact table)
   - [ ] Run the targeted tests, then the full suite, and the documentation gates through `uv run python tools/run_validation_gates.py` with `git add -N` for new files; report the exact commands run and any blocked check (REQ-012, AC-10)
   - [ ] Report any implementation-versus-design conflict separately, including `UNK-05`, and confirm no ADR or generated block was edited (REQ-014)

### Release units
**Unit**: value-free message shape and its assertions | **Phases**: 2, 4, 5 | **Reason**: the message change breaks the test assertions that pin the old value-bearing text until the test phase lands, so the phases validate only together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/runtime_paths.py` | unit | `uv run pytest tests/shared/test_runtime_paths.py` | passes; each mode and the argument contract asserted |
| `scripts/shared/config_loader.py` | unit | `uv run pytest tests/shared/test_config_loader.py` | passes; permission behavior unchanged |
| `scripts/shared/tool_catalog.py` | unit (new) | `uv run pytest tests/shared/test_tool_catalog.py` | passes; read path asserted for the first time |
| `scripts/shared/config_utils.py` | unit | `uv run pytest tests/shared/test_config_utils.py` | passes with rewritten assertions; no message contains a supplied value |
| `scripts/shared/config_field_types.py` | unit | `uv run pytest tests/shared/test_config_field_types.py` | passes unchanged |
| `scripts/shared/logger.py` | unit | `uv run pytest tests/shared/test_logger.py` | passes; `exc` redaction asserted for registered and unregistered values |
| `scripts/shared/config_undo.py` | unit (new) | `uv run pytest tests/shared/test_config_undo.py` | passes; reporting text value-free |
| `scripts/shared/config_validator.py` | unit plus the three consumer test groups | `uv run pytest tests/shared/test_config_validator.py tests/agent/test_removed_config_keys_rejected.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py tests/rag/test_config_resolution.py` | all pass; removed keys still rejected |
| full suite | integration | `uv run pytest` | no regression beyond the rewritten assertions |
| every target | static | `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` | clean; bandit stays at the recorded baseline (44 low, 4 medium outside these files) |
| import layer | architectural | `uv run lint-imports` | 10 contracts kept, `shared-is-leaf` KEPT |
| coverage | gate | `uv run python tools/run_validation_gates.py` and `uv run diff-cover` | documentation gates pass; diff coverage reported for the changed lines |
| test quality | per `rules/toolchain.md` | `uv run python tools/check_docstrings.py` after touching `scripts/` | no new finding |

## Risks
- **Risk**: rewriting message text breaks an external consumer that parses it → **Mitigation**: preserve per-module grammar and change only the value suffix; the recorded assumption states no external consumer, and the consumer scan found only test pins.
- **Risk**: redaction applied to exception text hides useful diagnostic detail → **Mitigation**: coverage replaces only registered values and Bearer-pattern matches; a test asserts that non-secret exception text passes unchanged (`UNK-06`).
- **Risk**: the filter mutates `record.msg`, so a handler that formats independently of the filter still bypasses redaction → **Mitigation**: coverage is applied inside the formatter, not by filter ordering (D2).
- **Risk**: the `scripts/shared/logger.py` row owned by the finished audit-emission plan overlaps this change → **Mitigation**: record the order in `Assumptions`, re-read the file before editing, change only the filter and formatter.
- **Risk**: removing the repository-root fallback would break `uv run` development and the deploy script path → **Mitigation**: retained; only wording changes (`UNK-02`).
- **Risk**: the removed-key lists cannot be replaced by a general rule because the RAG default filter drops unknown keys before validation → **Mitigation**: keep the lists and record the handoff to the RAG owner (`UNK-03`).
- **Risk**: `resolve_sudachi_dict_path()` argument handling is a public-API change with no caller evidence → **Mitigation**: reported as a conflict, not implemented without an owner decision (`UNK-05`).
- **Risk**: the test blast radius was measured through `testmon`, which lists candidates only → **Mitigation**: run the full suite in Phase 7.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: path-resolution and file-authorization boundary | In Progress | — | — |  |
| 2 | Phase 2: secret-safe error contract | In Progress | — | — |  |
| 3 | Phase 3: rollback scope | In Progress | — | — |  |
| 4 | Phase 4: removed-key wording | In Progress | — | — |  |
| 5 | Phase 5: tests | In Progress | — | — |  |
| 6 | Phase 6: documentation | In Progress | — | — |  |
| 7 | Phase 7: deployment and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-001217_01_scripts_shared_runtime_paths.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-001217_02_scripts_shared_config_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-001217_03_scripts_shared_tool_catalog.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-001217_04_scripts_shared_config_field_types.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-001217_05_scripts_shared_config_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-001217_06_scripts_shared_logger.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-001217_07_scripts_shared_config_undo.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-001217_08_scripts_shared_config_validator.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-001217_09_tests_shared_test_runtime_paths.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_10_tests_shared_test_config_loader.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_11_tests_shared_test_tool_catalog.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_12_tests_shared_test_config_utils.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_13_tests_shared_test_logger.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_14_tests_shared_test_config_undo.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_15_tests_shared_test_config_validator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-001217_16_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-143845
- **Evidence revision**: d3edd24f6a88ab121430d4795e09100fa2594b72 — the 40-hex HEAD at which the evidence was verified (`tools/check_evidence_freshness.py record`)
- **Related target files**: `scripts/shared/runtime_paths.py`, `scripts/shared/config_loader.py`, `scripts/shared/tool_catalog.py`, `scripts/shared/config_field_types.py`, `scripts/shared/config_utils.py`, `scripts/shared/logger.py`, `scripts/shared/config_undo.py`, `scripts/shared/config_validator.py`, `tests/shared/test_runtime_paths.py`, `tests/shared/test_config_loader.py`, `tests/shared/test_tool_catalog.py`, `tests/shared/test_config_utils.py`, `tests/shared/test_logger.py`, `tests/shared/test_config_undo.py`, `tests/shared/test_config_validator.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Requirement Traceability
Canonical column format: see `templates/requirement-traceability.md`.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue `SHARED-H06`; `scripts/shared/runtime_paths.py:68-84` | `scripts/shared/runtime_paths.py` | 1 | AC-03, AC-10 | `tests/shared/test_runtime_paths.py` | Confirmed by repository evidence |
| REQ-014 | Issue `Required Changes`; reported conflict in `UNK-05` | `scripts/shared/runtime_paths.py` | 1 | AC-03, AC-10 | `tests/shared/test_runtime_paths.py` | Explicit in issue |
| REQ-001 | Issue `SHARED-H06`; `docs/10_adr/adr_02_01_002_platform-config-isolation.md:62` | `scripts/shared/config_loader.py` | 1 | AC-01, AC-02 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-002 | Issue `SHARED-H06`; `scripts/shared/config_loader.py:120`, `scripts/shared/config_loader.py:164` | `scripts/shared/config_loader.py` | 1 | AC-01, AC-02 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-005 | Issue `SHARED-H06`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md:52` | `scripts/shared/config_loader.py` | 1 | AC-01, AC-02 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-004 | Issue `SHARED-H06`; `scripts/shared/tool_catalog.py:24-40` | `scripts/shared/tool_catalog.py` | 1 | AC-04 | `tests/shared/test_tool_catalog.py` | Confirmed by repository evidence |
| REQ-006 | Issue `SHARED-H01`; `scripts/shared/config_field_types.py:78` | `scripts/shared/config_field_types.py` | 2 | AC-05 | `tests/shared/test_config_field_types.py` | Confirmed by repository evidence |
| REQ-006 | Issue `SHARED-H01`; `scripts/shared/config_field_types.py:78` | `scripts/shared/config_utils.py` | 2 | AC-05 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-007 | Issue `SHARED-H01`; `tests/shared/test_config_utils.py:50` | `scripts/shared/config_utils.py` | 2 | AC-05 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-008 | Issue `SHARED-H01`; `scripts/shared/logger.py:83-86` | `scripts/shared/logger.py` | 2 | AC-06 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-009 | Issue `SHARED-H01`; `scripts/shared/logger.py:133-134` (no handler-level filter in `scripts/`) | `scripts/shared/logger.py` | 2 | AC-06 | `tests/shared/test_logger.py` | Derived from confirmed evidence |
| REQ-010 | Issue `SHARED-M02`; `scripts/shared/config_undo.py:25-56` | `scripts/shared/config_undo.py` | 3 | AC-07 | `tests/shared/test_config_undo.py` | Derived from confirmed evidence |
| REQ-011 | Issue `SHARED-M03`; `scripts/shared/config_validator.py:120-124` | `scripts/shared/config_validator.py` | 4 | AC-08 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_runtime_paths.py` | 5 | AC-03 | `tests/shared/test_runtime_paths.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_config_loader.py` | 5 | AC-02 | `tests/shared/test_config_loader.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_tool_catalog.py` | 5 | AC-04 | `tests/shared/test_tool_catalog.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_config_utils.py` | 5 | AC-05 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_logger.py` | 5 | AC-06 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_config_undo.py` | 5 | AC-07 | `tests/shared/test_config_undo.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `tests/shared/test_config_utils.py:50` and `tests/shared/test_config_field_types.py:358` | `tests/shared/test_config_validator.py` | 5 | AC-08 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-001 | Issue `SHARED-H06`; `docs/10_adr/adr_02_01_002_platform-config-isolation.md:62` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-003 | Issue `SHARED-H06`; `scripts/shared/runtime_paths.py:68-84` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-004 | Issue `SHARED-H06`; `scripts/shared/tool_catalog.py:24-40` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-005 | Issue `SHARED-H06`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md:52` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-006 | Issue `SHARED-H01`; `scripts/shared/config_field_types.py:78` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-009 | Issue `SHARED-H01`; `scripts/shared/logger.py:133-134` (no handler-level filter in `scripts/`) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Derived from confirmed evidence |
| REQ-010 | Issue `SHARED-M02`; `scripts/shared/config_undo.py:25-56` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Derived from confirmed evidence |
| REQ-011 | Issue `SHARED-M03`; `scripts/shared/config_validator.py:120-124` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-013 | Issue `Documentation Impact`; `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:63` | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 6 | AC-01, AC-03, AC-04, AC-06, AC-07, AC-08, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-001217 -->

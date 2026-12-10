# Configuration isolation, secret-safe validation errors and rollback scope in the shared layer

## Priority
High

## Summary
Consolidated issue `SHARED-C01` (original requirements `SHARED-H06`, `SHARED-H01`, `SHARED-M02`, `SHARED-M03`; execution order 1 of 6, no dependencies). Make the shared configuration boundary explicit and safe: state which configuration files and path-resolution modes each process may use, stop value-bearing configuration errors and exception logging from emitting supplied values, define what a live-config rollback restores and what needs a restart, and keep rejection of removed configuration keys while dropping migration-only wording.

## Background
Source: `memo-issue.md` (Shared Layer consolidated issues). The memo's claims were re-checked against current source; evidence labels follow `skills/DESIGN.md`.

- `SHARED-H06` (isolation and path authorization):
  - `Explicit in code`: `ConfigLoader.restrict_to()` limits a process to named files and `_check_permission()` compares by basename (`scripts/shared/config_loader.py`); `_resolve_path()` joins the config directory with the basename only, so a supplied directory component is dropped.
  - `Explicit in code`: `resolve_config_dir()` resolves in the order explicit argument, `LLMAGENT_CONFIG_DIR` (must exist), compiled-adjacent `config/` (only inside a Nuitka binary), repository-root `config/` (`scripts/shared/runtime_paths.py`). The repository-root branch is the `uv run` development path, so it is not compatibility-only by itself; its code comment calls it "Legacy".
  - `Explicit in code`: `scripts/shared/tool_catalog.py` reads `config/tool_catalog.toml` through `resolve_config_dir()` without `ConfigLoader`; ADR-002 (`docs/10_adr/adr_02_01_002_platform-config-isolation.md`) records this as an approved Exception (approved 2026-12-06, Decision 1 and Exceptions) and states that EventBus does not call `restrict_to()`.
  - `Explicit in code`: callers of `restrict_to()` are the Agent context, `scripts/mcp_servers/server.py`, `scripts/mcp_launcher.py` and others.
- `SHARED-H01` (secret-safe errors):
  - `Explicit in code`: `scripts/shared/config_utils.py` formats the received value into `ValueError` messages (`got ...: {value!r}`, negative and non-finite value messages), whereas `scripts/shared/config_field_types.py` names only the field path and the Python type name (`ConfigFieldTypeError`); its unknown-key error names the key, never the value.
  - `Verified by test`: `tests/shared/test_config_utils.py` pins value-bearing messages (for example `got str: 'x'`, `got negative value: -1`), so changing the message shape also changes those assertions.
  - `Explicit in code`: `_RedactionFilter` in `scripts/shared/logger.py` masks `Bearer` headers and registered secrets in the formatted message and clears `record.args`; `_JsonFormatter` adds `formatException(record.exc_info)` as an `exc` field and that text does not pass through the redaction filter. `Strongly implied by code`: an exception message that carries an unregistered or registered secret can therefore reach the structured log through `exc`. `Needs confirmation`: whether a handler-level or logger-level filter ordering already covers this in the production logging setup.
  - `Explicit in code`: `_require_str` in `scripts/shared/logger.py` also formats the received value into its `ValueError` (`got: {value!r}`), so the logger module itself holds a value-bearing exception path.
  - `Documentation only`: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` states that redaction applies to `record.msg` and that a registered token never reaches a log line even if a caller logs a raw header or config value. The `exc` path above and unregistered values contradict the universal wording, so the document over-claims relative to code.
- `SHARED-M02` (rollback scope):
  - `Explicit in code`: `scripts/shared/config_undo.py` defines `ServiceSnapshot` and `UndoToken`; shared-layer participants that return them are `scripts/shared/llm_hot_config.py` and `scripts/shared/runtime_tool_registry.py`, and agent-layer code builds them too (`scripts/agent/history.py` snapshot and restore, and the apply functions of `scripts/agent/services/config_service_sync.py`, `scripts/agent/services/config_reload.py` and `scripts/agent/services/config_section_reload.py`); `scripts/agent/services/config_reload_transaction.py` owns commit, reverse-order rollback and the `degraded` stage listing services a failed rollback left inconsistent.
  - `Needs confirmation`: which configuration fields are outside every participant and therefore need a restart, and which compatibility helpers in these modules have no remaining caller.
- `SHARED-M03` (removed-key rejection):
  - `Explicit in code`: `RagConfigValidator` in `scripts/shared/config_validator.py` rejects removed semantic-cache keys and removed RAG delegation keys, and its messages cite archived issue file names under `issues/done/`.
  - `Verified by test`: removed keys are asserted as rejected in `tests/shared/test_config_validator.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py` and `tests/rag/test_config_resolution.py`.
  - `Explicit in code`: a general unknown-key rejection exists for the production Agent configuration (`ProductionConfigValidator._check_unknown_production_keys` in `scripts/agent/production_config_validator.py`) and as a helper (`reject_unknown_keys` in `scripts/shared/config_field_types.py`); `Needs confirmation`: whether the RAG section validated by `RagConfigValidator` is covered by an equivalent general unknown-key rule.
- Re-verification (2026-12-06, memo unchanged since 2026-12-04 10:01): every cited path exists and the claims above hold except the three additions marked in this section (`_require_str`, the documentation over-claim, the agent-layer rollback participants). Commits after the issue was written (ADR approvals and the ADR-008 rename) touch no Target File of this issue.

## Problem
Configuration ownership, path precedence and the exceptions to them are spread over code comments and are not stated as one boundary, so a reader cannot tell a supported development or compiled mode from compatibility leftovers. Value-bearing validation messages and unredacted exception text can emit supplied configuration values, which breaks the intended confidentiality boundary. Snapshot and undo helpers can be read as promising atomic rollback beyond their real participants. Removed-key rejection is a current safety rule, but its messages carry migration-only wording and archived issue names, and it cannot be deleted without an equivalent general rule.

## Reason for Change
The secret-handling gap is a security-sensitive inconsistency and the isolation and rollback statements guide every later shared-layer change. This issue is first in the execution order because routing, health and dedup work (`SHARED-C02` to `SHARED-C04`) depend on a settled configuration boundary and on safe error text.

## Implementation Intent
Settle configuration ownership and path authorization first, then secret-safe errors, then rollback scope, then removed-key rejection, since they share one boundary and one design source. Describe boundaries and rules, not lists of paths, regular expressions or helper methods. Do not claim universal redaction from pattern filters; make messages safe by construction (field name, expected type, safe category) and keep tool output, application logs and audit events separate. Keep supported development and compiled deployments, and remove a compatibility path only with caller evidence. Keep rejection of old keys and remove only migration-only messaging and unused compatibility paths.

## Target Files or Areas
Primary files to edit (this issue is their only owner):

- `scripts/shared/config_loader.py`
- `scripts/shared/runtime_paths.py`
- `scripts/shared/tool_catalog.py`
- `scripts/shared/config_utils.py`
- `scripts/shared/config_field_types.py`
- `scripts/shared/logger.py`
- `scripts/shared/config_undo.py`
- `scripts/shared/config_validator.py`
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

Read-only evidence (not edit targets): approved ADR-002 and ADR-004, `config/agent.toml`, `config/tool_catalog.toml`, `scripts/agent/production_config_validator.py`, `scripts/agent/services/config_reload_transaction.py`, `scripts/agent/history.py`, `scripts/agent/services/config_service_sync.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/config_section_reload.py`, `scripts/shared/llm_hot_config.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_launcher.py`, and the tests under `tests/shared/` and `tests/agent/` named in Background. When a read-only file needs a change, record a handoff to its owning issue instead of editing it here.

## Required Changes
- `SHARED-H06`: check ADR-002 and the actual entry points; inspect direct file reads and path normalization; verify the supported deployment modes; remove a path fallback only when it is proven compatibility-only; test configuration isolation and unexpected paths; replace mechanical path lists in the design with boundary rules.
- `SHARED-H01`: inventory value-bearing exceptions (including `_require_str` in `scripts/shared/logger.py`) and logging paths; replace sensitive values with field name, expected type and a safe category; check exception formatting and structured logs, including the `exc` field; test registered and unregistered secrets, nested JSON and error paths; update the matching assertions in `tests/shared/test_config_utils.py`; update design boundaries, not regular expression listings.
- `SHARED-M02`: inspect the reload coordinator and every undo call site (shared-layer participants and the agent-layer snapshot and apply functions); test partial apply and rollback failure; remove obsolete compatibility helpers only if unused; document what is restored, what needs a restart and the degraded behavior.
- `SHARED-M03`: trace validators and configuration consumers; verify unknown-key rejection; replace obsolete-key lists with generic validation only where it is equivalent; test that old keys stay rejected; remove historical issue references from messages and code comments.
- Report any implementation versus design conflict separately instead of resolving it silently.

## Constraints
- Approved ADRs are not changed here. ADR-002 owns file ownership, ADR-004 owns failure classification; a conflict between them and the code is reported, not edited.
- Supported `uv run` development and compiled-binary deployments must keep working; a development fallback is not obsolete without caller evidence.
- Removed-key rejection is a current safety rule: old settings must stay rejected, and no unsupported key may become silently accepted.
- No configuration value, token or secret may appear in a new message, test fixture or log line (`skills/DESIGN.md` No secrets in output).
- `shared` is a leaf layer: no imports from `agent`, `mcp_servers`, `rag` or `db`.
- Documentation changes follow `skills/DESIGN.md` Docs content policy: no implementation-location mapping, signature tables, field tables or port numbers.

## Acceptance Criteria
- Every supported process loads only configuration it is authorized to load, and the path precedence and exceptions (including the tool catalog read and the EventBus exception) are explicit and tested.
- No tested configuration or exception path emits a supplied secret, including `exc` in structured logs, for registered and unregistered values; assertions that pinned value-bearing messages are updated, not deleted.
- Logging and audit ownership are stated, and tests cover structured and plain logging.
- The owned design document no longer claims universal redaction (for example, that a registered token never reaches a log line); it states what is covered (`record.msg`, registered values and Bearer headers) and what is not.
- Rollback scope, restart-required fields and degraded behavior are stated and tested for partial apply and rollback failure.
- Every previously rejected removed key is still rejected; no unsupported key is silently accepted; migration-only wording and archived issue names are gone from messages.
- Any implementation versus design conflict is reported separately, and no unrelated file or generated block is hand-edited.
- No obsolete issue names, dates or resolved alternatives remain in the owned current-spec documentation unless required for active behavior.

## Testing Expectations
- Unit and regression tests under `tests/shared/` for `config_loader`, `runtime_paths`, `config_utils`, `config_field_types`, `logger`, `config_validator` and the hot-reload and undo paths, plus the removed-key tests in `tests/agent/` and `tests/mcp_servers/rag_pipeline/` and `tests/rag/`.
- New tests: unregistered secrets in messages and in `exc`, nested JSON, error paths, partial apply and rollback failure, unexpected config paths.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit`, the import-layer check (`shared-is-leaf`), and `uv run python tools/run_validation_gates.py` for the touched documentation.
- Report the exact commands run and any blocked check.

## Documentation Impact
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` must be updated: configuration ownership and path-resolution boundary rules, the secret-safe error contract, rollback scope and restart-required behavior, and the current removed-key rejection rule, written as intent, boundaries, constraints, failure behavior and operational cautions. Remove history, REQ-style identifiers and mechanical lists. Correct the universal redaction wording (see Background). `Needs confirmation` items stay registered per the governance rules.

## Out of Scope
- Changing ADR-002, ADR-004 or any approved ADR, and the EventBus configuration policy.
- Routing, health, dedup and LLM streaming work (`SHARED-C02` to `SHARED-C05`).
- The audit-emission migration of `scripts/shared/logger.py` examples (see Dependencies) and the audit store design.
- Hand-editing aggregate or generated documents (owned by `SHARED-C06`).
- Introducing new configuration keys or removing the repository-root development fallback without caller evidence.

## Dependencies
- Depends on: none.
- Blocks: `issues/20261204-102137_shared002_runtime-routing-authority.md`, `issues/20261204-102137_shared003_concurrency-health-error-contract.md` and `issues/20261204-102137_shared004_dedup-safety-api-removal.md` (they follow this configuration boundary); `issues/20261204-102137_shared006_shared-docs-cleanup.md` follows all consolidated issues.
- Overlap (record the order, do not edit twice): `plans/20261203-092459_auditsql003_audit-emission-migration.md` has a row for `scripts/shared/logger.py` (only the structured-log docstring example); coordinate so that row and this issue's logger edits do not conflict, and re-read the file before editing.
- Overlap: `issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md` lists `scripts/shared/config_utils.py` and `scripts/shared/config_validator.py` in its target files; re-verify this issue against current source after that issue is resolved, and apply the one-owner rule per file.

## Unresolved Questions
- `不明` (Needs confirmation): whether a logger-level or handler-level filter in the production logging setup already redacts exception text before the `exc` field is written.
- `不明` (Needs confirmation): which deployments rely on the repository-root `config/` fallback and which set `LLMAGENT_CONFIG_DIR`.
- `不明` (Needs confirmation): whether `RagConfigValidator`'s RAG section is covered by an equivalent general unknown-key rejection, which decides if the removed-key lists can be replaced.
- `不明` (Needs confirmation): which fields are outside every rollback participant (shared-layer and the agent-layer ones in `history.py` and the reload services) and which compatibility helpers in the undo modules have no caller.
- Assumption: changing value-bearing messages is intended and the tests that pin them are updated in this issue; no external consumer parses those messages.

## AI Implementation Instruction
Change only the primary files listed above. Do not edit read-only dependencies or approved ADRs; record a handoff for them. Keep removed-key rejection unless an equivalent general rule is proven by tests. Do not emit or log any configuration value, token or secret. Remove a compatibility path only after a caller, test and security check. Keep changes minimal and public behavior unchanged except for the message contents named here. Stop and report an open question rather than guessing, and report implementation versus design conflicts separately. Run the targeted tests and the documentation gates and report exact results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102136
- **Related target files**: `scripts/shared/config_loader.py`, `scripts/shared/runtime_paths.py`, `scripts/shared/tool_catalog.py`, `scripts/shared/config_utils.py`, `scripts/shared/config_field_types.py`, `scripts/shared/logger.py`, `scripts/shared/config_undo.py`, `scripts/shared/config_validator.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

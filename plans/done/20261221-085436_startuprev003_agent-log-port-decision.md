## Goal
- Record the repo-wide logging-port decision the predecessor issue left open: state in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` which logging port each module class uses, back it with an inventory verified from imports rather than text grep, reflect the consequence in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, and amend `scripts/shared/logger.py`'s usage text so the documented contract and the shipped imports agree. No module is converted and no logger construction changes.

## Priority
Medium

## Scope
- **In-Scope**: a decision-record subsection in section 3 of `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` (chosen contract, module classes, exemptions, import-verified inventory, the no-root-handler outcome, the constraints on any later conversion); a diagnostics-destination constraint plus a deferred-items note in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`; the usage-scope lines of the `scripts/shared/logger.py` module docstring
- **Out-of-Scope**: converting any module between `Logger` and `logging.getLogger` (Issue Constraints: "Decision-record issue only: no bulk logging conversion"); changing any logger construction, verbosity, or rotation; creating a root handler in the agent process; the log path literal already centralized by the predecessor; event bus and MCP server process logging ports (Issue Out of Scope); creating a new ADR or a `config/documentation_canonical_sources.toml` / `config/adr_authority.toml` registration (the Issue's Acceptance Criteria accept an "ADR **or** shared-infra rule section"; the registry/ADR route is an owner-revisable follow-up recorded in Design)
- **Dependencies**: N/A: none (the predecessor recorded in Background is the reason this Issue exists, not an ordering dependency)

## Background
- Fact (HEAD `6177a79e2`, verified 2026-12-21): `scripts/shared/logger.py:4-10` states the narrow side of the contradiction: "Shared logging setup for entry-point scripts.", "Usage (entry-point scripts only): logger = Logger(__name__, ...)", "Library modules should use: logger = logging.getLogger(__name__)". The Issue correctly identifies this docstring as one side of the disagreement.
- Fact: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` section 3 (`:59-77`) documents `Logger` mechanics — file handler plus stream handler with `propagate=False` (`:63`), same-name no-op (`:64`), structured JSON lines (`:65`), contextvars correlation (`:66`), `OSError` fallback to the WARNING-level `shared.logger.fallback` console logger (`:67`) — and contains **no usage-scope statement at all**. A whole-`docs/` search for `getLogger`, `shared.logger`/`shared logger`, and the word `Logger` matches exactly this one file (`:67` is the only `shared.logger` mention). The "Entry-point scripts and MCP servers use this class" wording quoted by the predecessor Plan is not present at HEAD (the section was read line by line). So "record which contract is correct" means writing the contract down, not choosing between two documented versions.
- Fact (import-verified inventory, per the Issue's Acceptance Criteria item 2): an AST classification of every `scripts/**/*.py` file (excluding `__pycache__`) that reads its import statements — import of `shared.logger` symbols (`Logger`, `AGENT_LOG_PATH`, `server_log_path`, or the module itself) versus a `logging.getLogger` call — run 2026-12-21 at HEAD:
  - `scripts/agent/`: 171 modules; **13** import `shared.logger` (all of them without calling `getLogger`), **74** call `logging.getLogger` only, 0 use both, **84** use neither port. A separate AST pass found **0** agent modules that take a `logger` parameter or receive one through attribute injection, so every logging module owns its own port and the classification is complete. The 13 `Logger`-side agent modules: `agent/bg_task_monitor.py`, `agent/capacity_monitor.py`, `agent/orchestrator.py`, `agent/services/mcp_health.py`, `agent/services/routing_drift.py`, `agent/services/tool_validation.py`, `agent/services/workflow_schema.py`, `agent/shared/retry_helper.py`, `agent/startup.py`, `agent/startup_component_init.py`, `agent/startup_mcp_starter.py`, `agent/startup_reporter.py`, `agent/startup_validation.py`.
  - The startup-path split the Issue names is confirmed exactly: the six modules the Issue lists (plus `startup_reporter.py`, `startup_validation.py`, `shared/retry_helper.py`, `services/mcp_health.py`) are `shared.logger` importers, while `agent/startup_banner.py` uses `logging.getLogger`.
  - `scripts/mcp_servers/`: 139 modules; of the 12 `__main__` entry modules, 10 use `Logger` (every per-server entry script except `mcp_servers/mdq/__main__.py`, which logs neither way); the shared runtime library `mcp_servers/server.py` and 39 further helper modules use `logging.getLogger`.
  - `scripts/rag/`: 11 modules import `shared.logger` (ingestion pipeline modules and `rag/stages/search.py`), 20 use `logging.getLogger` only.
  - Elsewhere: `scripts/shared/security/startup_flow.py` imports `shared.logger` (`AGENT_LOG_PATH`); 23 non-agent modules import `shared.logger` in total.
- Fact (root-handler mechanism): the agent process configures no root handler. A whole-`scripts/` search for `basicConfig` and root-handler calls finds only `scripts/db/create_schema.py:143` and `scripts/db/recovery_drill.py:366` (both inside `__main__` helpers), plus `scripts/shared/logger.py:31` (the fallback logger's WARNING level) and `scripts/agent/commands/cmd_debug.py:26` (`logging.getLogger(name).setLevel(...)`). Consequence to record: in the agent process a `getLogger`-only module's records propagate to a handler-less root, so the standard library `lastResort` emits only WARNING-or-higher on stderr and INFO records are dropped; only `Logger`-side records reach `agent.log`. This is why the 13 `Logger`-side agent modules are observably not interchangeable with `getLogger` without a separate root-logging decision.
- Governance records (verified 2026-12-21, these decide where the decision may be recorded):
  - `issues/20261220-235029_...` Acceptance Criteria item 1 accepts "ADR **or** shared-infra rule section"; `config/adr_authority.toml` enumerates 16 governed decision targets and none is a logging target, so no ADR currently owns this decision target; creating an ADR would require a new number, `docs/10_adr/adr_01_index.md` regeneration through `generate_adr_authority.py`, and an authority entry (ADR-016 model, `docs/10_adr/adr_02_07_016_adr-authority-model.md`), which is heavier than this Issue's bar and needs owner sign-off. This Plan therefore records the decision in the shared-infra rule section.
  - `rules/tool-gates.md:25` and `tools/TOOL_DESCRIPTIONS.md:280`: `check_needs_confirmation_inventory.py` fails when a "Needs confirmation" mention under `docs/` is not registered in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (15 required fields). The docs edits in this Plan state settled decisions and open follow-ups without using the marker phrase, so no new NC entry is created; registering the deferred items in the NC inventory is an owner-revisable follow-up.
  - `docs/00_governance/governance_04_documentation-checks.md:253-255`: `check_canonical_document_prose.py` warns when prose asserts an unregistered document or path is canonical. The docs wording names the section as the contract the repository follows and does not claim canonical authority; no `config/documentation_canonical_sources.toml` entry is added (the registry holds no logging entry today, verified by search).
- Correction record: `scripts/agent/shared/` contains only `exceptions.py`, `health_models.py`, `models.py`, `retry_helper.py` (directory listing 2026-12-21); no `startup_pipeline.py` module exists and no evidence in this Plan depends on one.
- Drift against the Issue text (recorded, non-blocking): the Issue says "a large share of `scripts/agent/` modules uses `Logger`". Measured at HEAD: 13 of 171 agent modules (15% of the 87 agent modules that use a logging port). The startup-path split the Issue then names is exactly confirmed; the share is smaller than "large" suggests, so the Plan records measured numbers rather than the Issue's characterization. The Issue's Dependency note about the startuprev001 health-retry-failure Issue (closed earlier in this batch) is already satisfied: that Plan keeps the health-path warning on the existing `Logger` port and does not wait for this decision.
- History (verified): `issues/done/20261214-092811_startuprev005_centralize-agent-log-path.md` centralized `AGENT_LOG_PATH` and the startup modules' constructor calls, named this contract contradiction as `不明`, and excluded the `Logger`/`getLogger` conversion from its scope; `implementations/done/20261214-100440_01_scripts_agent_startup.py.md` recorded the same split as the follow-up question.
- Size record: `scripts/shared/logger.py` is 8045 B with no entry in `tools/check_module_size_baseline.txt` (default ceiling 32768 B, headroom 24723 B); `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` is 8445 B; docs files are not size-gated by `check_module_size.py`.

- Re-verification (2026-12-21, HEAD `7a742b4be`, adversarial pass): the `logger.py` docstring lines and section 3 of `shared_03_01` are unchanged at the quoted lines. Reference drift recorded: the `tools/TOOL_DESCRIPTIONS.md` entry for `check_needs_confirmation_inventory.py` moved from `:280` to `:277`, and the English-only log-message bullet in `docs/40_shared/shared_01_overview.md` remains present (section 8); both claims hold in substance.
## Problem
A maintainer cannot tell which logging port a new agent module should use, and the two answers have different observable outcomes. `startup.py`, `startup_validation.py`, `startup_mcp_starter.py`, `startup_component_init.py`, `startup_reporter.py`, and `services/routing_drift.py` write to `agent.log` through `Logger`; `startup_banner.py` and 74 other agent modules use `logging.getLogger`, which in a process with no root handler drops INFO records and prints WARNING-or-higher only on stderr. Operators following the operations documentation read one file and see only part of the startup sequence, while the docstring forbids the port the startup modules actually depend on.

## Reason for Change
The split is visible inside one bounded path (the startup sequence), which makes the missing decision cheap to settle now and expensive to keep postponing: every new agent module inherits the ambiguity, and the predecessor Issue deferred it deliberately so that this record could settle it (Issue Reason for Change and Dependencies).

## Implementation Intent
Produce the decision record the Issue asks for: the chosen contract is `Logger` for process entry points and for modules whose records must persist in that process's log file (constructed through the shared path constants), `logging.getLogger(__name__)` for library modules that do not own a process log file. No root handler is added; the `Logger` contract text is amended instead. The record carries the import-verified inventory, the classes that stay exempt, and the constraints on the later per-module migration class — without executing any part of that migration.

## Requirements
- `REQ-001`: Section 3 of `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` gains a decision-record subsection stating: the chosen contract per module class and why (Issue Required Changes item 1); that the `Logger` contract text is amended and **no root handler is added** (Issue Required Changes item 3); the exempt classes — process entry points and tools that own their own log file (Issue Required Changes item 4); the consequence that `getLogger`-side records reach only stderr at WARNING+ in the agent process; and the constraints that any later per-module conversion keeps `AGENT_LOG_PATH` as the single path literal (Issue Constraints) and creates no new destination for secrets or secrets-masked content (Issue Constraints — the rejected root-handler option would have routed third-party library logs into a new destination).
- `REQ-002`: The decision record carries the import-verified inventory recorded in Background, labeled with the classification method (import statements, not text grep), the measurement date, and HEAD `6177a79e267a311f7fed86a0394bd9ac8350ca78`, per group (13 named agent modules, 74 agent `getLogger` modules, 84 with no port, MCP-server entry scripts 10/12 with `mcp_servers/server.py` named on the library side, 11 rag modules, `shared/security/startup_flow.py`), consistent with the docs content policy of stating contracts and module classes rather than cataloging per-module logger lines (`skills/DESIGN.md`, quoted by the Issue's Documentation Impact).
- `REQ-003`: `scripts/shared/logger.py`'s usage-scope docstring lines (`:4-10`) are amended so the documented usage agrees with the recorded decision and with the actual imports (Issue Acceptance Criteria item 3); docstring text only, no import, signature, class, or behavior change.
- `REQ-004`: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` records the constraint on where agent diagnostics appear (which startup diagnostics land in `agent.log` and which land on stderr) in `## Key Constraints`, and names the two deferred owner decisions — a possible future root handler and the banner-stage destination — in `## Known Limitations / Unresolved Issues`, without using the "Needs confirmation" marker phrase (Issue Documentation Impact; `rules/tool-gates.md` marker-gate mapping).
- `REQ-005`: No module is converted, no logger construction changes, and the event bus and MCP server process logging ports are untouched (Issue Constraints, Out of Scope, AI Implementation Instruction). The diff touches only the three target files. The Issue's stop-condition (verified inventory contradicting the recorded startup split) was checked and is not triggered — the startup-path split is confirmed verbatim.
- `REQ-006`: Validation: `uv run python tools/check_needs_confirmation_inventory.py`, the docs quality/structure/content gates, and `uv run python tools/run_validation_gates.py` exit `0`; `uv run pytest tests/shared/test_logger.py -v` passes unchanged; no new test is required for the decision itself (Issue Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify the usage-scope docstring lines (`:4-10`) only: state the chosen contract (entry points and log-file-owning modules use `Logger` via `AGENT_LOG_PATH`/`server_log_path`; library modules use `logging.getLogger(__name__)`) and that the agent process configures no root handler; no code change | The docstring is the documented side of the contradiction and currently contradicts 36 shipped modules, failing the Issue's "usage text and actual imports agree" criterion | REQ-001, REQ-003, REQ-005; AC-001, AC-002, AC-005 | Docstring `:4-10` quoted verbatim in Background; import inventory; 8045 B, no baseline entry (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Add a decision-record subsection to section 3 (chosen contract and rationale, no-root-handler outcome, exempt classes, migration constraints, import-verified inventory, deferred ADR/registry registration); extend front matter `related` to the agent operations doc | Section 3 is the only docs home for `Logger` and states no usage contract today; the Issue's Acceptance Criteria accept a shared-infra rule section as the recorded decision | REQ-001, REQ-002, REQ-004, REQ-006; AC-001, AC-003, AC-004, AC-005 | Section 3 `:59-77` read line by line; whole-`docs/` port-claim search; governance records quoted in Background; 8445 B | `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_needs_confirmation_inventory.py` | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Add the diagnostics-destination constraint to `## Key Constraints` and the two deferred owner decisions to `## Known Limitations / Unresolved Issues`, linking to the shared-infra decision record; extend front matter `related` to `shared_03_01_...` | The Issue's Documentation Impact requires the decision to be reflected here as a constraint on where agent diagnostics appear; the section already documents startup and health behavior (`:35`, `:49`) without stating where diagnostics land | REQ-004, REQ-006; AC-004, AC-005 | Section headings (`:25-112`) and existing startup/health statements quoted in Background and Reference Files; section 3 of the shared doc is the link target | `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_needs_confirmation_inventory.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup.py` | Largest `Logger`-side example (`AGENT_LOG_PATH`, module-level `logger`) for the contract wording | REQ-001, REQ-003 |
| `scripts/agent/startup_banner.py` | The `getLogger`-side startup module the Issue names; the named banner-stage destination question | REQ-004 |
| `scripts/agent/commands/cmd_debug.py` | Root-handler search record (`getLogger(name).setLevel`) supporting the no-root-handler consequence | REQ-001 |
| `scripts/mcp_servers/server.py` | The MCP runtime library on the `getLogger` side, needed for the exempt/library-side wording of the inventory | REQ-002 |
| `docs/40_shared/shared_01_overview.md` | The shared-infra overview named by the Issue's Target Files (`:136` states English-only log messages; no usage contract to reconcile) — read to confirm no second statement needs updating | REQ-002, Documentation Impact |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The NC inventory whose marker gate constrains the docs wording (`:218-250`) | REQ-004, REQ-006 |
| `docs/10_adr/adr_02_07_016_adr-authority-model.md` | Why no ADR is created here (governed targets live in `config/adr_authority.toml`; ADR-016 registration path) | Design, REQ-001 |
| `tests/shared/test_logger.py` | Behavior suite that must pass unchanged under the docstring edit | REQ-006 |
| `issues/done/20261214-092811_startuprev005_centralize-agent-log-path.md` | The predecessor's deferred-contract statement and `AGENT_LOG_PATH` constraint the record must carry | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-003): `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` section 3 states the contract per module class, names the exempt classes, states that no root handler is added, and carries the migration constraints (`AGENT_LOG_PATH` single literal; no new destination for masked content); the `scripts/shared/logger.py` docstring states the same split and no longer says "entry-point scripts only" in a way that contradicts the shipped imports.
- `AC-002` (REQ-003, REQ-005): `git diff` covers exactly the three target files; the `scripts/shared/logger.py` diff is docstring lines only (no import, signature, class, or behavior line); `git diff` on every `scripts/agent/` module is empty.
- `AC-003` (REQ-002): the decision record cites an inventory produced from import statements with the method, date, and HEAD recorded, and its numbers match the Background inventory (agent: 13 / 74 / 84 / 0-both / 0-injected; MCP entry scripts 10 of 12; rag 11; `shared/security/startup_flow.py`).
- `AC-004` (REQ-004): `agent_10_01` gains the diagnostics-destination constraint in `## Key Constraints` and the two deferred decisions in `## Known Limitations / Unresolved Issues`, and neither new docs edit contains the literal "Needs confirmation" phrase (`uv run python tools/check_needs_confirmation_inventory.py` reports no new finding).
- `AC-005` (REQ-006): `uv run pytest tests/shared/test_logger.py -v` passes unchanged and `uv run python tools/run_validation_gates.py` (fast mode, which selects the docs gates for the docs changes and the module-size gate for the scripts change) exits `0`.

## Tests
- No new tests (Issue Testing Expectations: "Not required for the decision itself"; no behavior changes, so there is nothing to assert).
- Regression: `tests/shared/test_logger.py` passes unchanged (`REQ-006`). The startup tests are not re-run because no startup module or logger construction changes; the Issue's conditional clause ("If the decision adds a root handler") does not apply because the decision adds none.
- Gate run: `uv run python tools/run_validation_gates.py` (fast mode), plus `uv run python tools/check_needs_confirmation_inventory.py`.

## Documentation Impact
- `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`: section 3 gains the decision record (target row 2). `docs/40_shared/shared_01_overview.md` needs no edit: it names `shared_03_01` in its front matter and states only the English-only log-message rule (`:136`), which the decision leaves unchanged.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`: the decision appears as a constraint on where agent diagnostics appear plus a deferred-items note (target row 3), as the Issue's Documentation Impact requires.
- No other docs file mentions a logging port (whole-`docs/` search record: `shared_03_01` is the only file containing `Logger` or `getLogger`), so no other documentation file needs updating. `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is not edited: no NC marker phrase is introduced, and registering the deferred items as NC entries is left as an owner decision.

## Assumptions
- Issue Unresolved Question 1 ("should the agent process configure a root handler at all?") is resolved for this Issue's scope by owner decision (memo instruction): **no root handler is added**; the `Logger` contract text is amended instead. Grounds: the root-handler option would capture third-party library logs into `agent.log` (the Issue's own `Needs confirmation` note), it would create a new destination for content the redaction filter only partially covers (`docs/40_shared/shared_03_01_...md:73-76` documents value-based redaction limits), and the Issue Constraint forbids moving secrets or secrets-masked content into a new destination. The option stays open as a future decision and is recorded as such in `agent_10_01`.
- Issue Unresolved Question 2 ("which destination do owners want for the banner-stage diagnostics?") is recorded as an open owner preference, not answered by inventing a preference: `agent/startup_banner.py` stays on `logging.getLogger` unchanged and is named in the decision record as the example module of the migration class a later change may execute per module. This does not block the decision record, which is about the contract, not about migrating any module.
- The inventory numbers are recorded as a dated measurement (2026-12-21 at HEAD `6177a79e267a311f7fed86a0394bd9ac8350ca78`) with the classification method, not as live figures maintained by a tool.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| NC-F1 | Whether the two deferred items (a future root handler; the banner-stage destination) should be registered as `Needs confirmation` inventory entries in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Owner decision about tracking weight; the Issue's own markers live in `issues/`, which the gate does not scan | This Plan states them as open decisions without the marker phrase (gate mapping in Background); registering them is a separate owner action | False |
| — | No blocking unknown remains for this Plan: the Issue's contract question is answered by the owner decision recorded in Assumptions, and the verified inventory did not contradict the Issue's recorded split (stop-condition not triggered) | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify | TODO: author judgment | TODO | TODO | TODO |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | TODO: author judgment | TODO | TODO | TODO |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | TODO: author judgment | TODO | TODO | TODO |

## Design
Path A classification: a decision record in three documentation/docstring locations with a measured inventory; no control flow, no API, no test semantics change. The only real judgments (where the decision may be recorded, and which option is chosen) are settled by the Issue's own acceptance wording and the governance records quoted in Background.

- Chosen contract (verbatim shape used in both docs and the docstring): "`Logger` is the entry-point logging port and the port for modules whose records must persist in that process's log file; construct it with the shared path constants (`AGENT_LOG_PATH` for the agent process, `server_log_path` for MCP servers). Library modules that do not own a process log file use `logging.getLogger(__name__)`." The agent-process half of the record states the consequence (no root handler: `getLogger` INFO dropped, WARNING+ on stderr via `lastResort`) because that consequence is the reason the 13 startup/runtime modules are on the `Logger` side.
- Why the shared-infra rule section rather than an ADR: the Issue's Acceptance Criteria accept either; `config/adr_authority.toml` governs 16 decision targets and none is a logging target; adding an ADR requires numbering, `adr_01_index.md` regeneration via `generate_adr_authority.py`, and an authority-model entry under ADR-016, none of which the Issue asks for. The decision record names this as an owner-revisable follow-up so the governance path is visible, and the docs wording avoids asserting canonical authority (which `check_canonical_document_prose.py` warns about for unregistered canonical claims).
- Exempt classes recorded: process entry scripts (`if __name__ == "__main__":` server and pipeline scripts, which construct the process's `Logger`), tools that own their own log file (MCP server entry scripts under their own `server_log_path`), and per the Issue's Out of Scope, the event bus and MCP server process logging ports. The library side is named with its concrete example (`mcp_servers/server.py`, `agent/startup_banner.py`) so the boundary is recognizable rather than abstract.
- Inventory presentation: the 13 agent modules as an explicit list (this is the startup-observability set the Issue is about), the other groups as counts with the two named library-side examples, each labeled "measured 2026-12-21 at HEAD `6177a79e2...` by import classification". A full 74-name list would rot on the next refactor and would read as the per-module catalog the docs content policy forbids.
- Deferred items recorded in `agent_10_01` `## Known Limitations / Unresolved Issues`, phrased as open owner decisions (no "Needs confirmation" phrase), keeping `check_needs_confirmation_inventory.py` clean; the gate mapping in `rules/tool-gates.md:25` is what makes the phrasing choice a gate-relevant decision rather than style.
- Predictable fallout check (Step 3): docstring and docs text only; no import, signature, or behavior change, so no test asserts against the edited lines (`tests/shared/test_logger.py` exercises `Logger` behavior); `check_docs_quality.py` / `check_docs_structure.py` / `check_docs_content_policy.py` and `check_needs_confirmation_inventory.py` run on the docs changes; front matter `related:` additions must follow the metadata rules (plain `.md` basenames, no self-reference, no duplicates — `docs/00_governance/governance_02_documentation-metadata.md:39-42`; `check_related_links` verifies the referenced basenames exist, reciprocity is convention, not a gate), so each new cross-link is added on both sides for readability; tool inventory and generated blocks `not affected` (no `tools/`, no generated doc section touched); no Frozen Plan targets any of the three files (checked before writing this row order — the startuprev001 Plan frozen earlier in this batch targets the MCP startup module and its test module, which this Plan does not touch).
- Validation quality baseline: unit — unchanged logger behavior suite; integration — none (nothing executable changes); production — the two docs files and the docstring ship through the standard `deploy/deploy.sh` rsync of `scripts/` and `docs/`.

## Implementation steps
1. **Phase 1: Decision record**
   - [ ] Add the decision-record subsection (contract per module class, no-root-handler outcome, exempt classes, migration constraints) plus the import-verified inventory to section 3 of `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, with reciprocal front matter (`REQ-001`, `REQ-002`; File Path `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`)
2. **Phase 2: Agent operations constraint**
   - [ ] Add the diagnostics-destination constraint to `## Key Constraints` and the two deferred owner decisions to `## Known Limitations / Unresolved Issues` of `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, with reciprocal front matter (`REQ-004`; File Path `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`)
3. **Phase 3: Contract text agreement**
   - [ ] Update the usage-scope docstring lines of `scripts/shared/logger.py` so they match the recorded decision (`REQ-003`; File Path `scripts/shared/logger.py`)
4. **Phase 4: Verification**
   - [ ] Run `uv run pytest tests/shared/test_logger.py -v`, `uv run python tools/check_needs_confirmation_inventory.py`, and `uv run python tools/run_validation_gates.py`; confirm `git diff` covers only the three target files (`REQ-006`, `AC-002`, `AC-005`; verification)

### Release units
N/A: no release unit (a decision record validated by the unchanged behavior suite and the gate run)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/logger.py` | Regression, behavior unchanged | `uv run pytest tests/shared/test_logger.py -v` | Pass unchanged |
| `scripts/shared/logger.py` | Diff-scope check | `git diff --name-only` and `git diff scripts/shared/logger.py` | Only the three target files; docstring lines only |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Docs gates | `uv run python tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py --strict` | Pass; section 3 carries the decision record |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Docs gates | the same docs gate run | Pass; constraint and deferred notes present |
| Both docs files | Marker inventory | `uv run python tools/check_needs_confirmation_inventory.py` | Exit `0`, no new finding |
| Changed files | Gates | `uv run python tools/run_validation_gates.py` | Exit `0` |

## Risks
- **Risk**: the recorded contract reads as licensing new `Logger` use in library modules → **Mitigation**: the record states the contract describes shipped behavior, names the exempt classes and the library side explicitly, and the Issue Constraint and REQ-005 forbid conversion here; the inventory is a closed dated list at the recorded HEAD.
- **Risk**: the inventory goes stale as modules change, making the decision record look wrong → **Mitigation**: the numbers are labeled with the date, HEAD, and classification method (imports, not grep) so a refresh is reproducible, and the docs gates re-run on every docs edit.
- **Risk**: recording "`getLogger` INFO is dropped in the agent process" invites an opportunistic root-handler addition that would capture third-party logs and bypass the value-based redaction model → **Mitigation**: REQ-001 and the record state explicitly that no root handler is added, why (Issue Constraint on secrets and the documented redaction limits), and that any such change is a separate owner decision.
- **Risk**: the two docs files and the docstring drift apart after this Plan → **Mitigation**: all three carry the same one-paragraph contract wording (Design records the verbatim shape), and the Issue's Acceptance Criteria item 3 is written as an agreement check that the gate run and review re-verify.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Decision record | Completed | — | 20261221-211524 |  |
| 2 | Agent operations constraint | Completed | — | 20261221-211524 |  |
| 3 | Contract text agreement | Completed | — | 20261221-211524 |  |
| 4 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-210340_02_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-210340_03_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-210340_01_scripts_shared_logger.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-235029_startuprev003_agent-log-port-decision.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-085436
- **Evidence revision**: 7a742b4be3288f7ebb170dc145557e930b2f0f0c
- **Related target files**: `scripts/shared/logger.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes items 1, 3, 4 (recorded decision, root-handler vs contract text, exempt classes) and Constraints (AGENT_LOG_PATH literal; no new destination for masked content) | `scripts/shared/logger.py` | 3 | AC-001, AC-002, AC-005 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria item 3 (usage text and actual imports agree) and Target Files item 1 (contract text) | `scripts/shared/logger.py` | 3 | AC-001, AC-002, AC-005 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-005 | Issue Constraints (decision-record only), Out of Scope, and AI Implementation Instruction (no conversion, stop if inventory contradicts the split) | `scripts/shared/logger.py` | 3 | AC-001, AC-002, AC-005 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-001 | Issue Required Changes items 1, 3, 4 (recorded decision, root-handler vs contract text, exempt classes) and Constraints (AGENT_LOG_PATH literal; no new destination for masked content) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 1 | AC-001, AC-003, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-002 | Issue Required Changes item 2 and Acceptance Criteria item 2 (inventory verified from imports), Documentation Impact (docs content policy) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 1 | AC-001, AC-003, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-004 | Issue Documentation Impact and Target Files item 3 (agent operations documentation) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 1 | AC-001, AC-003, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-006 | Issue Testing Expectations and Acceptance Criteria (docs gates, unchanged behavior tests) | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | 1 | AC-001, AC-003, AC-004, AC-005 | N/A | Explicit in issue |
| REQ-004 | Issue Documentation Impact and Target Files item 3 (agent operations documentation) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 2 | AC-004, AC-005 | N/A | Explicit in issue |
| REQ-006 | Issue Testing Expectations and Acceptance Criteria (docs gates, unchanged behavior tests) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 2 | AC-004, AC-005 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-210340 -->

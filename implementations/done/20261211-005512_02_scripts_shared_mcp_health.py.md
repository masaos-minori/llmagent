## Goal
- Remove the unreachable `UNKNOWN` member from `McpServerHealthState` in `scripts/shared/mcp_health.py` and state each health state's meaning, its dispatch permission, the unregistered-key default, and the rule that the registry gates admission only.

## Scope
**Release unit**: N/A: not part of a release unit

- The enum member removal (`REQ-005`) and the state-vocabulary statements (`REQ-004`).

## Assumptions
- No consumer branches exhaustively on `McpServerHealthState`: the Plan scan found no reference to `UNKNOWN` under `scripts/` or `tests/`, so removing the member breaks no caller or assertion (Plan Assumptions).
- The readiness capability vocabulary in `scripts/shared/mcp_health_contract.py` is a separate vocabulary with no mapping to the health enum, so the removal does not affect `tests/shared/test_mcp_health_contract.py`.

## Design decisions
- `UNKNOWN` is non-contractual and is removed (Plan Design D4): no code path can produce it because `get_state()` (`:97-99`) defaults to `HEALTHY`, no reference exists, and `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md:207` (INV-11) guards exactly the four names `HEALTHY`, `DEGRADED`, `UNAVAILABLE`, `HALF_OPEN`.
- The vocabulary statement is one closed set: the four states are the whole vocabulary after the removal, and the membership pin added in `tests/shared/test_mcp_health.py` pins that fact rather than leaving the removal assumed (Plan Risk mitigation).
- State meanings are stated as admission permissions only (`REQ-004`): `HEALTHY` admits; `DEGRADED` admits, because it is an observation below the failure threshold and gates nothing; `UNAVAILABLE` blocks until the cooldown; `HALF_OPEN` admits at most one trial; an unregistered key reports `HEALTHY` through the default and is never blocked by health. Routing eligibility stays with `RuntimeToolRegistry` per `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, and health never routes, authorizes or retries.

## Alternatives considered
- Keep `UNKNOWN` and document it: rejected because it is unreachable by construction, has no reference, and is outside the ADR-guarded vocabulary; documenting an unproduceable state would multiply vocabulary rather than state one contract.
- Map the health enum onto the readiness capability vocabulary: rejected because the two vocabularies have no mapping today (Plan Assumptions) and no requirement in this Plan asks for one.
- Rename the remaining states or reorder them: rejected because INV-11 guards the four names and their values byte-for-byte.

## Implementation
### Target file
`scripts/shared/mcp_health.py`

### Procedure
- Delete the enum member `UNKNOWN = "unknown"` (`:38`) from `McpServerHealthState`. The four remaining members and their string values are unchanged.
- Rewrite the `McpServerHealthState` class docstring (`:32`) to state the closed four-member vocabulary and, one clause each, the meaning and dispatch permission of each state in the order stated in Design decisions, including the unregistered-key default of `HEALTHY` and the rule that health gates admission only and never routes, authorizes or retries.
- Extend the `get_state` docstring (`:98`) with one sentence: the `HEALTHY` default for an unregistered key is contractual, so an unregistered key is never blocked by health.
- Leave `is_unavailable` (`:124-146`), `acquire_trial` (`:147-158`), `release_trial` (`:160-166`), `trial_in_flight` (`:168-170`), `record_failure` (`:60-76`), `record_success` (`:78-95`), `cooldown_remaining` (`:101-111`) and `retry_after_seconds` (`:113-122`) byte-for-byte unchanged; their docstrings already state the transition and trial-window mechanics this contract describes.

### Method
- Statement-and-removal only: one enum line deleted and docstring text updated. No signature, behavior, constant or import change.

### Details
- The class docstring is the single place in the module that states the vocabulary; per-method docstrings keep their existing local mechanics and do not restate the contract.
- `DEGRADED` must be stated as admitting dispatch so the vocabulary matches `is_unavailable()`, which returns `False` for every state except `UNAVAILABLE`; the pin added in `tests/shared/test_tool_transport_invoker.py` (companion row) proves the statement against the invoker (Plan Risk mitigation).

## Compatibility considerations
- 18 test files import the module; none asserts the removed member (Plan Affected areas), so no existing pin changes.
- `tests/shared/test_mcp_health_contract.py` validates the separate readiness vocabulary and must keep passing unchanged.
- Documents outside this Plan's ownership that list `UNKNOWN` — `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`, `docs/22_mcp/mcp_01_system_overview.md`, `docs/01_overview/overview_02_files.md` — are a handoff to their owners (`UNK-05`), not edited here.

## Security considerations
- No security-relevant behavior changes; the health gate semantics stay identical.

## Rollback considerations
- Restoring the deleted `UNKNOWN = "unknown"` line and the previous docstrings restores the file exactly; no consumer depends on the removal.

## Validation plan
- `uv run pytest tests/shared/test_mcp_health.py` — passes; the vocabulary pin added in the companion test row names exactly the four guarded names.
- `uv run pytest tests/shared/test_mcp_health_contract.py` — passes unchanged.
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean.
- Coverage: the file is at 1.0 line coverage; a removal plus docstring text must keep it at 1.0.

## Completion criteria
- AC-04: state descriptions, code and tests agree, including the status of `UNKNOWN`, and an unregistered key cannot bypass routing authorization.
- AC-05: health is stated as an admission gate only.

## Out of Scope
- Any behavior change to `is_unavailable()`, the trial window, the failure threshold or the cooldown.
- The three documents outside this Plan's ownership that list `UNKNOWN` (`UNK-05`) and `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`.
- The readiness capability vocabulary in `scripts/shared/mcp_health_contract.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-034035 | 20261211-034035 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-034035 | 20261211-034035 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-034035 | 20261211-034035 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-034035 | 20261211-034035 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `scripts/shared/mcp_health.py`

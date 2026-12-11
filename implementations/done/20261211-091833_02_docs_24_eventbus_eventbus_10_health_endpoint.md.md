## Goal
Replace the "implemented behavior, not an approved fail-open or fail-closed rule" wording on the health endpoint page with the approved contract from ADR-013 Decision Detail 19 (`REQ-002`).

## Scope
**Release unit**: ADR approval and health page

Execute in the same release unit as `implementations/20261211-091833_01_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md`: this page cites Decision Detail 19, and landing the citation before the ADR amendment leaves a dangling decision reference that `tools/check_docs_consistency.py` reports.

## Assumptions
- The sentence to replace is the last sentence of the paragraph at `docs/24_eventbus/eventbus_10_health_endpoint.md:40-42` ("... neither ADR-013 nor ADR-006 states whether a failing sweep must make the service not ready. The readiness rule for sweep failure below is the implemented behavior, not an approved fail-open or fail-closed rule."); evidence verified at the Plan's `Evidence revision` and unchanged since.
- The first half of the same paragraph (the sweep is the only removal mechanism; failed or stopped sweep leaves the previous generation in force) already states the approved rule and stays.
- The degraded-reason table rows (`:52-53`) and the gate-table rows (`:72-81`) already match the approved rule and are not edited (Plan row 2: "keep the reason table and gate table semantics unchanged").

## Design decisions
- Replace only the unapproved-rule sentence with the approved-contract statement plus the ADR-013 Decision Detail 19 pointer, keeping the page's paragraph structure and reason/gate tables unchanged: this page stays the health-contract owner and the ADR stays the decision owner.

## Alternatives considered
- N/A: single-sentence replacement fixed by the frozen Plan row; no alternative page structure was proposed.

## Implementation
### Target file
`docs/24_eventbus/eventbus_10_health_endpoint.md`

### Procedure
1. Replace the final sentence of the expired-grants paragraph (`docs/24_eventbus/eventbus_10_health_endpoint.md:42`) — "ADR-013 defines the sweep and the retention of the previous generation on a failed build; neither ADR-013 nor ADR-006 states whether a failing sweep must make the service not ready. The readiness rule for sweep failure below is the implemented behavior, not an approved fail-open or fail-closed rule." — with the approved contract: ADR-013 Decision Detail 19 approves this rule — a failing cycle adds `authz_sweep_failing` (HTTP 503) without changing `liveness` or `readiness`, a stopped task (`authz_sweep_task_stopped`) fails `liveness` and the deployment gate, and sustained `authz_sweep_failing` is an actionable monitoring condition.
2. Confirm the paragraph's earlier sentences and the `authz_sweep_task_stopped` / `authz_sweep_failing` reason rows (`:52-53`) remain consistent with the new wording; change nothing else on the page.

### Method
Sentence-level replacement; terminology mirrors the seq 01 ADR detail (generation in force, next successful cycle, restart, liveness/readiness).

### Details
- No heading, table, or code-fence changes (`tools/check_docs_structure.py` and `tools/check_docs_quality.py` constraints on the page stay satisfied).
- The replacement must not introduce a numeric default for `authz_sweep_interval_seconds` / `authz_max_ttl_seconds` as normative text; the page's configuration wording stays owned by `docs/24_eventbus/eventbus_07_configuration-and-operations.md`.

## Compatibility considerations
- Cross-check partners: `docs/24_eventbus/eventbus_06_observability-metrics-and-monitoring.md` (already matches the approved rule, no edit) and the seq 01 ADR (same release unit). `tests/eventbus/test_eventbus_health.py` (row 4, own document `implementations/20261211-091833_04_tests_eventbus_test_eventbus_health.py.md`) is the validation partner for the tier booleans.

## Security considerations
- N/A for wording: the page describes the approved bounded fail-open; no runtime behavior changes on this page's contract (REQ-004 keeps `scripts/` byte-identical).

## Rollback considerations
- Revert the commit together with the seq 01 document (release unit): the old wording remains true only while the ADR detail is absent.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; no "unapproved rule" wording remains and the ADR pointer resolves |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- The page no longer describes the sweep-failure readiness rule as unapproved, cites ADR-013 Decision Detail 19, and the reason/gate tables are unchanged (`AC-2`).

## Out of Scope
- The ADR amendment itself (seq 01 document); the tier-assertion tests (seq 04 document); the reason and gate tables.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the unapproved-rule sentence per Procedure 1-2 | Completed | 20261211-105747 | 20261211-105747 | Land with seq 01 as one release unit unapproved-rule sentence replaced with ADR-013 Detail 19 contract; reason/gate tables unchanged |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-105747 | 20261211-105942 | check_docs_* exit 0; gates Pass; archival at end of release unit |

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
- **Requirement ID**: `REQ-002` (health page carries the approved contract)
- **Source issue**: `issues/20261209-110029_evbc002_authz-ttl-readiness-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091833
- **Related target files**: `docs/24_eventbus/eventbus_10_health_endpoint.md`

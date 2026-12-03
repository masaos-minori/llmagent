## Goal

Create the one capacity vocabulary every layer reads: metric names, `CapacityLevel` (new), the severity-direction rule, the unit contract, `classify()` (new), and the revalidation state tracker (REQ-001 single vocabulary owner, REQ-002 absolute-unit contract, REQ-008 revalidation, REQ-009 integrity).

## Scope
**Release unit**: N/A: not part of a release unit

- Only this module: names, levels, direction rule, classification, revalidation state.
- Thresholds, measurement, admission, and readiness mapping are later Plan rows and are not defined here.

## Assumptions
- `shared` stays a pure leaf: no I/O, no logging, no import from `db`, `rag`, `agent`, `mcp_servers`, or `eventbus`.
- Measurements and the integrity condition are supplied by the caller, so the module reads no configuration file.
- Numeric defaults stay unconfirmed (UNK-01); this module fixes names and direction, not values.

## Design decisions
- `shared` is the only layer every other layer may import (`rules/env.md` Architecture, `lint-imports` 10 contracts KEPT), so the vocabulary owner must sit here; precedent `scripts/shared/mcp_health_contract.py`.
- `classify()` (new) is a pure function of value, warning, critical, and direction, with no state, so every layer gets the same answer from the same input.
- Revalidation is a separate tracker object, not part of `classify()` (new): classification stays stateless while REQ-008 requires two consecutive normal samples plus one integrity confirmation.
- A threshold of `None` assigns no level, which is what keeps an unconfigured metric from forcing `critical`.

## Alternatives considered
- A `config/capacity.toml` shared file — rejected: configuration isolation confines each process to its own file, and the Plan forbids it.
- `scripts/db/config.py` as the vocabulary owner — rejected: `eventbus` cannot import `db`, and `eventbus` already uses these metric names.
- `scripts/db/helper.py` — rejected: it would become the generic capacity gate ADR-008 DD-25 prohibits.

## Implementation
### Target file
`scripts/shared/capacity_metrics.py` (created by Step 1)
### Procedure
- Define the metric-name set: db size, WAL size, free disk, growth rate, backup age, retention lag, integrity state.
- Define `CapacityLevel` (new) with `ok`, `warning`, `critical` and the direction rule as a per-metric property.
- Add `classify()` (new) and the revalidation tracker (new) with the two-consecutive-samples rule.
### Method
- Module-level constants plus pure functions; `CapacityLevel` (new) as a `StrEnum` so the levels print as the strings the health body reports.
- The tracker holds consecutive-sample counts and an integrity confirmation flag; it exposes no I/O.
### Details
- Direction: high-water metrics warn below critical; free disk warns above critical (less free space is worse), matching the documented EventBus direction.
- The direction rule is exposed as `check_pair_direction()` (new) so the callers in Plan rows 3, 5, and 32 apply the same definition instead of restating the comparison; the vocabulary is unusable as a single owner without it.
- One quantity per metric: free disk is measured in MB only, so no filesystem-usage percentage exists in this vocabulary.
- Integrity failure is `critical` immediately, bypassing the revalidation counts.

### Companion test files
- `tests/shared/test_capacity_metrics.py` (created by Step 2)
  - Procedure: add cases for the metric-name set, the direction rule in both directions, classification, unit normalization, the two-consecutive-samples revalidation rule, and an unconfigured metric that assigns no level.
  - Validation: `uv run pytest tests/shared/test_capacity_metrics.py` reports the cases passing.

## Compatibility considerations
- `WARNING_FRACTION = 0.8` in `scripts/shared/mcp_dedup_metrics.py` becomes the shared default warning fraction, so the new module must express warning as a fraction of a configured threshold without changing dedup behavior.
- Existing EventBus keys and units are not modified; the names here must stay compatible with `scripts/eventbus/config.py`.

## Security considerations
- No I/O and no configuration read; the module cannot widen a trust boundary. Values come from the caller's already-validated configuration.

## Rollback considerations
- Revert the commit: no importer exists before Phase 3 adds the collector, so the module can be removed alone.

## Validation plan
- `uv run pytest tests/shared/test_capacity_metrics.py`
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports` (the new module must import no layer module)
- `uv run python tools/check_module_size.py` — stay under the 32768-byte limit

## Completion criteria
- Metric names, levels, direction rule, unit contract, `classify()` (new), and the revalidation tracker are defined once and read by the tests.
- A direction violation and an unconfigured threshold are both provable outcomes.

## Out of Scope
- Per-store thresholds, the measurement collector, write admission, readiness mapping, and documentation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-201651 | 20261203-203243 | Files: scripts/shared/capacity_metrics.py (new). Correction applied to the doc: the direction rule is exported as check_pair_direction(), the single definition rows 3, 5, 32 call. Verified: no layer import, pure leaf. |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_capacity_metrics.py`) | Completed | 20261203-201651 | 20261203-203243 | tests/shared/test_capacity_metrics.py (new), 23 cases pass, including the direction-rule rejection through check_pair_direction (INV-23 evidence). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-014900 | 20261204-014900 | ruff/mypy/lint-imports/bandit/module-size/test-taxonomy pass; end-of-batch full-suite run pending. |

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
- **Requirement ID**: `REQ-001` (single capacity vocabulary owner), `REQ-002` (one unit contract), `REQ-008` (revalidation before critical returns to normal), `REQ-009` (integrity failure is critical)
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/capacity_metrics.py`, `tests/shared/test_capacity_metrics.py`

## Goal

Add an adapter that maps the dedup module's existing status to the shared capacity level, with no change to its recorded behavior (REQ-001, REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/mcp_dedup_metrics.py`.

## Assumptions
- The three `dedup` keys stay operator-supplied with no default (U-1) and stay unregistered in the config-ownership manifest, so no registry entry is added.
- The keys remain excluded from `_config_fingerprint` (D-5), which lives in `scripts/shared/mcp_dedup_config.py`, a reference file this document does not modify.

## Design decisions
- Only an adapter is added: `WARNING_FRACTION = 0.8` becomes the shared default warning fraction, so the adapter calls the shared `classify()` with warning at 0.8 of the configured threshold and critical at the threshold.
- A `None` threshold stays unconfigured and assigns no level, which is what keeps operator-supplied values from producing a level.
- The computed status remains report-only and never gates store or dispatcher behavior, and `scripts/mcp_servers/dedup_gate.py` is unchanged, so the retry-class fail-open/fail-closed behavior is preserved.

## Alternatives considered
- Replacing the module's own status values with the shared levels — rejected: the recorded decision D-6 keeps the status report-only, and replacing it would make a report a gate.
- Registering the dedup keys in the field registry — rejected: the Plan keeps them outside the manifest scope.

## Implementation
### Target file
`scripts/shared/mcp_dedup_metrics.py`
### Procedure
- Change `_metric_status` to return the shared level through the adapter, keeping the module's existing output shape.
- Keep `WARNING_FRACTION = 0.8` as the value the shared default warning fraction reads.
### Method
- The adapter is a call to the shared vocabulary; no measurement, no threshold, and no gating decision is added here.
- The import direction stays inside the `shared` layer, so no import contract changes.
### Details
- `collect_dedup_metrics` keeps its current complexity (B(6)), so no exemption is needed.

### Companion test files
- `tests/shared/test_mcp_dedup_metrics.py`
  - Procedure: add non-regression cases that `None` thresholds assign no level, the status does not gate, and retryability is untouched.
  - Validation: `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_mcp_dispatch.py` reports the cases passing.

## Compatibility considerations
- The module has 1 importer; the adapter changes the value's type only, not the reported shape, so the caller's output is unchanged.
- `tests/mcp_servers/test_shipped_dedup_config.py` compares the dedup table across the shipped MCP configuration files and must keep passing.

## Security considerations
- No new boundary; behavior is report-only as before.

## Rollback considerations
- Revert the commit; the adapter has no consumer before the health mapping lands.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_mcp_dispatch.py tests/mcp_servers/test_shipped_dedup_config.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- Dedup reports the shared level while remaining report-only, with unconfigured thresholds and retry-class behavior unchanged (AC-4).

## Out of Scope
- The dedup configuration module, the dispatcher, the gate, and the readiness mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan row 1; lands before the health mapping |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_mcp_dedup_metrics.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/mcp_dedup_metrics.py`, `tests/shared/test_mcp_dedup_metrics.py`

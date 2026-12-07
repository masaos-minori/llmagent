## Goal
- Create the capacity model the Writer samples with: a reading, the configured thresholds, the classification into `healthy`, `degraded` and `critical` with the reasons that decided it, and the bounded latency and counter window (REQ-001, REQ-002; AC-1, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/capacity.py` (new): the reading type, the thresholds type, `classify` (new), the sampling helper, and the bounded window.

## Assumptions
- The state names are the Plan's as frozen. The canonical vocabulary owned by `scripts/shared/capacity_metrics.py` is `ok`, `warning` and `critical`, its canonical unit for size metrics is MB with the unit in the key name, and it excludes the filesystem percentage as a metric; this module does not reuse it until the owner decides, recorded as an unresolved blocker in the Plan.
- Sizes are bytes of the store file and of its `-wal` sidecar; the free-space thresholds are a percentage of the filesystem that holds the data directory (the Plan's assumption).
- Verification 2026-12-07: `Thresholds` receives the configuration values, which are MB (`store_size_warning_mb` and its peers in row 3), while `os.stat` yields bytes. `classify` compares in MB, so `sample` normalizes each size reading to MB before classification; this is also the canonical unit `scripts/shared/capacity_metrics.py` uses for size metrics, so the unit contract holds even while the state names do not reuse that vocabulary.
- Latency and timeout counts are reported and decide no state, so `classify` takes them as part of the reading but never uses them.
- The module imports only the standard library and `scripts/shared/`, per the layer contract enforced by `tests/audit_store/test_package_contract.py`.
- A reading that cannot be taken classifies as `critical`, never `healthy` (the Plan's assumption), so `classify` needs an explicit unreadable case rather than a zero value.

## Design decisions
- Pure core: `classify` takes a reading and thresholds and returns the state plus the reasons, with no I/O, so AC-2's boundary tests call it directly with constructed values; the file and filesystem reads live in the sampling helper, which is the only I/O in the module.
- The worst contributing measure decides the state, so `classify` collects reasons from every measure and returns the worst one; ties name the measure that reached the state.
- The window is bounded at 256 entries as the Plan states, so a long-running Writer reports percentiles over a fixed memory cost; percentiles are computed from the sorted window on demand.

## Alternatives considered
- Reuse `scripts/shared/capacity_metrics.py` `classify()` and `CapacityLevel`: rejected for this procedure because the Plan's states and units differ; recorded as a blocker, and the choice is mechanical once the owner decides.
- Read the thresholds through `scripts/db/config.py`: rejected, `audit.sqlite` has no `DbConfig` path key and the Writer owns its own configuration file.

## Implementation
### Target file
`scripts/audit_store/capacity.py` (new)
### Procedure
- Define the reading as a dataclass `Reading` (new) with the store size, the WAL size, the free and total filesystem space, the queue depth, the last commit time, the latency percentiles, and the timeout and busy counts, each `None` when the sample could not take it.
- Define `Thresholds` (new) with the approved pairs: free space 20 and 5 percent, store size 1 GiB and 4 GiB, WAL size 64 MiB and 256 MiB, passed in from the configuration row, not read here.
- Define the state constants `STATE_HEALTHY` (new), `STATE_DEGRADED` (new) and `STATE_CRITICAL` (new) as the three strings the Plan names.
- Define `classify` (new): for each measure compare the reading with its pair, take the worst level, and return the state with the reason strings naming the measure and the value that decided it; a `None` measure for a size or free-space reading contributes the critical reason.
- Define `sample` (new): `os.stat` on the store file and its `-wal` sidecar, `shutil.disk_usage` on the data directory, and the caller-supplied queue depth, last commit time and window; returns a `Reading` (new) whose size fields are MB, converted from the byte readings as stated in Assumptions.
- Define `Window` (new): appends one latency, keeps at most 256, counts timeouts and busy replies, and returns the percentiles for p50, p95 and p99.
### Method
- Standard library only; `typing` annotations throughout, matching the style of `scripts/audit_store/writer_config.py`.
### Details
- The module logs nothing, so the server owns the logging and the sampling task lifetime.
- Percentiles are computed from the window's sorted copy; an empty window returns `None` for each percentile rather than zero.

### Companion test files
- `tests/audit_store/test_capacity.py` (new)
  - Procedure: one case per measure at each boundary and just inside it, a case for the worst measure winning, a case for an unreadable reading, a case for the empty window and the 257th entry, and a case that latency and timeout counts change no state.
  - Validation: `uv run pytest tests/audit_store/test_capacity.py -q` passes.

## Compatibility considerations
- The server row is the only consumer, so the shape of `Reading` (new) and `Thresholds` (new) is a contract only inside the Writer process.
- `bandit` must report no new finding: `os.stat` and `shutil.disk_usage` on a configured path are not shell or subprocess use.

## Security considerations
- The readings are reported through `status`; keep only sizes, counts and percentiles, and no path or identity, so AC-5 holds without a new redaction step.

## Rollback considerations
- Revert the commit; the module has no persisted state and nothing is deployed.

## Validation plan
- `uv run pytest tests/audit_store/test_capacity.py -q` — AC-2 boundaries.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` — no new finding.
- `uv run bandit -r scripts/ -c pyproject.toml` — no new finding against the Step 5 baseline.

## Completion criteria
- Every measure classifies at its boundary, the worst measure wins, an unreadable reading is `critical`, the window stays bounded at 256, and no state name outside the three the Plan states is produced.

## Out of Scope
- Running the sampler as a task, recording write latency in the worker, the refusal rule, the `status` reply and the client mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the reading, thresholds, classification, sampling helper and window | Completed | 20261207-231837 | 20261207-231837 | Reading, Thresholds, Decision, the three state constants, classify, sample and Window implemented in scripts/audit_store/capacity.py. The Step 3b unit correction is applied: sample converts the byte sizes to MB before classify, so the classification compares the reading with the MB thresholds and keeps the canonical size unit. |
| 2 | Add `tests/audit_store/test_capacity.py` per Validation plan | Completed | 20261207-231837 | 20261207-231837 | tests/audit_store/test_capacity.py: 25 cases, one per measure at each boundary and just inside it, worst measure winning, ties naming every measure, the unreadable reading, the empty window and the 257th entry, and the latency and counters changing no state. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-231837 | 20261207-231837 | ruff format and check pass; mypy clean on the new module; bandit on this file reports no finding. lint-imports runs once at the end of the batch. pytest targeted: 30 passed with the unchanged package-contract test. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The state names, units and the revalidation rule diverge from `scripts/shared/capacity_metrics.py`, which owns the canonical vocabulary; this procedure follows the frozen Plan and needs an owner decision | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the sampler records the readings) and `REQ-002` (the thresholds map readings to a state)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/capacity.py`, `tests/audit_store/test_capacity.py`

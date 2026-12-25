## Goal
- Make `resolve_store` create the new dedup store from the deployed `[dedup]` config.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Fingerprint fields.
- Schema.
- **Dependencies**: N/A: none

## Background
The store records a fingerprint of `db_path`, retention, pending timeout, lease and attempts; servers refuse a different one (`identity_mismatch`).

## Problem
- `resolve_store(db_path)` builds `DedupStore(str(resolved))` without a config, so `_effective_config` uses default retention and pending timeout.
- Reproduced with `lease_seconds = 60`: after `resolve_store`, `open_dedup_store` raises `identity_mismatch`, and a second `resolve_store` refuses with `healthy`.
- The `identity_mismatch` message in `_classify_existing` tells the operator to use `resolve_store`, while `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` says to correct the config instead.

## Reason for Change
The recovery runbook leaves such a deployment unable to start side-effecting tools. The shipped config files use the defaults, so it is latent today.

## Implementation Intent
Let resolution take the validated `DedupStoreConfig` and use it for the new store; make the refusal message match db_09.

## Requirements
- `REQ-001`: `resolve_store(config: DedupStoreConfig)` creates every new store with that config, and still refuses a healthy or config-drifted store.
- `REQ-002`: The `identity_mismatch` message tells the operator to correct the `[dedup]` values, not to run `resolve_store`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | Modify `resolve_store` and the `identity_mismatch` message. | New store is stamped with default values. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/shared/mcp_dedup.py` `resolve_store`, `DedupStore(str(resolved))` (checked in Step 2) | `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py` | Verified |
| `tests/shared/test_mcp_dedup_identity.py` | Modify: pass a config; add non-default and drift cases. | Signature change. | REQ-001 / AC-1 | `tests/shared/test_mcp_dedup_identity.py` `resolve_store(path)` (checked in Step 3) | itself | Verified |
| `tests/shared/test_execution_snapshot.py` | Modify the `resolve_store` call. | Signature change. | REQ-001 / AC-1 | `tests/shared/test_execution_snapshot.py` `resolve_store(store_path)` (checked in Step 3) | itself | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify the operator runbook call. | Signature change. | REQ-001 / AC-1 | `docs/41_db/db_08_active_databases.md` `resolve_store(db_path)` (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup_config.py` | `_config_fingerprint` fields. | REQ-001 |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Already states that `identity_mismatch` is corrected in config. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): With non-default values, resolve then open succeeds; a healthy store and a drifted config are refused.
- `AC-2` (`REQ-002`): The message names the `[dedup]` config and not `resolve_store`.

## Tests
- `REQ-001`: With non-default values, resolve then open succeeds; a healthy store and a drifted config are refused.
- `REQ-002`: The message names the `[dedup]` config and not `resolve_store`.

## Documentation Impact
Runbook in db_08: how to load and pass the config.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_identity.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_execution_snapshot.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B (4 files).
- Decision (owner item): the config is required and replaces `db_path`, so the two cannot disagree (no production caller: `rg resolve_store scripts tools deploy`). The probe opens with the config, so a first initialization is stamped correctly. It re-raises `identity_mismatch` before any archive step; that store was refused before as `healthy` and stays refused. All other refusal states are classified before the fingerprint check or after it passes.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `docs/41_db/db_08_active_databases.md` (REQ-001).
3. **Phase 3**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared tests/mcp_servers tests/integration/test_call_state_matrix_across_processes.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Passing the config to the probe turns a drifted config into a resolvable state. → **Mitigation**: Re-raise `identity_mismatch`; a test pins that the file is not archived.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-220045 |  |
| 2 | Phase 2 | Completed | — | 20261225-220045 |  |
| 3 | Phase 3 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-215640_01_scripts_shared_mcp_dedup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-215640_04_docs_41_db_db_08_active_databases.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_dedupres001_resolve-dedup-with-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-215633
- **Evidence revision**: f5e863bba4ee1d29d8bf25bc830c1209303b9b30
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py`, `docs/41_db/db_08_active_databases.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/mcp_dedup.py` | 1 | AC-1, AC-2 | `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/mcp_dedup.py` | 1 | AC-1, AC-2 | `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_mcp_dedup_identity.py` | 1 | AC-1 | `tests/shared/test_mcp_dedup_identity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_execution_snapshot.py` | 1 | AC-1 | `tests/shared/test_execution_snapshot.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/41_db/db_08_active_databases.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-215640 -->

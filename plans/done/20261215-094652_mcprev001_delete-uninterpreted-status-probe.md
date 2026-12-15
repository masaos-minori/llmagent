## Goal
- Delete the unused `McpStatusService._get_http_status` probe so the health-body extraction block exists once, and port its two direct-call tests to the interpreted probe so `details.sandbox_backend` extraction stays covered.

## Priority
High

## Scope
- **In-Scope**: delete `_get_http_status` (`scripts/agent/services/mcp_status.py:239-283`); port the two tests of `TestGetHttpStatusSandboxBackend` to `_get_http_status_with_interpretation`.
- **Out-of-Scope**: the `cfg` typing of `_probe_single_server_with_interpretation`, the `cast()` in `_resolve_health_state`, the defensive `getattr` calls, `_probe_mcp_health_detail`, `agent/shared/health_models.py`, and the `/mcp status` renderer.
- **Dependencies**: sequencing-only. Four mcprev items (001, 003, 007, 008) edit `scripts/agent/services/mcp_status.py`; this Plan lands first so the later edits are smaller. N/A for any blocking dependency.

## Background
`McpStatusService` carries two probes of the same endpoint. `_get_http_status` (five-tuple) has no production caller; `_get_http_status_with_interpretation` (ten-tuple) is the only one used, via `_probe_single_server_with_interpretation` from `probe_all`. The body-extraction block (sandbox backend and reason/message) is copied verbatim in both.

## Problem
A change to how `details.sandbox_backend` or `reason`/`message` is read must be applied twice, and the only tests of the extraction block call the dead variant. Adversarial verification against the tree found one correction to the Issue: the Issue asks to confirm that an equivalent assertion already exists on the interpreted path. It does not. `sandbox_backend` appears in `tests/agent/services/test_agent_mcp_status.py` only inside the two tests of the dead variant (`:92-150`), and no other test calls `_get_http_status_with_interpretation`. Deleting the two tests would therefore remove the only coverage of the user-visible `/mcp status` sandbox value, so the tests must be ported, not dropped.

## Reason for Change
Removes about 45 lines of dead duplication and shrinks the file that three sibling items also edit.

## Implementation Intent
Delete rather than wrap (the Issue's preferred option; no caller, comment, or document states a planned use of a narrow probe). Re-point the two tests at the interpreted probe and assert the same values from the ten-tuple (`availability` at index 0, `sandbox` at index 1).

## Requirements
- `REQ-001`: Delete `McpStatusService._get_http_status`; `rg -n "_get_http_status\b" scripts tests` returns no match.
- `REQ-002`: Keep `_get_http_status_with_interpretation` behavior unchanged (ten-element tuple, `NO_URL` early return, `interpret_health_body` handling, effective `health_timeout` pass-through).
- `REQ-003`: Keep sandbox-backend coverage: the two tests call `_get_http_status_with_interpretation` and assert `McpAvailability.OK` plus `"firejail"` / `""`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/services/test_agent_mcp_status.py` | Modify | Re-point the two sandbox tests and the docstring at `_get_http_status_with_interpretation` | REQ-003; AC-2 | `tests/agent/services/test_agent_mcp_status.py:93,117,148` call the dead variant; no other test mentions `sandbox_backend` for the status service (checked in Step 2) | itself | Verified |
| `scripts/agent/services/mcp_status.py` | Modify | Delete the `_get_http_status` method | REQ-001, REQ-002; AC-1, AC-3 | `scripts/agent/services/mcp_status.py:239-283` defines it; `rg -n "_get_http_status\b" scripts tests` finds no production caller (checked in Step 3) | `tests/agent/services/test_agent_mcp_status.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_health.py` | Owns `_probe_mcp_health_detail`, which both probes call | REQ-002 |
| `scripts/agent/shared/health_models.py` | Owns `interpret_health_body`, the only body interpreter | REQ-002 |
| `registry/manifests/agent_api.yaml` | Lists only the `McpStatusService` class, no private method | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "_get_http_status\b" scripts tests` returns no match (REQ-001).
- AC-2: the two ported tests pass against `_get_http_status_with_interpretation` and assert the same availability and sandbox values (REQ-003).
- AC-3: `uv run mypy scripts/agent/services`, `uv run ruff check scripts/agent/services` pass with no new `type: ignore`; `uv run python tools/check_module_size.py` stays ALL OK (REQ-001, REQ-002).

## Tests
- Port, not delete: `test_reads_sandbox_backend_from_details` and `test_returns_empty_when_sandbox_backend_missing_from_details` use the same fake client and assert indexes 0 and 1 of the ten-tuple (REQ-003).
- `uv run pytest tests/agent/services/test_agent_mcp_status.py`, then `tests/agent/services`, then `tests/agent` (REQ-001, REQ-002).

## Documentation Impact
N/A: `rg -n "_get_http_status" docs registry` matches nothing and the manifest lists only the class, so no `docs/*.md` or manifest edit is required (REQ-001).

## Assumptions
- Deletion is preferred over a thin wrapper because no caller or document states a planned narrow probe.
- The fake client in the two tests satisfies `_probe_mcp_health_detail`'s interface identically for both variants, since both call it with the same arguments.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans that edit it (uninterpreted probe deletion, `cfg` typing, redundant cast, lifecycle getattr) was judged compatible in Step 8b: each changes a distinct function or import name and none contradicts another; only the shared `typing` import line needs a re-read by whichever lands later.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a narrow readiness probe is planned | No caller, comment, or document states it | Maintainer confirms at implementation review; reintroduce as a wrapper over the interpreted probe if needed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_agent_mcp_status.py` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Path A (2 files, no public interface, no schema). Evidence checked in Step 3: `_get_http_status` is private (underscore), the manifest lists only the class, and `McpStatusService` has one importer path through `probe_all`. Consumer scan not needed: a private method with no non-test caller.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_get_http_status` C (11), `_get_http_status_with_interpretation` C (13), `_probe_single_server_with_interpretation` C (20); `vulture --min-confidence 80` exit 0 with the target scanned; `bandit -c pyproject.toml` reports one pre-existing B110 at `scripts/agent/services/mcp_status.py:363`, out of scope. diff-cover: this change only deletes lines in `scripts/`, so the changed-line set has nothing to cover; the Plan keeps the 90% threshold of `rules/toolchain.md` section 7 and the implementation phase reads the number.

## Implementation steps
1. **Phase 1: Port the tests**
   - [ ] Re-point both tests and the docstring at `_get_http_status_with_interpretation` and assert indexes 0 and 1 of the ten-tuple; run them green while the dead variant still exists (REQ-003; `tests/agent/services/test_agent_mcp_status.py`)
2. **Phase 2: Delete the dead probe**
   - [ ] Delete `_get_http_status` (REQ-001, REQ-002; `scripts/agent/services/mcp_status.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/services/test_agent_mcp_status.py` | Unit | `uv run pytest tests/agent/services/test_agent_mcp_status.py` | Pass, before and after the deletion |
| `scripts/agent/services/` | Unit, then wider | `uv run pytest tests/agent/services` then `uv run pytest tests/agent` | Pass |
| `scripts/agent/services/mcp_status.py` | Static | `uv run ruff check scripts/agent/services`; `uv run mypy scripts/agent/services` | Clean, no new suppression |
| `scripts/agent/services/mcp_status.py` | Gate | `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | ALL OK; no drift |

## Risks
- **Risk**: deleting the method first would drop the only sandbox-backend coverage → **Mitigation**: Phase 1 ports the tests and runs them green before Phase 2.
- **Risk**: the ported tests index the wrong tuple element → **Mitigation**: assert `availability` and `sandbox` by name-unpacking all ten elements, as the originals unpack five.
- **Risk**: other mcprev items edit the same file concurrently → **Mitigation**: land one at a time; this Plan has no overlapping lines with them.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: port the two sandbox tests to the interpreted probe (row 1) | Completed | — | — | two sandbox tests ported to the interpreted probe, ran green before the deletion; node ids unchanged; finding recorded in the procedure: the naming sentence is a test docstring, the class has no docstring. |
| 2 | Phase 2: delete `_get_http_status` (row 2) | Completed | — | — | 49-line dead probe block deleted; interpreted probe byte-unchanged; rg scan clean; imports remain used. |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision verification green per procedure Step 3 (file 31, services 768, agent 5711, ruff, mypy, size, reference check, gates, full filtered suite 19,718 passed 1 skipped). Deploy hand-off: no deploy executed in the memo3 cycle; the scripts/ change is committed for the next deploy sync, the user's decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-100921_02_scripts_agent_services_mcp_status.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-094652
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/services/test_agent_mcp_status.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Testing Expectations; Step 2 found no interpreted-path sandbox test | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-001 | Issue Summary; `_get_http_status` has no caller (rg, Step 3) | `scripts/agent/services/mcp_status.py` | 2 | AC-1, AC-3 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints; interpreted probe unchanged | `scripts/agent/services/mcp_status.py` | 2 | AC-1, AC-3 | `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-100921 -->

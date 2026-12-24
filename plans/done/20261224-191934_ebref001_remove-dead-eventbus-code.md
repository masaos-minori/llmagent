## Goal
- Event Bus carries no unused helper, write-only counter, or compatibility parameter.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `reset_window_state()`, the three test-read accessors, and delivery, retention, and authorization behavior.
- **Dependencies**: N/A: none

## Background
A symbol scan of `scripts/eventbus` found helpers that production never references.

## Problem
`unauthorized_response`, `app_get_broker`, `_OPTIONAL_CONFIG_KEYS`, the DB user counter, the `app` parameter are dead, and `_build_dlq_record` is bypassed by two inline copies.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete the dead items and call the builder from both sites.

## Requirements
- `REQ-001`: The unused helpers, counter, and parameter are gone.
- `REQ-002`: Both DLQ record sites use `_build_dlq_record()` with identical output.
- `REQ-003`: The reference document matches.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/auth.py` | Delete `unauthorized_response` | No caller | REQ-001 | `def unauthorized_response(` (checked in Step 3) | N/A | Verified |
| `scripts/eventbus/route_helpers.py` | Delete `app_get_broker` and the counter calls | No caller and write-only counter | REQ-001 | `def app_get_broker`, `bump_active_db_user()` (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/config.py` | Delete `_OPTIONAL_CONFIG_KEYS` | No reader | REQ-001 | `_OPTIONAL_CONFIG_KEYS = ` (checked in Step 3) | N/A | Verified |
| `scripts/eventbus/dlq.py` | Modify the two record sites | They duplicate the unused builder | REQ-002 | `def _build_dlq_record(` and two `DlqEventRecord(` calls that pass `dlq_at=row["dlq_at"]` (checked in Step 3) | `tests/eventbus/test_eventbus_dlq_outbox.py` | Verified |
| `scripts/eventbus/db_conn.py` | Delete the DB user counter | Never read in production | REQ-001 | `_active_db_users = 0` (checked in Step 3) | `tests/eventbus` | Verified |
| `scripts/eventbus/authz_ttl.py` | Delete the `app` parameter | Kept only for compatibility | REQ-001 | `def sweep_expired_authorizations(app, clock)` (checked in Step 3) | `tests/eventbus/test_authz_generation_ttl.py` | Verified |
| `tests/eventbus/conftest.py` | Modify tests of removed or moved names | It saves the counter | REQ-001 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/deploy/test_setup_services_eventbus.py` | Modify tests of removed or moved names | It monkeypatches the counter | REQ-001 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/eventbus/test_authz_generation_ttl.py` | Modify tests of removed or moved names | It passes `app` | REQ-001 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify the affected statements | It lists removed functions | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/authz_ttl.py` | Sweep loop that passes `app` | REQ-001 |
| `scripts/eventbus/models.py` | `DlqEventRecord` fields | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'unauthorized_response|app_get_broker|_OPTIONAL_CONFIG_KEYS|active_db_user' scripts/eventbus` finds nothing and tests pass.
- `AC-2` (`REQ-002`): DLQ reconcile and rebuild tests pass.
- `AC-3` (`REQ-003`): The removed rows are absent from `eventbus_08_reference_api.md`.

## Tests
- `REQ-001`: TTL sweep tests with the new signature.
- `REQ-002`: DLQ outbox tests.
- `REQ-003`: Validation gates for documents.

## Documentation Impact
Update `eventbus_08_reference_api.md`.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/auth.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/route_helpers.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/config.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/dlq.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/db_conn.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/eventbus/authz_ttl.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/eventbus/conftest.py` | Modify | Low | N/A | N/A | None |
| `tests/deploy/test_setup_services_eventbus.py` | Modify | Low | N/A | N/A | None |
| `tests/eventbus/test_authz_generation_ttl.py` | Modify | Low | N/A | N/A | None |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Low | N/A | N/A | None |

## Design
Shutdown decides connection closing without the counter: no production code reads `_active_db_users`.

## Implementation steps
1. **Phase 1: Production**
   - [ ] Delete `unauthorized_response` (`scripts/eventbus/auth.py`; REQ-001)
   - [ ] Delete `app_get_broker` and the counter calls (`scripts/eventbus/route_helpers.py`; REQ-001)
   - [ ] Delete `_OPTIONAL_CONFIG_KEYS` (`scripts/eventbus/config.py`; REQ-001)
   - [ ] Modify the two record sites (`scripts/eventbus/dlq.py`; REQ-002)
   - [ ] Delete the DB user counter (`scripts/eventbus/db_conn.py`; REQ-001)
   - [ ] Delete the `app` parameter (`scripts/eventbus/authz_ttl.py`; REQ-001)
2. **Phase 2: Tests**
   - [ ] Modify tests of removed or moved names (`tests/eventbus/conftest.py`; REQ-001)
   - [ ] Modify tests of removed or moved names (`tests/deploy/test_setup_services_eventbus.py`; REQ-001)
   - [ ] Modify tests of removed or moved names (`tests/eventbus/test_authz_generation_ttl.py`; REQ-001)
3. **Phase 3: Documents**
   - [ ] Modify the affected statements (`docs/24_eventbus/eventbus_08_reference_api.md`; REQ-003)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: eventbus-dead-code | **Phases**: 1, 2 | **Reason**: tests use the removed names

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/eventbus tests/deploy/test_setup_services_eventbus.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: The builder differs from an inline copy → **Mitigation**: compare field by field before replacing; keep the inline code if any field differs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Production | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192332_01_scripts_eventbus_auth.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_02_scripts_eventbus_route_helpers.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_03_scripts_eventbus_config.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_04_scripts_eventbus_dlq.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_05_scripts_eventbus_db_conn.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_06_scripts_eventbus_authz_ttl.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192332_07_tests_eventbus_conftest.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192332_08_tests_deploy_test_setup_services_eventbus.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192332_09_tests_eventbus_test_authz_generation_ttl.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192332_10_docs_24_eventbus_eventbus_08_reference_api.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191435_ebref001_remove-dead-eventbus-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191934
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/eventbus/auth.py`, `scripts/eventbus/route_helpers.py`, `scripts/eventbus/config.py`, `scripts/eventbus/dlq.py`, `scripts/eventbus/db_conn.py`, `scripts/eventbus/authz_ttl.py`, `tests/eventbus/conftest.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/eventbus/test_authz_generation_ttl.py`, `docs/24_eventbus/eventbus_08_reference_api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/eventbus/auth.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/route_helpers.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/config.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/eventbus/dlq.py` | 1 | AC-2 | `tests/eventbus/test_eventbus_dlq_outbox.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/db_conn.py` | 1 | AC-1 | `tests/eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/eventbus/authz_ttl.py` | 1 | AC-1 | `tests/eventbus/test_authz_generation_ttl.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/conftest.py` | 2 | AC-1 | `tests/eventbus/conftest.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/deploy/test_setup_services_eventbus.py` | 2 | AC-1 | `tests/deploy/test_setup_services_eventbus.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/eventbus/test_authz_generation_ttl.py` | 2 | AC-1 | `tests/eventbus/test_authz_generation_ttl.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/24_eventbus/eventbus_08_reference_api.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192332 -->

## Goal
- Pin the two members of `scripts/shared/mcp_health_contract.py` that turn a parsed health body
  into the prerequisite mapping the readiness gate reads (`result_from_capability_state`,
  `prerequisites_from_report`), so a regression in that mapping fails a test instead of changing a
  production readiness verdict unnoticed.

## Priority
High

## Scope
- **In-Scope**: direct unit pins for the two members and their documented branches, in the module's
  existing test home.
- **Out-of-Scope**: changing the readiness derivation or the vocabularies; adding an integration test
  that starts real MCP servers; changing `scripts/agent/services/mcp_health.py` or
  `scripts/agent/http_lifecycle_health_checker.py`.
- **Dependencies**: N/A: none.

## Background
`scripts/shared/mcp_health_contract.py` is the shared contract that turns a server's parsed health
body into the readiness derivation the agent acts on. `readiness_from_report` (line 456) is the
entry point production callers use: `scripts/agent/http_lifecycle_health_checker.py:105` gates a
lifecycle decision on `readiness_from_report(report, required_capability).proven(...)`, and
`scripts/agent/services/mcp_health.py:236` and `scripts/agent/services/mcp_status.py:70` read the
same derivation. `readiness_from_report` builds its prerequisite mapping through
`prerequisites_from_report` (line 396), which reads each capability entry through
`result_from_capability_state` (line 365).

Re-verification at HEAD `b85a53c50` (2026-12-24, before the procedures were created): commit `aab8774d2` added an `__all__` list (35 lines, which already exports both members) to `scripts/shared/mcp_health_contract.py` and changed `rules/toolchain.md` and `tools/check_test_taxonomy.py`; the members' behavior is unchanged, so the cited line numbers below were shifted to the current file (the members are now at `:365` and `:396`). Both known failures of UNK-01 were reproduced at this HEAD (`uv run pytest` on the two node ids: `2 failed`).

Adversarial verification at HEAD `55e91d2a4` (2026-12-24):
- Confirmed: `rg -c 'result_from_capability_state|prerequisites_from_report' tests/` reports no file;
  the member definitions are at `:365` and `:396`; `PREREQUISITE_STATUS_BY_STATE` is at `:234`.
- Confirmed: peers are pinned — `parse_health_body` 69 references, `derive_readiness` 28,
  `prerequisite_result` 22 across `tests/`; the test home holds 19 `parse_health_body` references.
- Missed by the Issue: the `--fail-under=90` diff-cover criterion is vacuous for this diff, because
  `rules/toolchain.md` section 7 measures coverage only for changed lines under `scripts/` and this
  Plan changes none (AC-7).
- Added by verification: the mapping has three `required_capability` outcomes and a legacy-body branch
  (`:428`, `:446`) the Issue does not list; both are pinned (`REQ-002`).

## Problem
The two members have no test reference: `rg -c 'result_from_capability_state|prerequisites_from_report'
tests/` reports no file. The uncovered logic decides a prerequisite's status and reason code.
`result_from_capability_state` maps a capability state to a prerequisite status through
`PREREQUISITE_STATUS_BY_STATE` (`:234`: ok -> OK, degraded -> WARNING, unavailable -> FAILED), raises
`ValueError` for a state outside the capability vocabulary (`:384`) or a code outside the closed
reason-code vocabulary, and substitutes `REASON_OK` or `REASON_CAPABILITY_UNAVAILABLE` for an entry
that carries none (`:385-390`). `prerequisites_from_report` decides which entries become results
(`:418-427`), supplies `audit_writer_readiness` from the audit-availability field (`:446-452`), and
inserts the caller's `required_capability` (`:428-443`). A regression here changes a readiness verdict,
which changes what the agent treats as a usable server.

## Reason for Change
This is the highest-leverage coverage gap in the shared contract: the module's other members are
covered, and the two uncovered ones sit between a server's body and a production gating decision.

## Implementation Intent
Pin each member directly in the module's existing test home, the way its peers are pinned: a state ->
status table read, the two `ValueError` refusals named in the docstring, the default reason code for a
code-less entry, and the `required_capability` insertion path. The pins assert values, not that a
helper ran, and they read the module's own constants rather than a copied list.

## Requirements
- `REQ-001`: Pin `result_from_capability_state`: each capability state and the status
  `PREREQUISITE_STATUS_BY_STATE` gives it, an unknown state raising `ValueError` whose message names
  the state, a reason code outside the closed vocabulary raising `ValueError`, the default code applied
  to a code-less entry, and the code an entry names being kept.
- `REQ-002`: Pin `prerequisites_from_report`: a parsed report with several capability entries becomes
  the expected mapping, a capability name outside `READINESS_PREREQUISITE_NAMES` is left out, the
  audit-availability field supplies `audit_writer_readiness`, and the `required_capability` argument
  produces the entry the derivation later reads in each of its three outcomes (carried entry, absent
  entry, legacy body).
- `REQ-003`: Assert through the module's own constants and vocabulary sets, with no hand-copied code
  list and no mocks.
- `REQ-004`: Add the coverage without changing the module, its consumers, or its documentation.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/shared/test_mcp_health_contract.py` | Modify the module's test home: extend its import block and add the pin classes for the two members after `TestAuditAvailabilityField`. | The file pins the module's peers (19 `parse_health_body` references) yet names neither `result_from_capability_state` nor `prerequisites_from_report`, so the state-to-status mapping is unpinned. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `AC-1`, `AC-2`, `AC-4`, `AC-5` | `tests/shared/test_mcp_health_contract.py`:6 imports `prerequisite_result` but not `result_from_capability_state` or `prerequisites_from_report`; :250 `class TestDerivationShape`; :345 `class TestAuditAvailabilityField`; `rg -c 'result_from_capability_state\|prerequisites_from_report' tests/` reports no file (checked in Step 2) | itself | Verified |

### Direct route details
- `tests/shared/test_mcp_health_contract.py`: location: two new classes after
  `TestAuditAvailabilityField` (`:345`), with `result_from_capability_state`,
  `prerequisites_from_report`, and `PREREQUISITE_STATUS_BY_STATE` added to the existing
  `shared.mcp_health_contract` import block and `REASON_NOT_APPLICABLE` added to the existing
  `shared.security.result_dto` block; method: build the report with `parse_health_body` and assert
  concrete `SecurityCheckStatus` values and reason codes from the imported constants, with
  `pytest.raises(ValueError, match=...)` for the two refusals and no `patch(` call; validation:
  `uv run pytest tests/shared/test_mcp_health_contract.py -q`, then `uv run python
  tools/check_test_taxonomy.py` and `uv run python tools/check_mock_patch_targets.py`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_health_contract.py` | The members and vocabularies being pinned: `result_from_capability_state` :365, `prerequisites_from_report` :396, `PREREQUISITE_STATUS_BY_STATE` :234, `READINESS_PREREQUISITE_NAMES` :178, `readiness_from_report` :456. Read only; a failing pin is a defect finding, not a pin to adjust. | `tests/shared/test_mcp_health_contract.py`; `REQ-001`, `REQ-002` |
| `scripts/shared/security/result_dto.py` | `SecurityCheckResult` validates its own status/code pairing (`:201`, `:203`), so a pin that mixes them fails for the wrong reason; `REASON_NOT_APPLICABLE` is defined here (`:52`). | `REQ-001`, `REQ-002` |
| `tests/agent/test_mcp_health_posture.py` | Existing consumer-side coverage of the derivation; read before writing so the new pins do not restate it. | `REQ-004` |
| `tests/agent/test_http_lifecycle_health_check.py` | The lifecycle consumer whose gating decision the mapping feeds; confirms the pinned values are the ones production reads. | `REQ-002` |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | The doc that names this module's reason-code contract; read to confirm the pins do not contradict a documented statement. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -c 'result_from_capability_state' tests/shared/test_mcp_health_contract.py`
  reports a non-zero count, and a pin covers each state in `PREREQUISITE_STATUS_BY_STATE`, an unknown
  state raising `ValueError` whose message names the state, a code outside `SECURITY_REASON_CODES`
  raising `ValueError`, the default code for a code-less entry (`REASON_OK` for the `ok` state,
  `REASON_CAPABILITY_UNAVAILABLE` otherwise), and a named code being kept.
- `AC-2` (`REQ-002`): `rg -c 'prerequisites_from_report' tests/shared/test_mcp_health_contract.py`
  reports a non-zero count, and a pin covers a multi-entry report becoming the expected mapping, a
  capability name outside `READINESS_PREREQUISITE_NAMES` being left out, `audit_writer_readiness`
  being supplied from the report's audit-availability field, a declared `required_capability` the
  report carries being read through its entry, a declared `required_capability` the report does not
  carry becoming `NOT_APPLICABLE` with `REASON_NOT_APPLICABLE`, and a legacy body adding neither.
- `AC-3` (`REQ-001`, `REQ-002`): each new pin fails when the production branch it pins is mutated. The
  mutation is applied to `scripts/shared/mcp_health_contract.py` locally and reverted, never committed.
- `AC-4` (`REQ-003`): the new pins read `PREREQUISITE_STATUS_BY_STATE`, `READINESS_PREREQUISITE_NAMES`,
  `CAPABILITY_STATE_OK`, `CAPABILITY_STATE_DEGRADED`, `CAPABILITY_STATE_UNAVAILABLE`, `REASON_OK`,
  `REASON_CAPABILITY_UNAVAILABLE`, `REASON_NOT_APPLICABLE`, and `SECURITY_REASON_CODES`; no hand-copied
  code list and no `patch(` call appears in the new pins.
- `AC-5` (`REQ-004`): `uv run pytest tests/shared/test_mcp_health_contract.py -q`, `uv run pytest
  tests/shared -q`, `uv run python tools/check_test_taxonomy.py`, and `uv run python
  tools/check_mock_patch_targets.py` report no failure and no finding.
- `AC-6` (`REQ-004`): the full filtered run adds no failure beyond the two pre-existing failures
  recorded in the Validation plan.
- `AC-7` (`REQ-004`): the Plan's diff changes no `scripts/` Python file, so `rules/toolchain.md`
  section 7 runs the suite without `--cov` and skips `diff-cover`. If a pin exposes a defect and a
  `scripts/` line changes, `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`
  must reach `--fail-under=90` before that change is committed.

## Tests
- `REQ-001`: state -> status pins over `PREREQUISITE_STATUS_BY_STATE`; an unknown-state `ValueError`
  naming the state; an out-of-vocabulary code `ValueError`; the default code for a code-less entry in
  both the proven and the unproven case; a named code being kept.
- `REQ-002`: a report with several entries becoming the expected mapping; a non-prerequisite capability
  name being left out; `audit_writer_readiness` supplied from the audit-availability field and not
  overwriting an entry that already names it; the three `required_capability` outcomes; the read-only
  mapping the function returns.
- `REQ-003`: the pins are driven by the imported constants, so the vocabulary sets are covered through
  membership rather than a restated enumeration (the idiom already used at
  `tests/shared/test_mcp_health_contract.py`:51-53).
- `REQ-004`: no new consumer-side test: the existing pins in
  `tests/agent/test_mcp_health_posture.py` and `tests/agent/test_http_lifecycle_health_check.py` stay
  as they are.

## Documentation Impact
N/A: no documentation change. The pins assert the contract `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
already describes; if a pin shows the documented vocabulary differs from the code, the mismatch is
recorded as a finding before either side changes (`REQ-004`).

## Assumptions
- The two members get direct unit pins in `tests/shared/test_mcp_health_contract.py`, not
  consumer-side pins: the measurement shows every peer is pinned there, and the consumer files already
  exercise the derivation. This is the recommended answer to the Issue's Unresolved Question, recorded
  as a Design decision.
- `tests/shared/test_mcp_health_contract.py` is the module's test home: `rg -l "mcp_health_contract"
  tests/` names 21 files and this one holds the most `parse_health_body` references (19).
- The pins pass against the module as it stands at HEAD `55e91d2a4`; no production change is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Two tests already fail at HEAD `55e91d2a4` and neither is named in `tools/known_test_failures_baseline.txt`: `tests/test_run_cited_adr_tests.py::TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count` (`assert 143 == 137`) and `tests/tools/test_check_adr_structure.py::TestLedgerIds::test_ledger_document_exists_and_lists_entries` (`assert frozenset()`). They come from `docs/` commits `8ee905ac6` (ADR index matrix gained citations) and `43ff64c16` (the approval ledger's Active Items section emptied). | No issue in `issues/` names either failure; the baseline file holds no entries. | Report to the owner as a follow-up finding outside this Plan's scope; this Plan's `AC-6` is phrased as "no new failure beyond these two". | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/shared/test_mcp_health_contract.py` | Modify | 1 test module, 0 production files. The module under test is imported by 10 `scripts/` modules and 21 `tests/` files, none of which this Plan changes. | 4 commits | 1 distinct author (2 name spellings) | N/A: no deploy.sh change; no script, config, or schema file is touched |

## Design
- Test-home decision (the Issue's open question). Alternatives: (a) direct unit pins in the shared
  test home, (b) consumer-side pins in `tests/agent/test_mcp_health_posture.py` and
  `tests/agent/test_http_lifecycle_health_check.py`, (c) both. Chosen: (a). The peers of the two
  members are pinned in the shared home, the members are pure derivations with no I/O, and the
  consumer tests already assert the derivation's result, so (b) would pin the same mapping one layer
  further from the defect and (c) duplicates coverage. No compatibility impact: production is unchanged.
- Reports are built through `parse_health_body`, not by hand-constructing `HealthReport` and
  `CapabilityState`. A hand-built report can encode a shape the parser would never produce, which
  would pin an object the production route cannot build. `LEGACY_HEALTH_SCHEMA_VERSION` is already
  imported in the test home for the legacy-body pins.
- Import additions the pins need in `tests/shared/test_mcp_health_contract.py`:
  `result_from_capability_state`, `prerequisites_from_report`, and `PREREQUISITE_STATUS_BY_STATE` from
  `shared.mcp_health_contract`; `REASON_NOT_APPLICABLE` from `shared.security.result_dto` (defined at
  `scripts/shared/security/result_dto.py:52`).
- Consumer scan: not triggered. No symbol, column, table, shared constant, public API, or mocked class
  method changes, and nothing is removed or renamed. Measured for the record: `scripts/shared/mcp_health_contract.py`
  is imported by 10 `scripts/` modules and 21 `tests/` files — `not affected: production unchanged`.
- Predictable fallout check:
  - Module size: `not affected`. The 32768 B gate covers `scripts/` and `tools/`
    (`tools/check_module_size.py`); the target is a `tests/` file at 15748 B.
  - Skill size: `not affected`. No covered instruction file (`skills/`, `rules/`, `prompts/`,
    `templates/`, `routing.md`, `AGENTS.md`, `CLAUDE.md`) gains text.
  - Pinned counts: no test pins this file's test count or the health contract's member inventory. The
    only external references to the file are `tools/test_taxonomy_baseline.txt:206` (a baseline row
    unchanged, because no taxonomy marker is added) and a prose citation in
    `tests/agent/services/test_mcp_tool_discovery_posture_gate.py:619`.
  - Tool inventory: `not affected`. No `tools/*.py` is added or removed.
  - Generated blocks: `not affected`. Nothing under a generated-reference domain changes.
- Mutation check policy (`AC-3`): each new pin is verified against a temporary local mutation of the
  branch it pins, then reverted with `git checkout -- scripts/shared/mcp_health_contract.py`. The
  mutation never enters a commit, matching the Issue's Constraint that a failing pin is a defect
  finding, not a pin to adjust.

## Implementation steps
1. **Phase 1: Preparation — pin inventory**
   - [ ] Read the docstrings and vocabulary constants of `scripts/shared/mcp_health_contract.py`
     (`:234`, `:365`, `:396`) and list the branches each member owns (`REQ-001`, `REQ-002`).
   - [ ] Review the existing pins in `tests/shared/test_mcp_health_contract.py` (`:89-369`) and the two
     consumer test files, and record any behavior already pinned so the new pins do not restate it
     (`REQ-004`).
2. **Phase 2: Core logic implementation**
   - [ ] Add the import names `result_from_capability_state`, `prerequisites_from_report`, and
     `PREREQUISITE_STATUS_BY_STATE` to `tests/shared/test_mcp_health_contract.py`, and
     `REASON_NOT_APPLICABLE` to its `shared.security.result_dto` import block (`REQ-003`).
   - [ ] Add the `result_from_capability_state` pin class to `tests/shared/test_mcp_health_contract.py`
     covering the state-to-status table, both `ValueError` refusals, the default code, and a kept code
     (`REQ-001`; `AC-1`).
   - [ ] Add the `prerequisites_from_report` pin class to `tests/shared/test_mcp_health_contract.py`
     covering entry selection, the `audit_writer_readiness` supply, and the three `required_capability`
     outcomes (`REQ-002`; `AC-2`).
3. **Phase 3: Verification and gate run**
   - [ ] Run the mutation check on every new pin against `scripts/shared/mcp_health_contract.py`,
     revert the mutations, and confirm each pin failed under its own mutation (`AC-3`).
   - [ ] Run `uv run pytest tests/shared/test_mcp_health_contract.py -q`, `uv run pytest tests/shared
     -q`, `uv run python tools/check_test_taxonomy.py`, and `uv run python
     tools/check_mock_patch_targets.py`, and confirm no failure and no finding (`AC-5`).
   - [ ] Run the deployment and script gate check: `uv run python tools/run_validation_gates.py`
     (no `deploy.sh`, script, config, or schema file changes, so the deployment row is N/A), then the
     full filtered suite, and confirm no new failure beyond the two recorded pre-existing ones (`AC-6`,
     `AC-7`).

### Release units
N/A: no release unit. Every phase touches one test file and passes validation on its own.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/shared/test_mcp_health_contract.py` | Unit | `uv run pytest tests/shared/test_mcp_health_contract.py -q` | 40 tests pass before the change; every new pin passes after it | 40 passed in 0.32s at HEAD `55e91d2a4` |
| `tests/shared/` | Unit regression | `uv run pytest tests/shared -q` | no new failure | 2054 passed in 22.05s at HEAD `55e91d2a4` |
| `scripts/shared/mcp_health_contract.py` mapping branches | Mutation check (local, reverted) | edit one branch of `PREREQUISITE_STATUS_BY_STATE`, the default-code branch, or the `required_capability` insert, re-run the test file, then `git checkout -- scripts/shared/mcp_health_contract.py` | the pin that covers the mutated branch fails; every other pin passes | Not run at plan time: applied in Phase 3 |
| taxonomy and mock gates | Static gate | `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_mock_patch_targets.py` | `test taxonomy: no findings`; `No findings.` | both pass at HEAD `55e91d2a4` |
| full suite | Regression | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` | no new failure beyond the two recorded pre-existing failures | 2 failed, 20568 passed, 1 skipped in 316.24s at HEAD `55e91d2a4`: `tests/test_run_cited_adr_tests.py::TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count` (`assert 143 == 137`) and `tests/tools/test_check_adr_structure.py::TestLedgerIds::test_ledger_document_exists_and_lists_entries` (`assert frozenset()`); neither is in `tools/known_test_failures_baseline.txt` |
| diff coverage | Coverage gate | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | skipped for a diff with no `scripts/` Python change; `>= 90%` if a pin exposes a defect that changes a `scripts/` line | Not run at plan time: `rules/toolchain.md` section 7 skips `--cov` and `diff-cover` when no `scripts/` file changed |

## Risks
- **Risk**: a pin exposes a real defect in the mapping → **Mitigation**: stop and record it as a defect
  finding with its pin and mutation evidence; do not weaken the pin (`rules/workflow-lifecycle.md`
  Correction Handling), and only then does the `scripts/` coverage row of the Validation plan apply.
- **Risk**: the full-suite run is already red at HEAD, so a naive "all tests pass" criterion would be
  unachievable → **Mitigation**: `AC-6` is phrased as no new failure against the two failures recorded
  in the Validation plan, per `skills/issue-to-plan/workflow-edge.md` Step 5 baseline rule.
- **Risk**: the new pins duplicate coverage the consumer tests already hold → **Mitigation**: Phase 1
  records what is already pinned before any pin is written.
- **Risk**: adding tests to a baselined, unclassified test module trips the taxonomy gate →
  **Mitigation**: no taxonomy marker is added, so `tools/test_taxonomy_baseline.txt:206` stays valid;
  `tools/check_test_taxonomy.py` is run in Phase 3.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: pin inventory over `scripts/shared/mcp_health_contract.py` and `tests/shared/test_mcp_health_contract.py` | Completed | — | 20261224-135918 |  |
| 2 | Phase 2: add the import names and the two pin classes to `tests/shared/test_mcp_health_contract.py` | Completed | — | 20261224-135918 |  |
| 3 | Phase 3: mutation check, gates, full filtered run | Completed | — | — | mutations caught, gates Pass, suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-135713_01_tests_shared_test_mcp_health_contract.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111437_mcphealth001_health-contract-member-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-132455
- **Evidence revision**: b85a53c50ec8ad22672e1d3588b410a581d8023b
- **Related target files**: `tests/shared/test_mcp_health_contract.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (first bullet); `scripts/shared/mcp_health_contract.py`:365-355 | `tests/shared/test_mcp_health_contract.py` | 1, 2 | AC-1, AC-2, AC-4, AC-5 | `tests/shared/test_mcp_health_contract.py` | Explicit in issue |
| REQ-002 | Required Changes (second bullet); `scripts/shared/mcp_health_contract.py`:383-417 | `tests/shared/test_mcp_health_contract.py` | 1, 2 | AC-1, AC-2, AC-4, AC-5 | `tests/shared/test_mcp_health_contract.py` | Confirmed by repository evidence |
| REQ-003 | Constraints (first bullet) | `tests/shared/test_mcp_health_contract.py` | 1, 2 | AC-1, AC-2, AC-4, AC-5 | `tests/shared/test_mcp_health_contract.py` | Explicit in issue |
| REQ-004 | Constraints (second bullet); Out of Scope | `tests/shared/test_mcp_health_contract.py` | 1, 2 | AC-1, AC-2, AC-4, AC-5 | `tests/shared/test_mcp_health_contract.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-135713 -->

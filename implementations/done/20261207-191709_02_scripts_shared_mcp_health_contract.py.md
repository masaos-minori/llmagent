## Goal
Make this module the single derivation of readiness — state, codes, counts — over the static prerequisites, so the server, the Agent status display, the health checker, tool availability, and dispatch read one result instead of recomputing the same predicate (REQ-005, REQ-006, AC-4, AC-5, AC-6).

## Scope
**Release unit**: closed vocabulary

Two additions: the health vocabulary extended with the codes the derivation reports, and `derive_readiness()` (new), the only place the readiness state is computed. No consumer decides readiness on its own after this row; rows 8, 9, 10, 12, and 13 call the derivation.

## Assumptions
- The codes are the ones plan row 1 declares; this row references them through `scripts/shared/security/result_dto.py`, which the module already imports (`scripts/shared/mcp_health_contract.py`), so no value is defined twice.
- Membership in `HEALTH_DEGRADED_REASON_CODES` is limited to the codes a `degraded_reasons` value can carry. `static_prerequisite_denied` is excluded because `REQ-007` reports a bind refusal as a posture failure, not as a runtime degradation. Size after the additions: 19 members, the 4 current members plus the 9 prerequisite codes and the 6 codes the prerequisite rules themselves emit (decision recorded 2026-12-09, `scripts/shared/mcp_health_contract.py`).
- The derivation is called with the prerequisite results as arguments, as `parse_health_body()` already is with a body mapping (`scripts/shared/mcp_health_contract.py`): the module stays a pure data and vocabulary leaf, with no import from `agent` or `mcp_servers` (its own docstring states this rule, `scripts/shared/mcp_health_contract.py`).
- Dedup readiness and Audit Writer readiness arrive through their existing interfaces (`scripts/shared/mcp_dedup.py` `start_state`, `scripts/mcp_servers/health_response.py` `dedup_health_details()`, the `audit_availability` field at line 71), read-only, so no new store or audit behavior appears here (`REQ-013`, AC-12).
- Counts are numbers, not values: the number of contract entries covered and the number of prerequisites proven (plan Design). No path, user name, or binary location enters the record (AC-5).

## Design decisions
- The derivation lives in `scripts/shared/mcp_health_contract.py`, the file both sides already read as the single definition, so no new shared module is introduced (plan Assumptions, Design).
- The result is a frozen record `ReadinessDerivation` (new) with `state`, `codes`, and `counts`, so a consumer cannot recompute a field it did not read.
- `sh` is not an input: the derivation accepts only prerequisite results, and the handler that referenced `sh` is plan row 7 (REQ-003, AC-4).
- Decision recorded 2026-12-09: the mapping between a check id and a prerequisite name is defined here once as `PREREQUISITE_NAME_BY_CHECK_ID` (new) and `prerequisites_by_name()` (new), because producers supply results by check id while the derivation reads them by prerequisite name, and several ids can report one prerequisite, so the grouped result keeps the most severe status. Rows 9-13 read a parsed report through `prerequisites_from_report()` (new), and `prerequisite_result()` (new) and `result_from_capability_state()` (new) build a result from a state observed at an existing boundary, which is how plan row 7 supplies `dedup_readiness` and `audit_writer_readiness` from the boundaries this row reads read-only. `PREREQUISITE_STATE_BY_STATUS` (new) is the render mapping plan row 8 renders through, so no consumer or builder keeps its own copy.
- Decision recorded 2026-12-09: `PREREQUISITE_RULE_REASON_CODES` (new) adds the codes the prerequisite rules themselves emit, which shellmcp001 owns, to the closed membership, because `derive_readiness()` reports a prerequisite result's own code unchanged and AC-8 requires the four readers to report the same code for the same state. The nine are the codes the prerequisite-mapped ids can emit: `config_invalid`, `contract_entry_missing`, `cwd_not_validated`, `identity_not_applied`, `sandbox_backend_missing`, `sandbox_backend_unsupported`, plus the three executable-resolution codes `path_out_of_boundary`, `symlink_escape`, `duplicate_basename` (`server.sandbox_binary` resolves through them). A code a rule that is not a prerequisite emits stays out (`server.path_composition`, `server.command_allowlist`). Size after the additions: 22 members, the 4 current members plus the 9 prerequisite codes plus these 9. Plan row 20's pinned set and the documentation enumeration (plan row 31) follow this decision.
- Decision recorded 2026-12-09: the three availability-hint codes a parsed capability entry can carry (`server_unavailable`, `half_open_trial_in_progress`, `capacity_critical`) move to `scripts/shared/security/result_dto.py` as the construction guard's members, and this module references them instead of owning the strings. `SecurityCheckResult` refuses a code outside its own vocabulary at construction, so a prerequisite result cannot carry a health-level code unless the guard accepts it; the vocabulary keeps one definition. Plan row 21's pinned size follows (38 → 51).
- Decision recorded 2026-12-09 (plan rows 9, 10): `ReadinessDerivation` (new) records the status it read for each name as `statuses`, with `proven()` (new) answering for one name or for the aggregate, and `readiness_from_report()` (new) is the single route the Agent readers call: it owns the D-6 legacy fallback and the no-declared-capability rule, so no reader keeps its own copy of them. `prerequisites_from_report()` (new) takes the declared `required_capability`, the one name outside the prerequisite set the route adds, because the proof is about that capability. `HealthReport` (new field) carries `counts`, parsed as non-negative integers only, so the counts the server emitted reach the readers without a path or a username.

## Alternatives considered
- Keep readiness in `scripts/mcp_servers/health_response.py` and let the Agent read the body: rejected, because the predicate is recomputed today at `scripts/agent/services/mcp_health.py` and `scripts/agent/http_lifecycle_health_checker.py`, which is the disagreement AC-6 removes.
- Put the derivation in a shell module: rejected, because `REQ-005` names one derivation for every server, and the codes must stay with their owners.
- Return only a boolean: rejected, because AC-5 requires codes and counts, and a boolean cannot carry the per-state code the cross-reader test compares.

## Implementation
### Target file
`scripts/shared/mcp_health_contract.py`
### Procedure
1. Extend `HEALTH_DEGRADED_REASON_CODES` (`scripts/shared/mcp_health_contract.py`) with the nine prerequisite codes plan row 1 declares, referenced through the `scripts/shared/security/result_dto.py` constants rather than redefined.
2. Declare `ReadinessDerivation` (new): `state`, the codes for the unproven prerequisites, and `counts` (mapping of prerequisite name to count), with no field holding a path or a user name.
3. Define `derive_readiness()` (new) taking the prerequisite results — the sandbox contract, executable resolution, CWD policy, command-contract coverage, execution identity, resource limits, dedup readiness, and Audit Writer readiness — and returning `ReadinessDerivation` (new) (REQ-005, AC-2).
4. Keep the closed-set refusal: `parse_health_body()` continues to reject a code outside the vocabulary through `_reason_codes()` (`scripts/shared/mcp_health_contract.py`), so the derivation is the only producer of the new codes.
5. Leave `CAPABILITY_STATES`, `CapabilityStateName`, and the legacy-body behavior unchanged (`scripts/shared/mcp_health_contract.py`).
6. Define `readiness_from_report()` (new): `prerequisites_from_report()` plus `derive_readiness()`, with the D-6 fallback and the no-declared-capability rule, so the Agent readers (plan rows 9, 10) call one route; `ReadinessDerivation` records the status it read per name (`statuses`) and answers `proven(name)`.

### Method
Vocabulary extension plus one pure function and one frozen record. No I/O, no logging, no import from `agent` or `mcp_servers`.

### Details
- Citation correction: the plan's evidence names `validate_health_body()` reading `degraded_reasons` at line 125. At the recorded revision the function is `parse_health_body()` (`scripts/shared/mcp_health_contract.py`) and the vocabulary read is the `_reason_codes()` call at line 126; line 125 is the `ready` field.
- Fan-in 7 means the change is observable through every server's health path, so the derivation is additive: a body with no capability block keeps the legacy behavior (plan Risk).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the pinned set-equality and derivation-shape test is plan row 20 and carries its own document; this row writes no test.

## Compatibility considerations
- Consumers unchanged in shape: `scripts/mcp_servers/health_response.py` (plan row 8), `scripts/agent/services/mcp_health.py` (row 9), `scripts/agent/http_lifecycle_health_checker.py` (row 10), `scripts/agent/services/mcp_status.py` (row 11), `scripts/agent/services/mcp_tool_discovery.py` (row 12), `scripts/mcp_servers/dispatch.py` (row 13). Each calls the derivation instead of computing its own predicate.
- `scripts/agent/shared/health_models.py` continues to be the parsed report DTO the display and discovery read; this row does not change it.
- The pinned guard is `tests/shared/test_mcp_health_contract.py`, the literal set equality, updated by plan row 20. The module keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added.

## Security considerations
- Codes and counts only, so the redaction rule from shellmcp003 continues to hold (plan Design, AC-5).
- The closed set stays the enforcement point: an unlisted code is refused at parse time, which is what keeps dispatch and health comparable.

## Rollback considerations
N/A: revert the commit; the derivation has no consumer outside the rows listed above.

## Validation plan
- `uv run ruff check scripts/shared/mcp_health_contract.py`, `uv run mypy scripts/shared/mcp_health_contract.py`.
- `uv run pytest tests/shared/test_mcp_health_contract.py -q` (plan Validation plan).
- `uv run pytest tests/mcp_servers/test_health_response.py -q` and the nine consumer modules (plan Validation plan).
- `uv run lint-imports` (10 kept, 0 broken), `uv run python tools/check_module_size.py`.

## Completion criteria
- `derive_readiness()` (new) returns state, codes, and counts for each prerequisite state, and every code it emits is a member of the closed vocabulary (AC-5).
- A ready derivation contains no prerequisite code (AC-2).
- No consumer recomputes the predicate after plan rows 8, 9, and 10 (AC-6).

## Out of Scope
- The policy rules behind each prerequisite check, owned by the frozen shellmcp001 Plan.
- The code names themselves (plan row 1) and the pinned-test updates (plan rows 20, 21).
- Emitting the derivation in a response body (plan rows 7, 8) and reading it in the Agent-side display and gates (rows 11, 12, 13).
- The Firejail service unit and the Linux capability settings (`UNK-03`, `UNK-02`), which stay Needs-Confirmation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-212000 | — | Consumes the codes plan row 1 declares; membership split decided here. Step 3b correction: stale line citations switched to symbol-only form; vocabulary size 4 -> 13 confirmed. Implementation decision: counts is the caller-supplied per-prerequisite counts plus the derivation's own prerequisites_proven; codes are the reason codes of unproven prerequisites, refused outside the closed set, which keeps static_prerequisite_denied out of the health path (REQ-007). Files: scripts/shared/mcp_health_contract.py Vocabulary extended 4 -> 13; ReadinessDerivation and derive_readiness added. Counts = caller-supplied per-prerequisite counts plus prerequisites_proven. Amendment recorded 2026-12-09: the membership decision grew the set to 19 members with PREREQUISITE_RULE_REASON_CODES (new), and the single mapping route was added here (PREREQUISITE_NAME_BY_CHECK_ID, PREREQUISITE_STATUS_ORDER, PREREQUISITE_STATE_BY_STATUS, PREREQUISITE_STATUS_BY_STATE, prerequisites_by_name(), prerequisite_result(), result_from_capability_state(), prerequisites_from_report()). Files: scripts/shared/mcp_health_contract.py Consumes the codes plan row 1 declares; membership split decided here. Step 3b correction: stale line citations switched to symbol-only form; vocabulary size 4 -> 13 confirmed. Implementation decision: counts is the caller-supplied per-prerequisite counts plus the derivation's own prerequisites_proven; codes are the reason codes of unproven prerequisites, refused outside the closed set, which keeps static_prerequisite_denied out of the health path (REQ-007). Files: scripts/shared/mcp_health_contract.py Vocabulary extended 4 -> 13; ReadinessDerivation and derive_readiness added. Amendment recorded 2026-12-09: the membership decision grew the set to 22 members with PREREQUISITE_RULE_REASON_CODES (new) at 9 codes, and the single mapping route was added here (PREREQUISITE_NAME_BY_CHECK_ID, PREREQUISITE_STATUS_ORDER, PREREQUISITE_STATE_BY_STATUS, PREREQUISITE_STATUS_BY_STATE, prerequisites_by_name(), prerequisite_result(), result_from_capability_state(), prerequisites_from_report()). Second amendment 2026-12-09: the three availability-hint codes moved to scripts/shared/security/result_dto.py as its members (38 -> 51) because the construction guard owns the vocabulary a check result can carry, and this module references them; and the derivation route readiness_from_report() (new) plus per-name statuses/proven() and HealthReport.counts were added here, which is what plan rows 9 and 10 read. Files: scripts/shared/mcp_health_contract.py, scripts/shared/mcp_health.py, scripts/shared/security/result_dto.py |
| 2 | Add or update tests per Validation plan | N/A | — | — | Pinned set equality is plan row 20; this row writes no test. N/A: no test change; the pinned set equality is plan row 20. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Closed-vocabulary unit: validation runs with plan row 21. ; allowed red state (closed vocabulary unit): pinned set fails until procedure 20. Targeted run: 17 passed, 1 failed (pinned set equality). Validators: ruff format/check pass, mypy pass, bandit 0 findings, lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass. Post-amendment targeted run tests/shared/test_mcp_health_contract.py: 52 passed, 1 failed (pinned set equality, allowed red until procedure 20). Consumers rerun green: tests/mcp_servers/test_health_response.py 35 passed. Module size 24212 B under the 32768 B limit. Gates pass (only plan row 4 new_target_exists state remains, resolved at batch close). ; allowed red state (closed vocabulary unit): pinned set fails until procedure 20. Post-amendment targeted run tests/shared/test_mcp_health_contract.py: 52 passed, 1 failed (pinned set equality, allowed red until procedure 20). Consumers rerun green: tests/mcp_servers/test_health_response.py 35 passed. Module size 24212 B under the 32768 B limit. Gates pass (only plan row 4 new_target_exists state remains, resolved at batch close). After the route amendment: combined targeted run over the Agent health set, the contract, the result DTO, and health_response is 338 passed, 3 failed, all allowed red pins: procedure 20 pinned set, procedure 21 pinned size (now 51), and the delegation pin fixed by plan row 23. Validators: ruff format/check pass, mypy pass, bandit 0 Medium/High, lint-imports 10 kept/0 broken, check_module_size pass, run_validation_gates pass. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Vocabulary enumeration is plan row 31. N/A: no documentation row matched this procedure's scope; the vocabulary enumeration is plan row 31. |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/shared/mcp_health_contract.py`

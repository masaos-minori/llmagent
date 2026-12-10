## Goal
Compare the four readers for each prerequisite state, so `/health`, `/v1/tools`, the status display, and dispatch are shown to report the same state, code, and counts from one derivation (REQ-008, REQ-009, AC-8).

## Scope
**Release unit**: readiness derivation

New cross-reader module. It asserts agreement across the readers plan rows 7, 11, 12, and 13; it does not re-decide any state, and it is the assertion that makes AC-8 decidable.

## Assumptions
- No test compares the four readers today (plan Repository Evidence), so every case here is a new assertion, not a change to an existing pin.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py`) and this file has no baseline entry, so the gate reports nothing for it. If a `contract` marker is added it must carry a requirement citation, which is the `REQ-008` citation named in the module docstring.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; this module adds to that count.
- One case per prerequisite state, each comparing the four readers' reported state, code, and counts for the same input, so a disagreement names the state (AC-8).
- The documented recovery requirement for each unavailable state is asserted as a mapping from the state to `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (plan row 32); this module does not read `docs/`, so the case names the state and the recovery requirement and the documentation itself stays a plan row 32 responsibility.
- Counts are compared as numbers, so a reader that renders a count as narrative text fails the case (AC-8).
- Adversarial verification against the current source, recorded 2026-12-10: the producer/consumer round trip failed before this row. `make_health_response()` writes `prerequisites_proven` into the body's `counts`, and `derive_readiness()` refused that key on read-back (`counts: 'prerequisites_proven' is not a known prerequisite`), so a producer-written body could not be read through the route: the display fell back to no reason value because `_display_reason()` catches the `ValueError`, and `classify_capabilities()` raised it. No existing per-reader pin covered the round trip (plan row 25's display case used a body whose counts carried no proven key), so the disagreement was invisible. Owner decision recorded 2026-12-10: fix `derive_readiness()` to accept the derivation's own count member on read-back, and the derivation's computation keeps owning the value; the agreement case asserts the round trip.
- Shape decision recorded 2026-12-10: the input for each case is the full `READINESS_PREREQUISITE_NAMES` set with one name varied, because the consumers' derivation always supplies `audit_writer_readiness` through the audit-availability field, so a single-name input computes `prerequisites_proven` over a different set than the producer wrote and the counts comparison would compare two different sets.
- Shape decision recorded 2026-12-10: the codes the case uses are the gate-shaped codes (`ok`, `capability_unavailable`), because the dispatch boundary observes a boolean and cannot carry a rule-specific code (plan row 27's finding); the per-rule codes are asserted by plan rows 15 and 20.
- Shape decision recorded 2026-12-10 (AC-6, per-reader interfaces): `CapabilityFinding` carries `required_capability`, `required_proven`, and `degraded_optional`, so the gate half of the agreement is the decision and the naming of the varied name; codes and counts are asserted at the readers that report them (the health payload and the display row). The dispatch half asserts the decision for the two names the boundary can read (`dedup_readiness`, `audit_writer_readiness`) and the resolver's value for the same code; for the other six names the boundary has no observation path, so the case asserts naming only and records that as its skip reason.
- Shape decision recorded 2026-12-10 (REQ-010): the audit-availability field is patched to the state the case varies for `audit_writer_readiness` and to `ok` otherwise, so the handler's field and the entry agree; unpatched, the field reports the bound client's state and the comparison would be between two different observations.
- Shape decision recorded 2026-12-10 (AC-7): the case compares `/v1/tools` default filtering through `build_tools_response()` with the display row's `static_visibility` for the same tool and server; the two mechanisms are different sources (the tool's `enabled` annotation and the config's `is_disabled` flag), so the case asserts the reported outcome only, and the gate half of the same criterion is plan row 26's.
- Shape decision recorded 2026-12-10: the recovery mapping is the module's own record from each prerequisite name to the checklist document; the module does not read `docs/`, so the case asserts the mapping covers every name, and the content of each recovery requirement stays plan row 32's responsibility.
- Shape decision recorded 2026-12-10 (aggregate state): the state every reader shares is the per-name entry. The aggregate is compared where each reader reports it: at the gate through the route with the prerequisite declared, and at the display through `self_reported_status`, which is the body's own status field. Finding recorded 2026-12-10: a reader that declares no required capability takes the aggregate from the ready flag (the route's no-declared-capability fallback), so a warning-only report reads as unavailable through that route while the health payload renders the same report as degraded; the case asserts the collapse instead of weakening the comparison.
- Finding recorded 2026-12-10: the 147-passed baseline in this document is stale at the current revision. `uv run pytest tests/mcp_servers/shell -q` is 329 passed before this row; the module adds 32 cases, and the readiness unit (`tests/shared/test_mcp_health_contract.py` plus `tests/mcp_servers/shell`) is 401 passed.
- `pytestmark = pytest.mark.contract` is added, which the gate reports nothing for (`tests/mcp_servers/shell` is not a classified area); each case docstring carries the `REQ-008` or `REQ-009` citation.

## Design decisions
- Assert through the readers' own interfaces rather than through a shared helper, because the point of the test is that the readers do not each compute their own value; asserting through one helper would prove only that one path is consistent.
- One case per state, each naming its requirement, so an untested state is visible in the coverage report (AC-8).
- Dedup and Audit Writer states are compared through their existing codes, not new ones, because `REQ-013` and AC-12 keep them on the existing interfaces.

## Alternatives considered
- Assert agreement by comparing the four modules' outputs against a locally computed expectation: rejected, because that would make the test a fifth implementation of the predicate, which is what AC-6 removes.
- Assert only the state: rejected, because AC-8 requires the same code and counts, and a state-only comparison would pass while two readers report different codes.

## Implementation
### Target file
`tests/mcp_servers/shell/test_readiness_agreement.py` (new)

### Change outside the target file
Owner decision 2026-12-10 (recorded in Assumptions): one line in `derive_readiness()`'s counts-key rule in `scripts/shared/mcp_health_contract.py` accepts the derivation's own count member on read-back. This row's cross-reader case is the assertion that the round trip agrees; the rule itself belongs to plan row 2.
### Procedure
1. Build the test module around one prerequisite state per case, with the same input passed to the health handler (plan row 7), the display (plan row 11), the discovery gate (plan row 12), and the dispatch gate (plan row 13).
2. Assert that the state, the code, and the counts each reader reports are the same for that input (AC-8).
3. Add one case per state: sandbox contract, executable resolution, CWD policy, command-contract coverage, execution identity, resource limits, dedup readiness, and Audit Writer readiness (AC-8).
4. Add the case that a ready state reports no code in all four readers (AC-2).
5. Add the case that a disabled tool is not LLM-visible by default in the display and the gate (AC-7).
6. Name the recovery requirement for each unavailable state in the case docstring so the mapping to the checklist row is auditable (REQ-009).
7. Add the no-path/no-username case over the four outputs (AC-5).

### Method
New cross-reader test module over the four reader interfaces; no fixture, no marker required, no documentation read.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan rows 7, 11, 12, and 13; the per-reader pins are plan rows 19, 25, 26, and 27 and each carries its own document.

## Compatibility considerations
- Depends on plan rows 1, 2, 7, 11, 12, and 13 landing in plan order; the comparison cannot run before the readers read the derivation.
- The module must not change the outcome of the shell health, discovery, and status modules, which run without the integration marker on the current host (plan Tests).
- `scripts/agent/shared/health_models.py` is read unchanged.

## Security considerations
- The no-path/no-username case is asserted across all four outputs, so a leak in any reader fails the case (AC-5).

## Rollback considerations
N/A: delete the new test file; it has no production caller.

## Validation plan
- `uv run ruff check tests/mcp_servers/shell/test_readiness_agreement.py`, `uv run mypy tests/mcp_servers/shell/test_readiness_agreement.py`.
- `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py -q` (plan Validation plan), then `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline.
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).
- Full suite: `uv run pytest -n logical -m "not repo_scan" -q` (plan Validation plan).

## Completion criteria
- For each prerequisite state the four readers report the same state, code, and counts (AC-8).
- Every unavailable state has a case here and a documented recovery requirement in plan row 32 (AC-8).
- No path or user name appears in any of the four outputs (AC-5).

## Out of Scope
- The readers themselves (plan rows 7, 11, 12, 13) and the derivation (plan row 2).
- The recovery documentation (plan row 32), which this module does not read.
- The real-binary isolation evidence, which is plan row 16.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1, 2, 7, 11, 12, and 13. Test row; no source change beyond the owner decision 2026-12-10: the counts-key rule in derive_readiness() accepts the derivation own count member (prerequisites_proven) on read-back, which is what makes a producer-written body readable through the same route. Shape: one input read through the four readers own interfaces, full prerequisite set with one name varied. Test row; no source change beyond the owner decision 2026-12-10: the counts-key rule in derive_readiness() accepts the derivation's own count member (prerequisites_proven) on read-back, which is what makes a producer-written body readable through the same route. Shape: one input read through the four readers' own interfaces, full prerequisite set with one name varied. |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the cross-reader test row for plan rows 7, 11, 12, and 13. New module, 32 collected cases. Per-name x 3-state parametrized agreement case over the four readers; ready-state no-code case (AC-2); disabled-tool AC-7 case; no-path/no-username case over the four outputs (AC-5); recovery-mapping completeness over the 8 prerequisite names (REQ-009). Each case docstring names REQ-008 or REQ-009. Targeted run: 32 passed; shell set 361 passed (329 before the row). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 17-27. Readiness-derivation unit and diff-cover. Targeted run: 32 passed, shell set 361, readiness unit 401, consumer modules 356. ruff format/check pass, mypy clean on this file, check_test_taxonomy no findings, run_validation_gates pass except detect_stale_references reports new_target_exists for the (new) marker, which resolves when the document is archived. Findings recorded in Assumptions: aggregate state at the no-declared-capability route is the ready flag, so a warning-only report reads as unavailable there while the health payload renders degraded; and the 147-passed baseline in this document is stale (329 at the current revision). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Recovery requirement per state is documented by plan row 32. N/A: no documentation row matched the scope of this procedure; the recovery requirement content is plan row 32.'s. |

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
- **Requirement ID**: REQ-008, REQ-009
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/shell/test_readiness_agreement.py`

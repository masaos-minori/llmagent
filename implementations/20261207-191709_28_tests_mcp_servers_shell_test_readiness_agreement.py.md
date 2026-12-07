## Goal
Compare the four readers for each prerequisite state, so `/health`, `/v1/tools`, the status display, and dispatch are shown to report the same state, code, and counts from one derivation (REQ-008, REQ-009, AC-8).

## Scope
**Release unit**: readiness derivation

New cross-reader module. It asserts agreement across the readers plan rows 7, 11, 12, and 13; it does not re-decide any state, and it is the assertion that makes AC-8 decidable.

## Assumptions
- No test compares the four readers today (plan Repository Evidence), so every case here is a new assertion, not a change to an existing pin.
- `tests/mcp_servers/shell` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:66-70`) and this file has no baseline entry, so the gate reports nothing for it. If a `contract` marker is added it must carry a requirement citation, which is the `REQ-008` citation named in the module docstring.
- Baseline at the current revision: `uv run pytest tests/mcp_servers/shell -q` = 147 passed; this module adds to that count.
- One case per prerequisite state, each comparing the four readers' reported state, code, and counts for the same input, so a disagreement names the state (AC-8).
- The documented recovery requirement for each unavailable state is asserted as a mapping from the state to `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (plan row 32); this module does not read `docs/`, so the case names the state and the recovery requirement and the documentation itself stays a plan row 32 responsibility.
- Counts are compared as numbers, so a reader that renders a count as narrative text fails the case (AC-8).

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1, 2, 7, 11, 12, and 13. |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the cross-reader test row for plan rows 7, 11, 12, and 13. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; validation runs with plan rows 17-27. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Recovery requirement per state is documented by plan row 32. |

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

## Goal
- Make the first-attempt failure in `retry_once_with_delay` observable through one masked warning log line, and restructure the second-failure path so masking is applied once.

## Priority
Medium

## Scope
- **In-Scope**:
  - Log the first-attempt failure at warning level with the masked message before the retry delay, then proceed to the retry unchanged.
  - Apply `_mask_secrets` once when building the second-failure message.
  - Mention the first-failure logging in the module docstring.
  - Two new unit tests, one per changed path.
- **Out-of-Scope**:
  - `skip_first_attempt` semantics and callers' handling of `StartupInterrupted` (issue Out of Scope).
  - `_rebuild_after_retry` exception reconstruction behavior (issue Constraint: preserve).
  - The second bandit B110 finding inside `_rebuild_after_retry`; its broad excepts are intentional fallbacks with recorded justification and are not this Plan's target.
- **Dependencies**: N/A: none. (If issue startuprev003 renames `_mask_secrets` to a public symbol first, this Plan's masking call follows the renamed symbol; no new cross-module dependency is introduced either way.)

## Background
`scripts/agent/shared/retry_helper.py::retry_once_with_delay` catches the first-attempt exception with `except Exception: pass` and no logging, so a single failure followed by a successful retry leaves no trace. On second failure it builds `f"{fatal_prefix} {_mask_secrets(str(retry_err))}"` and masks the already-masked string a second time (confirmed at HEAD `003da1d63`). Masking is idempotent, so the double masking is redundant work, not a correctness bug. The module's own `_mask_secrets` wrapper delegates to `agent.secrets_masker`, the single-sourced masking implementation. `bandit` records a baseline finding B110 at exactly the first-attempt `pass` (Low severity, High confidence, CWE-703).

## Problem
Operators cannot distinguish one failure from two failures on the startup path; startup diagnostics lose the evidence that a retry was needed. The redundant second masking is a maintenance smell that invites divergent copies.

## Reason for Change
Observability gap on a startup path where a successful retry after a failure is precisely the interesting event; the fix is small and localized.

## Implementation Intent
Replace the silent `pass` with a warning-level log of the masked first-attempt message before the retry delay, restructure the second-failure message so the masked value is inserted once, and record the first-failure logging in the module docstring. Keep masking single-sourced through `_mask_secrets` and keep exception reconstruction unchanged.

## Requirements
- `REQ-001`: The first-attempt failure produces one masked warning log line before the retry delay; never log unmasked exception text; the retry result is unchanged.
- `REQ-002`: The second-failure message applies `_mask_secrets` exactly once; the resulting message value is unchanged from the current behavior because masked text is idempotent.
- `REQ-003`: The module docstring mentions the first-failure logging.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify: replace the first-attempt `pass` with a masked warning log, build the second-failure message with a single `_mask_secrets` call, and add the first-failure logging sentence to the module docstring | The first-attempt handler is a bare `pass` with no logging; the second-failure path masks the already-masked message again | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `scripts/agent/shared/retry_helper.py` `retry_once_with_delay` first-attempt `except Exception` block contains only `pass`, and the second-failure path calls `_mask_secrets` on `str(retry_err)` then on the assembled `msg` (checked in Step 3); `bandit` baseline flags B110 at the first-attempt `pass` | `tests/agent/test_retry_helper.py` (same as row 2); existing second-failure cases must keep passing | Verified |
| `tests/agent/test_retry_helper.py` | Modify: add one test asserting one masked warning record on a first-attempt failure followed by a successful retry, and one test asserting `_mask_secrets` is applied exactly once on the second-failure message | Existing tests cover exception preservation and `skip_first_attempt` but assert no log output, so the observability behavior is unpinned | REQ-001, REQ-002; AC-1, AC-2 | `tests/agent/test_retry_helper.py` `TestRetryHelperExceptionPreservation` and `TestRetryHelperSkipFirstAttempt` have no `caplog` or log assertions (checked in Step 3); the propagate-to-`caplog` pattern is established in `tests/mcp_servers/test_posture_gate_characterization.py` because `shared.logger.Logger` sets `propagate = False` | self (row 2); `tests/agent/test_startup_mcp_lifecycle.py` exercises the helper through callers | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/logger.py` | Shows `Logger` behavior: `propagate = False` forces the propagate-patch pattern for log assertions, and `_RedactingFormatter` shows masking already applies at write time, so the warning must still pass the message through `_mask_secrets` at construction to satisfy REQ-001's no-unmasked-text constraint at the record level | REQ-001 |
| `scripts/agent/secrets_masker.py` | The single-sourced masking implementation behind the module's `_mask_secrets` wrapper | REQ-001, REQ-002 |
| `tests/mcp_servers/test_posture_gate_characterization.py` | The established `caplog` pattern for asserting records from `shared.logger.Logger` loggers | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): A test shows the first-attempt failure produces one masked warning log record and the retry result is unchanged.
- AC-2 (REQ-002): A test shows the second-failure message is masked exactly once.
- AC-3 (REQ-003): The module docstring mentions the first-failure logging.

## Tests
- REQ-001: new unit test in `tests/agent/test_retry_helper.py`: first-attempt `fn` raises an exception whose text contains a secret pattern, the second attempt succeeds; patch `propagate` to True on the module logger as in `tests/mcp_servers/test_posture_gate_characterization.py`, assert exactly one warning record with the redacted value and the retry returned the successful result.
- REQ-002: new unit test: wrap `retry_helper._mask_secrets` with a counting wrapper, drive a second-attempt failure, assert the wrapper was called exactly once for the message and the raised message contains the redacted value.
- REQ-001, REQ-002: existing cases must keep passing: `tests/agent/test_retry_helper.py` `TestRetryHelperExceptionPreservation` (all cases) and `TestRetryHelperSkipFirstAttempt::test_skip_first_attempt_failure_preserves_type_and_masks`.
- REQ-003: no new test; validated by the module docstring content and the doc-quality gate.

## Documentation Impact
No `docs/` file is updated: no documentation makes a claim about first-failure logging, and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` cites only the first sentence of the function docstring, which this Plan does not change (checked in Step 3). The documentation change is the module docstring in `scripts/agent/shared/retry_helper.py` (REQ-003; row 1).

## Assumptions
- The log level for the first failure is warning, following the issue's Implementation Intent; the issue records warning-vs-debug as an unresolved question. Proceeding with warning; if the owner selects debug, the level changes in the same line and no other part of this Plan changes.
- Masked text is idempotent, so single-masking produces the same second-failure message value as the current double masking; therefore no existing test outcome changes.
- If issue startuprev003 renames the masking symbol before implementation, the single `_mask_secrets` call follows the public name; this Plan itself does not perform the rename.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Log level for the first-attempt failure (warning vs debug), an unresolved question in the issue | No repository evidence favoring debug; the issue's Implementation Intent states warning | Proceed with warning per the issue's Implementation Intent; owner can override with a one-line change | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify | Low: startup-path helper with call sites in `scripts/agent/startup_mcp_starter.py` and the health-check retry path | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/`, so the changed file is deployed; no `deploy.sh` line change is needed) |
| `tests/agent/test_retry_helper.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Path A classification: 2 target files; no public or runtime-facing interface change; no schema change; no consumer scan needed (no symbol added, renamed, or removed; no shared constant changed).
- First-failure logging uses the existing module-level `Logger` instance created inside `retry_once_with_delay`; the warning message is built with the module's `_mask_secrets` wrapper so masking stays single-sourced.
- Second-failure path: build the message with one `_mask_secrets` call on the exception text and insert it after `fatal_prefix`; `fatal_prefix` itself is not secret-bearing, so the resulting value equals the current double-masked value.
- Log assertion pattern: `shared.logger.Logger` sets `propagate = False`, so `caplog` requires the established propagate patch; do not switch the module to `logging.getLogger`.

## Implementation steps
1. **Phase 1: Helper change**
   - [ ] In `scripts/agent/shared/retry_helper.py` (REQ-001, REQ-002, REQ-003; row 1): replace the first-attempt `pass` with a masked warning log before the retry delay, restructure the second-failure message to mask exactly once, and add the first-failure logging sentence to the module docstring. Keep the existing `noqa: BLE001` justification comment for the broad except (the bandit B110 finding at this branch is removed by the change).
2. **Phase 2: Tests**
   - [ ] Add the two tests described in Tests (REQ-001, REQ-002; row 2) to `tests/agent/test_retry_helper.py`.
   - [ ] Run the targeted test file, ruff, and the fast validation gates for rows 1 and 2: `uv run pytest tests/agent/test_retry_helper.py`, `uv run ruff format --check scripts/agent/shared/retry_helper.py`, `uv run ruff check scripts/agent/shared/retry_helper.py`, then `uv run python tools/run_validation_gates.py`.
3. **Phase 3: Deployment hand-off**
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate). No `deploy.sh` line change is needed because `scripts/` is rsynced wholesale (REQ-001, REQ-002; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_retry_helper.py` | Unit | `uv run pytest tests/agent/test_retry_helper.py` | Two new cases pass; all existing cases keep passing |
| `scripts/agent/shared/retry_helper.py` | Static baseline | `uv run radon cc scripts/agent/shared/retry_helper.py -s`; `uv run vulture scripts/agent/shared/retry_helper.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/shared/retry_helper.py` | Baseline recorded in Step 5: radon B (7) at `retry_once_with_delay`; no vulture findings; bandit 2 B110 findings, one at the first-attempt `pass` (removed by this change) and one in `_rebuild_after_retry` (unchanged, out of scope) |
| Changed lines coverage | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under` | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `003da1d63` (nothing changed yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent when the change lands; the changed branches are executed by the two new tests, so the threshold is reachable |
| Module docstring | Documentation gate | `uv run python tools/run_validation_gates.py` | Doc-quality gate passes; `docs/23_agent/agent_14_reference-api-subpackages-generated.md` row unchanged (first sentence of the function docstring is not modified) |
| Lint and type gates | Static gate | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: `caplog` cannot see records because `shared.logger.Logger` sets `propagate = False`. → **Mitigation**: Use the established propagate-patch pattern (`tests/mcp_servers/test_posture_gate_characterization.py`); do not change `Logger`.
- **Risk**: The masking-count test could break if masking is later single-sourced through a renamed public symbol by issue startuprev003. → **Mitigation**: The test counts calls through the module's own `_mask_secrets` wrapper, which continues to exist as the delegation point regardless of the underlying name.
- **Risk**: The warning line itself could be written unmasked if the record is asserted at formatter level only. → **Mitigation**: Build the warning message with `_mask_secrets` at construction, per the issue Constraint, and assert the redacted value in the record.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `scripts/agent/shared/retry_helper.py` (row 1) | Completed | — | 20261220-075006 |  |
| 2 | Add the two tests to `tests/agent/test_retry_helper.py` and run targeted tests, ruff, and gates (row 2) | Completed | — | 20261220-075006 |  |
| 3 | Deployment hand-off to `skills/deploy/SKILL.md` for the `scripts/` change (row 1) | Completed | — | — | User decision; requires commit and push first; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-230449_01_scripts_agent_shared_retry_helper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-230449_02_tests_agent_test_retry_helper.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215116_startuprev004_retry-silent-first-failure.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-222557
- **Evidence revision**: 003da1d637776ccbb7073bfa348eb2aaa31662ab
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `tests/agent/test_retry_helper.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/shared/retry_helper.py` | 1 | AC-1 | `tests/agent/test_retry_helper.py` (new test, row 2) | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/shared/retry_helper.py` | 1 | AC-2 | `tests/agent/test_retry_helper.py` (new test, row 2) | Confirmed by repository evidence |
| REQ-003 | Documentation Impact | `scripts/agent/shared/retry_helper.py` | 1 | AC-3 | Validation plan documentation gate row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-230449 -->

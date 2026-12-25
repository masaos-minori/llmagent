## Goal
- Make `uv run python tools/check_suppression_justification.py` pass again by removing the two unjustified `# type: ignore[arg-type]` comments in the memory tests, replacing the cause (`**kwargs: object`) with `**kwargs: Any`, without allowlisting either file.

## Priority
Medium

## Scope
- **In-Scope**: change the annotation of the two keyword-argument forwarders and delete the two ignore comments; add the `typing.Any` import to each file.
- **Out-of-Scope**: every other suppression and mypy error in these files (1 and 10 remain, measured in Step 2, outside the CI mypy scope); the allowlist; any test logic.
- **Dependencies**: N/A: none

## Background
The suppression gate was green at the plan time of `plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md`; the two comments arrived with the memory lifecycle work (`2356d1cdc feat(agent): give memories a lifecycle`, from `git log -3 -- tests/agent/memory/test_memory_lifecycle.py`). At HEAD `eadadb91c` `uv run python tools/check_suppression_justification.py` prints `2 issue(s) found` (checked in Step 2). `rules/coding.md` "Suppression governance" requires an inline justification for every `# type: ignore`.

## Problem
`tests/agent/memory/test_memory_lifecycle.py:146` (`retriever.search("pool size", limit=10, **kwargs)  # type: ignore[arg-type]`) and `tests/agent/memory/test_memory_retriever.py:1027` (`**kwargs,  # type: ignore[arg-type]` in `_scored`) forward `**kwargs: object` into typed parameters, which mypy rejects as `arg-type`; both comments carry no em-dash justification and neither file is allowlisted, so the gate is red. A red gate hides the next real violation.

## Reason for Change
The gate is a required check and must stay green; the cause is the annotation, not the call.

## Implementation Intent
Annotate both forwarders `**kwargs: Any`, delete the ignore comments and add `from typing import Any`. A probe in Step 2 (applied and reverted, no file kept) showed the suppression check then reports `All checks passed`, ruff reports only an import-order fix for the probe's own import placement, and mypy reports no new error in either file. Direct route: two files, no open design decision. This replaces the Issue's "add a justification" option, which the Issue allowed as an alternative to a typed signature.

## Requirements
- `REQ-001`: `found` in `test_memory_lifecycle.py` and `_scored` in `test_memory_retriever.py` annotate `**kwargs: Any` and carry no `type: ignore`.
- `REQ-002`: `uv run python tools/check_suppression_justification.py` reports no finding, and neither file is added to `DEFAULT_ALLOWLIST`.
- `REQ-003`: The memory tests keep passing and the two files report no mypy error beyond the 1 and 10 recorded at plan time.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_lifecycle.py` | Change `found(**kwargs: object)` (`:145`) to `**kwargs: Any`, drop the ignore comment at `:146`, add `from typing import Any` in the import block. | The ignore hides an annotation problem and has no justification. | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | itself (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Change `_scored(..., **kwargs: object)` (`:1022`) to `**kwargs: Any`, drop the ignore comment at `:1027`, add `from typing import Any` in the import block. | Same cause and same missing justification. | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | itself (checked in Step 2) | itself | Verified |

### Direct route details
- `tests/agent/memory/test_memory_lifecycle.py`: location: the nested `found` helper; method: annotation change, comment deletion, one import; validation: `uv run python tools/check_suppression_justification.py`, `uv run ruff check`, `uv run mypy`, and `uv run pytest tests/agent/memory -q`.
- `tests/agent/memory/test_memory_retriever.py`: location: `_scored`; method: the same three edits; validation: the same four commands.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Read-only: Suppression governance (the justification rule and the mypy `# type: ignore[code]  # — reason` form). | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `uv run python tools/check_suppression_justification.py` reports no finding (baseline `2 issue(s) found`); `rg -n 'type: ignore' tests/agent/memory/test_memory_lifecycle.py tests/agent/memory/test_memory_retriever.py` shows no `arg-type` ignore on the two lines.
- `AC-2` (REQ-003): `uv run pytest tests/agent/memory -q` passes (79 passed for the two files at plan time) and `uv run ruff check` is clean on both files.
- `AC-3` (REQ-003): `uv run mypy <file>` reports at most 1 error for the lifecycle file and 10 for the retriever file (the pre-existing ones), none on the two edited lines; the diff touches only the two target files.

## Tests
No new test: the change removes a suppression without changing behavior; the two files' existing tests (`REQ-003`) and the suppression gate (`REQ-002`) are the verification.

## Documentation Impact
N/A: no `docs/` change.

## Assumptions
- `Any` is acceptable for a test helper that forwards arbitrary keyword arguments; `rules/coding.md` has no rule against it (checked in Step 2).
- The mypy errors that remain in the two files are unrelated to this change and outside the CI mypy scope (`tests/eventbus` only for tests).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers an em-dash justification over removing the cause. | The Issue offered both. | Recommended and adopted: remove the cause (no suppression to maintain); not blocking. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_lifecycle.py` | Modify | Low: one nested test helper; test-only | N/A | N/A | none |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: one module-level test helper used by parametrized tests in the same file | N/A | N/A | none |

## Design
1. Removing the cause beats justifying the symptom: the ignore existed only because `object` cannot be forwarded to typed parameters.
2. The probe in Step 2 was applied and reverted; the working tree had no change afterwards.
3. The remaining mypy errors in these files (1 and 10) stay: they are tracked by the test-files mypy scope Issue and not part of this fix.
4. No other open Plan or Issue targets these two files (`check_plan_target_overlaps.py` reports none).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] No preparation needed (REQ-001; `tests/agent/memory/test_memory_lifecycle.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Annotate `found` with `**kwargs: Any`, delete the ignore at `:146`, add the import (REQ-001, REQ-002; `tests/agent/memory/test_memory_lifecycle.py`)
   - [ ] Annotate `_scored` with `**kwargs: Any`, delete the ignore at `:1027`, add the import (REQ-001, REQ-002; `tests/agent/memory/test_memory_retriever.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the suppression check, ruff, mypy, `uv run pytest tests/agent/memory -q`, and the standard validation gates (`run_validation_gates.py`); no deploy: test files only (REQ-001, REQ-002, REQ-003; both target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| both files | Detector | `uv run python tools/check_suppression_justification.py` | no finding | `2 issue(s) found` (2026-12-25) |
| both files | Lint and types | `uv run ruff check <file>` and `uv run mypy <file>` | ruff clean; mypy no new error | mypy 1 and 10 errors (HEAD, re-measured at implementation; the plan-time figure 8 was a miscount); ruff clean |
| `tests/agent/memory` | Unit | `uv run pytest tests/agent/memory/test_memory_lifecycle.py tests/agent/memory/test_memory_retriever.py -q` | 79 passed | 79 passed |
| diff-cover baseline (Step 5 record) | N/A: no `scripts/` Python target | `rules/toolchain.md` section 7 applies to `scripts/` rows | N/A | N/A: no scripts/ Python target |

## Risks
- **Risk**: `Any` weakens the helper's argument checking → **Mitigation**: the helpers forward test-chosen keyword arguments into typed constructors that mypy and the call itself still check at runtime
- **Risk**: a later edit adds another unjustified ignore in these files → **Mitigation**: the gate this Plan restores catches it

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `tests/agent/memory/test_memory_lifecycle.py` | Completed | — | — |  |
| 2 | Edit `tests/agent/memory/test_memory_retriever.py` | Completed | — | — |  |
| 3 | Run the checks and the gates (both target files) | Completed | — | — | suppression gate clean; memory tests 404 passed; mypy 1 and 10 errors, same set as HEAD |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164932_suppr006_unjustified-memory-test-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25
- **Evidence revision**: eadadb91c1fd67a40353a5af16f3cdc8453f2eed
- **Related target files**: `tests/agent/memory/test_memory_lifecycle.py`, `tests/agent/memory/test_memory_retriever.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; `test_memory_lifecycle.py:145-146`, `test_memory_retriever.py:1022-1027` | both target files | Phase 2 steps 1-2 | AC-1 | Validation plan rows 1, 2 | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria bullet 1 and Constraints | both target files | Phase 2 steps 1-2 | AC-1 | Validation plan row 1 | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria bullet 2 | both target files | Phase 3 | AC-2, AC-3 | Validation plan rows 2, 3 | Explicit in issue |

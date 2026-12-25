## Goal
- Untrusted repository text can neither end nor forge a repository-context block.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Message role, selection, budget, phrase filtering, ChatML tags beyond the role names.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_neutralize()` leaves both boundary markers, and the role-tag pattern is case-sensitive.

## Reason for Change
See the source Issue.

## Implementation Intent
Neutralize both markers in content and every header field; match role tags case-insensitively.

## Requirements
- `REQ-001`: A framed block contains exactly one start and one end marker for any content, heading and path, including case and whitespace variants.
- `REQ-002`: Role tags are matched case-insensitively and text without a marker or tag is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_context/framing.py` | Modify `_neutralize` and `frame`. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/agent/repository_context/framing.py` (checked in Step 2) | `tests/agent/repository_context/test_framing.py` | Verified |
| `tests/agent/repository_context/test_framing.py` | Modify the tests. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/agent/repository_context/test_framing.py` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/utils.py` | The sibling RAG block already neutralizes its markers. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A framed block contains exactly one start and one end marker for any content, heading and path, including case and whitespace variants.
- `AC-2` (`REQ-002`): Role tags are matched case-insensitively and text without a marker or tag is unchanged.

## Tests
- `REQ-001`: `uv run pytest tests/agent/repository_context tests/agent/test_repository_reference.py -q`.
- `REQ-002`: `uv run pytest tests/agent/repository_context tests/agent/test_repository_reference.py -q`.

## Documentation Impact
N/A: the module docstring states the guarantee.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_context/framing.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/repository_context/test_framing.py` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: A.
- A marker becomes `(repository-context)`, which cannot recombine into a marker; the step runs after control characters are dropped.
- Owner decision (recommended option): the open ruling pinned by the characterization test is closed by neutralizing.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/repository_context/framing.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Change `tests/agent/repository_context/test_framing.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/repository_context tests/agent/test_repository_reference.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A legitimate document that quotes the marker is altered in the injected copy. → **Mitigation**: Only the brackets change; the file is untouched.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261226-001337 | 20261226-001337 |  |
| 2 | Phase 2 | Completed | 20261226-001337 | 20261226-001337 |  |
| 3 | Phase 3 | Completed | 20261226-001337 | 20261226-001337 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001321_01_scripts_agent_repository_context_framing.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-235850_rcmark001_neutralize-the-repository-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-001315
- **Evidence revision**: cdb033c32182555776feb6758fa882be894b32a4
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/repository_context/framing.py` | 1 | AC-1, AC-2 | `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/repository_context/framing.py` | 1 | AC-1, AC-2 | `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/repository_context/test_framing.py` | 2 | AC-1, AC-2 | `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/repository_context/test_framing.py` | 2 | AC-1, AC-2 | `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001321 -->

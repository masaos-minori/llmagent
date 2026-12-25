## Goal
- No `workflow` value can redirect a CI/CD request outside the allowlisted repository.

## Priority
High

## Scope
- **In-Scope**: dot-segment rejection, read-path canonicalization, path-segment encoding, tests, doc.
- **Out-of-Scope**: Repository allowlist rules; gating reads by `workflow_allowlist`.
- **Dependencies**: N/A: none

## Background
`handle_trigger_workflow` canonicalizes `workflow` with `canonical_workflow_id()` (rejects path separators and percent-encoding), and `_search_runs` uses `quote(workflow, safe="")`. `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` states that each handler canonicalizes request values at entry.

## Problem
`handle_get_workflow_runs` (`cicd_service_business.py`) passes `req.workflow` unchanged and `GitHubActionsBackend.get_workflow_runs` (`cicd_service_github_actions.py`) interpolates it into the path. Reproduced on 20261225 with an `httpx.MockTransport`: `repo="allowed/repo"`, `workflow="../../../../victim/private/actions/runs?x="` sent `GET https://api.github.com/repos/victim/private/actions/runs?per_page=10`.

## Reason for Change
A tool argument chosen by a model or by injected content reaches any repository the server token can read, against the fail-closed repository boundary.

## Implementation Intent
Reject dot segments in the single identifier canonicalizer, apply it on the read path, and encode the value as one URL segment. The read path keeps the caller's letter case.

## Requirements
- `REQ-001`: `canonical_workflow_id` rejects `.` and `..`.
- `REQ-002`: `get_workflow_runs` denies every form the canonicalizer rejects before any HTTP request, and keeps the caller's letter case.
- `REQ-003`: The backend encodes `workflow` as one path segment.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify `canonical_workflow_id` to reject dot segments. | The trigger and read paths share it. | REQ-001 / AC-1 | `cicd_models.py` `canonical_workflow_id` has no `.`/`..` check (checked in Step 3) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_business.py` | Modify `handle_get_workflow_runs` to validate `workflow`. | It passes the raw value. | REQ-002 / AC-1 | `cicd_service_business.py` `handle_get_workflow_runs` passes `req.workflow` (checked in Step 3) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | Modify `get_workflow_runs` to quote the segment. | It interpolates the raw value. | REQ-003 / AC-2 | `cicd_service_github_actions.py` `get_workflow_runs` URL f-string (checked in Step 3) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Verified |
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Modify: add regression tests. | No traversal test exists. | REQ-001 / AC-1 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` holds the security cases (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify the command-specific guard text. | It must state the read path rejections. | REQ-002 / AC-1 | `mcp_04_03_rag-pipeline-and-cicd.md` Command-specific guard bullet (checked in Step 3) | none | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | Trigger-path guard | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `/`, `\`, `%`, `*`, `.`, `..` in `workflow` raise the authorization denial and send no request.
- `AC-2` (`REQ-003`): A valid file name or numeric ID sends the same URL as before; `?` and `#` stay inside the segment.

## Tests
- Handler test per rejected form asserting no request (REQ-001, REQ-002).
- URL test for `?`/`#` and case preservation (REQ-003).

## Documentation Impact
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (REQ-002).

## Assumptions
- Workflow file names are never `.` or `..`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify | Low | N/A | N/A | None |
| `scripts/mcp_servers/cicd/cicd_service_business.py` | Modify | Low | N/A | N/A | None |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify | Low | N/A | N/A | None |

## Design
- The handler calls `_canonical_or_denied` for validation only and passes the original string, so URLs for valid names are unchanged.
- Sibling URL builders take only integers or already-encoded identifiers in this server.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add the failing tests to `tests/mcp_servers/cicd/test_cicd_security_validation.py` (REQ-001).
   - [ ] Update `scripts/mcp_servers/cicd/cicd_models.py` (REQ-001).
   - [ ] Update `scripts/mcp_servers/cicd/cicd_service_business.py` (REQ-002).
   - [ ] Update `scripts/mcp_servers/cicd/cicd_service_github_actions.py` (REQ-003).
2. **Phase 2: Docs**
   - [ ] Update `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (REQ-002).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Unit | `uv run pytest tests/mcp_servers/cicd -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: A numeric ID below 1 on the read path is now denied instead of returning a GitHub 404. → **Mitigation**: Same rule as the trigger path, required by the Issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | 20261225-212010 |  |
| 2 | Docs | Completed | — | 20261225-212010 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-211802_01_scripts_mcp_servers_cicd_cicd_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211802_02_scripts_mcp_servers_cicd_cicd_service_business.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211802_03_scripts_mcp_servers_cicd_cicd_service_github_actions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211802_04_tests_mcp_servers_cicd_test_cicd_security_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211802_05_docs_22_mcp_mcp_04_03_rag-pipeline-and-cicd.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210818_cicdpath001_canonicalize-workflow-in-get.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-211559
- **Evidence revision**: db643740fea6bf8d58896fb8da39d9e3943e7fe4
- **Related target files**: `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `tests/mcp_servers/cicd/test_cicd_security_validation.py`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_models.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_business.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | 1 | AC-2 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-211802 -->

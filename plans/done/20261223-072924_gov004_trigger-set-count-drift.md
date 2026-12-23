## Goal
- Replace the stale trigger-set and scan-set counts in governance_04 with a dated, revision-anchored measurement.

## Priority
Low

## Scope
- **In-Scope**: The "Trigger set versus scan set" paragraph.
- **Out-of-Scope**: Changing the hook regex or scan set; re-measuring the dated percentages above the paragraph.
- **Dependencies**: `N/A: none`

## Background
The paragraph states undated counts in the present tense.

## Problem
The counts disagree with the repository.

## Reason for Change
The counts support the claim that the CI scan is the broader gate, so they must be reproducible.

## Implementation Intent
Measure at a named revision with the tool's own definitions and record date and revision in the section's existing style.

## Requirements
- `REQ-001`: The paragraph's counts match a measurement at the revision it names.
- `REQ-002`: The paragraph states the measurement date and revision.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify: update the counts and add date and revision in the `Trigger set versus scan set` paragraph. | The counts are stale and undated. | REQ-001, REQ-002 / AC-1 | `governance_04` L131-L134; `.pre-commit-config.yaml` `check-compat-shims` `files:`; `tools/check_compat_shims.py` `main()` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.pre-commit-config.yaml` | Hook regex. | REQ-001 |
| `tools/check_compat_shims.py` | Default scan set. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): Re-running the measurement at the named revision gives the stated counts, and the paragraph names date and revision.

## Tests
- `REQ-001`: re-run the measurement described in Design. No design branch is added.

## Documentation Impact
governance_04 is the change.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Overlap with other governance_04 Plans is compatible: they edit different sections.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Measurement: take the `files:` regex of hook `check-compat-shims`; match it against `git ls-tree -r --name-only HEAD`. Scanned = `.py` or `.md`, excluding `.md` under a `done/` component. Scan set = the scanned files under `scripts/`, `docs/`, `tests/`, `tools/`. Never triggered = scan set minus regex matches.
- Result at `8259fc6f7` (planning): regex 1,476; hook-scanned 1,475; scan set 1,643; never triggered 168 (166 `tools/*.py`, `scripts/eventbus/README.md`, `tools/TOOL_DESCRIPTIONS.md`). Re-measure at implementation time.
- Keep the analytical sentence: the hook's set is still the narrower one.
- Predictable fallout: not affected.

## Implementation steps
1. **Phase 1: Re-measure and update**
   - [ ] Measure as in Design, update the paragraph in `docs/00_governance/governance_04_documentation-checks.md`, and run the Validation plan commands (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_04_documentation-checks.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |

## Risks
- **Risk**: Untracked files change a filesystem count. → **Mitigation**: Measure from `git ls-tree` at the named revision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-measure and update | Completed | — | 20261223-095909 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093511_01_docs_00_governance_governance_04_documentation-checks.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003418_gov004_trigger-set-count-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072924
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `docs/00_governance/governance_04_documentation-checks.md` | 1 | AC-1 | Re-measurement | Explicit in issue |
| REQ-002 | Required Changes | `docs/00_governance/governance_04_documentation-checks.md` | 1 | AC-1 | Manual read | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093511 -->

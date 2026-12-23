## Goal
- Remove one of the two duplicate `"rfc3339-validator>=0.1.4"` declaration lines from `pyproject.toml` so the manifest is hygienic, while the resolved dependency set and `uv.lock` stay unchanged.

## Priority
Low

## Scope
- **In-Scope**:
  - Remove exactly one of the two identical `"rfc3339-validator>=0.1.4"` lines from the `dependencies` list in `pyproject.toml`.
- **Out-of-Scope**:
  - Any other dependency's version, order, or spelling.
  - Removing the `rfc3339-validator` dependency itself (it is required by the eventbus publish contract).
  - Lock-file regeneration (only verification, per Constraints).
  - Switching to a `jsonschema[format-*]` extra as an alternative declaration style.
- **Dependencies**: N/A: none

## Background
- `pyproject.toml` declares `rfc3339-validator>=0.1.4` twice: lines 15 and 18; both lines are byte-identical (re-verified against current source).
- The lock file already resolves it once: a single `name = "rfc3339-validator"` package block (`uv.lock` line 3882), listed once each in the normalized dependency and specifier lists (`uv.lock` lines 1884 and 1965), so the duplication has no effect on resolution today.
- The dependency is live, used implicitly: `scripts/eventbus/publish_route.py` (lines 28-30) builds a `jsonschema.FormatChecker()` whose date-time format registration requires the package; `tests/eventbus/test_eventbus_publish_contract.py` (lines 149-150) asserts the date-time enforcement. No direct `import rfc3339...` exists anywhere (`git grep "import rfc3339|from rfc3339" -- scripts/ tests/ tools/` returns nothing) because jsonschema discovers the package.

## Problem
A duplicated dependency declaration is a manifest hygiene defect. It also creates a silent drift hazard: a future edit could relax or bump one line while the other keeps the old constraint, and readers cannot tell which line is authoritative.

## Reason for Change
No time-critical trigger; the fix is trivial and safe. It is worth doing now because the manifests are under review after the 2026-12-23 repository analysis.

## Implementation Intent
Delete exactly one of the two identical lines. Do not change the version constraint, do not remove the dependency (it is required by the eventbus publish contract), and do not regenerate the lock file — the resolved set is unchanged, so `uv.lock` must stay as-is. If `uv lock --check` reports drift after the edit, stop and report instead of committing a regenerated lock.

## Requirements
- `REQ-001`: Remove exactly one of the two identical `"rfc3339-validator>=0.1.4"` lines from the `dependencies` list in `pyproject.toml`, leaving the resolved dependency set and `uv.lock` unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `pyproject.toml` | Modify by deleting exactly one of the two identical `"rfc3339-validator>=0.1.4"` lines in the `dependencies` list (line 15 or line 18). | Remove the duplicate dependency declaration (REQ-001). | `REQ-001` / `AC-1` | `rg -n "rfc3339-validator" pyproject.toml` shows identical lines 15 and 18; `uv.lock` resolves one package block (line 3882 `name = "rfc3339-validator"`) (checked in Step 3) | `tests/eventbus/test_eventbus_publish_contract.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/publish_route.py` | Confirm `rfc3339-validator` is live: the `jsonschema.FormatChecker()` date-time registration comment (lines 28-30); do not modify. | `REQ-001` |
| `uv.lock` | Confirm the resolved dependency set is unchanged (single `rfc3339-validator` package block, line 3882); it must remain untouched; do not modify. | `REQ-001` / `AC-3` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -c "rfc3339-validator" pyproject.toml` reports 1.
- `AC-2` (`REQ-001`): `git diff` shows exactly one deleted line in `pyproject.toml` and nothing else.
- `AC-3` (`REQ-001`): `uv lock --check` passes and `git diff -- uv.lock` is empty.
- `AC-4` (`REQ-001`): Validation gates pass: `uv run python tools/run_validation_gates.py` (includes the eventbus publish-contract tests).

## Tests
- No behavior change; no test is added or modified. The existing eventbus publish-contract test `tests/eventbus/test_eventbus_publish_contract.py` covers the date-time format enforcement and must keep passing as part of the validation gates (`REQ-001`).

## Documentation Impact
N/A: the comment in `scripts/eventbus/publish_route.py` (lines 28-29) already documents why `rfc3339-validator` is declared in `pyproject.toml`, and no `docs/*.md` mentions this dependency.

## Assumptions
- Both lines are identical (`"rfc3339-validator>=0.1.4"`), so removing either yields the same result.
- `uv` deduplicates the dependency set during resolution, so removing one duplicate line does not change the resolved set or `uv.lock` (verified: `uv.lock` holds a single `rfc3339-validator` package block and lists it once in the normalized dependency and specifier lists).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none — both dependency lines are identical, so removing either yields the same resolved set | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `pyproject.toml` | Modify | Low | N/A | N/A | not applicable (deploy.sh already cp's `pyproject.toml` at line 71; no cp-line change) |

## Design
- Trivial de-duplication; no design decision. Removing one of two identical declaration lines leaves the dependency set and the lock unchanged, because `uv` resolves the dependency set idempotently.
- `deploy/deploy.sh` already `cp`s `pyproject.toml` to `/opt/llm/` (line 71); this change adds or removes no file, so no `deploy.sh` edit is required. Because `uv.lock` is unchanged and the resolved dependency set is identical, there is no functional production change; the next deploy would sync the cleaned manifest harmlessly.
- No `scripts/` or `config/` file changes, so no deployment hand-off step is required.

## Implementation steps
1. **Phase 1: Deduplicate the dependency declaration**
   - [ ] Delete exactly one of the two identical `"rfc3339-validator>=0.1.4"` lines from the `dependencies` list in `pyproject.toml` (line 15 or line 18); do not reorder, reformat, or reword any other part of the file (`REQ-001`; row 1 `pyproject.toml`).
2. **Phase 2: Validation**
   - [ ] Run `uv lock --check` and confirm `git diff -- uv.lock` is empty; if it reports drift, stop and report rather than regenerating the lock (`REQ-001`; `AC-3`).
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm `AC-1` through `AC-4` (`REQ-001`; all rows).

### Release units
N/A: no release unit. Phase 1 is a single-line deletion whose result is independently checkable; Phase 2 runs the validation gates.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `pyproject.toml` | Static / manifest | `rg -c "rfc3339-validator" pyproject.toml` | Reports 1 | 2 (duplicate) before change |
| `pyproject.toml` | Static / VCS state | `git diff -- pyproject.toml` | Exactly one deleted line | Clean before change |
| `uv.lock` | Static / resolution | `uv lock --check` | Passes, no drift | Current at HEAD `4047e96b` |
| Repository gates | Integration (full suite) | `uv run python tools/run_validation_gates.py` | Pass | Pass at current HEAD `4047e96b` |

## Risks
- **Risk**: Removing the wrong line or accidentally editing the version constraint could change the resolved dependency set. → **Mitigation**: Both lines are byte-identical (`"rfc3339-validator>=0.1.4"`), so removing either yields the same result; `uv lock --check` plus an empty `git diff -- uv.lock` (`AC-3`) catches any drift, and the plan instructs the implementer to stop rather than regenerate if drift appears.
- **Risk**: A future edit could remove the dependency entirely, breaking the eventbus date-time format enforcement. → **Mitigation**: The plan removes only one duplicate line and explicitly forbids removing the dependency (Out-of-Scope); `tests/eventbus/test_eventbus_publish_contract.py` (lines 149-150) asserts the date-time enforcement and runs as part of the validation gates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete one of the two duplicate `rfc3339-validator>=0.1.4` lines from `pyproject.toml` | Completed | — | 20261224-011534 |  |
| 2 | Run `uv lock --check` and the validation gates; confirm acceptance criteria | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-232828_01_pyproject.toml.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-220948_dep002_dedupe-rfc3339-dependency.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-225247
- **Evidence revision**: 4047e96b14f3e246c565ac6e225e31ef93eaeee8
- **Related target files**: `pyproject.toml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; evidence: pyproject.toml lines 15 and 18 are identical rfc3339-validator declarations, uv.lock resolves a single package block (line 3882) | `pyproject.toml` | 1 | AC-1 | `tests/eventbus/test_eventbus_publish_contract.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-232828 -->

## Goal
- Remove the two tracked npm manifest files (`package.json`, `package-lock.json`) and the orphaned `node_modules/` entry from `.gitignore`, leaving the repository Python-only with no dead JavaScript build artifacts.

## Priority
Low

## Scope
- **In-Scope**:
  - Remove `package.json` and `package-lock.json` from version control.
  - Remove the orphaned `node_modules/` line from `.gitignore`.
  - Delete the local untracked `node_modules/` directory (working-tree artifact).
- **Out-of-Scope**:
  - Python dependency management; `pyproject.toml` and `uv.lock` must not change.
  - The generic `node_modules` directory-name filters inside `tools/check_module_size.py` (`SKIP_DIRS`) and `tools/detect_stale_references.py` (excluded-directory list); they stay untouched.
  - Editing archived historical plans or issues under `issues/done/` and `plans/done/` that mention these files.
  - Adding or changing any CI workflow step.
- **Dependencies**: N/A: none

## Background
- `package.json` and `package-lock.json` were added by commit `f54755d56` (2026-07-11, "ci: add GitHub Actions workflow, tox config, and npm dependencies") together with the initial GitHub Actions setup; `git log -- package.json` shows exactly this one commit.
- The only dependency declared is `@ai-sdk/openai-compatible` (`^3.0.7`).
- No consumer exists anywhere in the repository (all re-verified against current source):
  - `rg -i "node|npm" .github/workflows/ci.yml` returns no matches.
  - `rg -l "package.json" scripts/ tools/ deploy/ .github/` returns no matches.
  - `git grep "ai-sdk" -- scripts/ tools/ docs/` returns no matches. The case-insensitive `OpenAI-compatible` docstring hits in `scripts/shared/json_utils.py` and `scripts/shared/types.py` are descriptive Python text about the OpenAI chat API response format, not references to the npm `@ai-sdk/openai-compatible` package.
  - The single `deploy/build_binaries.sh` hit from a case-insensitive search is the substring `node ` inside the Japanese comment "全名前が同一 inode を共有するため" (line 519), a false positive.
- The local `node_modules/` tree is untracked and gitignored (`.gitignore` line 231, `node_modules/`).
- The only in-repo mention of `package-lock.json` outside the files themselves is an archived historical plan (`plans/done/20260629-094141_plan.md`), which is a historical record and must not be edited.

## Problem
Two tracked npm manifest files with zero consumers. They mislead readers into thinking the repository contains a JavaScript component and add noise to every dependency and hygiene review.

## Reason for Change
No time-critical trigger; this is pure hygiene. The removal is safe, self-contained, and fits the current workflow-improvement cleanup wave.

## Implementation Intent
Delete the two manifest files from version control, drop the now-orphaned `node_modules/` entry from `.gitignore`, and delete the local untracked `node_modules/` directory. No code or configuration change. Per the owner-guided review of the Issue's Unresolved Questions, proceed with the deletion: the repository is Python-only, the package was bundled with generic CI/tox scaffolding rather than a dedicated feature, and the deletion is reversible with a single `git revert` if an external consumer is ever identified.

## Requirements
- `REQ-001`: Remove `package.json` and `package-lock.json` from version control and delete the local untracked `node_modules/` directory that was the only consumer artifact.
- `REQ-002`: Remove the now-orphaned `node_modules/` entry from `.gitignore`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `package.json` | Delete the tracked npm manifest; it is the source of the orphaned `node_modules/` tree. | Remove a tracked JavaScript manifest with zero consumers (REQ-001). | `REQ-001` / `AC-1` | `git ls-files package.json` lists it; content declares only `@ai-sdk/openai-compatible`; `git grep "ai-sdk" -- scripts/ tools/ docs/` returns nothing (checked in Step 3) | None: no test consumes it | Verified |
| `package-lock.json` | Delete the tracked lock file; it locks the removed manifest's sole dependency. | Remove the lock file whose only dependency is the removed manifest (REQ-001). | `REQ-001` / `AC-1` | `git ls-files package-lock.json` lists it; `rg -l "package-lock" .` shows only this file, the Issue, and the archived `plans/done/20260629-094141_plan.md` (checked in Step 3) | None: no test consumes it | Verified |
| `.gitignore` | Modify by removing the single orphaned `node_modules/` line (line 231). | The `node_modules/` entry exists only to ignore the artifact of the removed manifests (REQ-002). | `REQ-002` / `AC-3` | `.gitignore` line 231 is `node_modules/`, a standalone line between `.aider*` and a blank line (checked in Step 3) | None | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size.py` | Confirm the generic `node_modules` entry in `SKIP_DIRS` (line 47) is a directory-name filter that stays valid after deletion; do not modify. | `REQ-001` / Out-of-Scope |
| `tools/detect_stale_references.py` | Confirm `node_modules` in the excluded-directory set (line 250) is a directory-name filter that stays valid after deletion; do not modify. | `REQ-001` / Out-of-Scope |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `package.json` and `package-lock.json` are absent from the working tree and from `git ls-files`.
- `AC-2` (`REQ-001`): No tracked source references them: `rg -l "package\.json|ai-sdk" scripts/ tools/ deploy/ .github/ docs/ init.d/ conf.d/` returns nothing.
- `AC-3` (`REQ-002`): `.gitignore` no longer contains a `node_modules/` entry.
- `AC-4` (`REQ-001`): The local `node_modules/` directory is deleted from the working tree.
- `AC-5` (`REQ-001`, `REQ-002`): `pyproject.toml` and `uv.lock` are unchanged (`git diff -- pyproject.toml uv.lock` is empty).
- `AC-6` (`REQ-001`, `REQ-002`): Validation gates pass: `uv run python tools/run_validation_gates.py`.

## Tests
- No behavior change; no test is added or modified. The repository validation gates (`uv run python tools/run_validation_gates.py`) must pass, confirming no existing test or checker regresses (`REQ-001`, `REQ-002`).

## Documentation Impact
N/A: no `docs/*.md` references these files (`git grep "ai-sdk" -- docs/` returns nothing). The only mention of `package-lock.json` outside the files is the archived plan `plans/done/20260629-094141_plan.md`, a historical record that must not be edited.

## Assumptions
- The repository is Python-only: `git ls-files '*.js' '*.ts' '*.tsx' '*.jsx' '*.mjs' '*.cjs'` returns zero files, and no CI step invokes npm.
- The `@ai-sdk/openai-compatible` npm package has no consumer inside the repository; the `OpenAI-compatible` docstring matches in `scripts/shared/` are descriptive Python text, not SDK references.
- Deletion is reversible: if an external consumer is later identified, a single `git revert` of the removal commit restores the files.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Was `@ai-sdk/openai-compatible` added for a planned JavaScript tooling feature that lives outside this repository? | Owner/external knowledge; not determinable from the repository. | Proceed with deletion per the owner-guided recommendation (repository is Python-only; the package was bundled with generic CI scaffolding in commit `f54755d56`; deletion is reversible via `git revert`). If the owner later names an external consumer, revert the removal commit and close this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `package.json` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `package-lock.json` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `.gitignore` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Pure removal; no design decision. The generic `node_modules` directory-name filters in `tools/check_module_size.py` (`SKIP_DIRS`, line 47) and `tools/detect_stale_references.py` (excluded-directory set, line 250) are directory-name filters independent of whether the manifests are tracked; they remain valid after deletion and stay untouched (Out-of-Scope).
- No `scripts/` or `config/` file changes, so no deployment step is required.

## Implementation steps
1. **Phase 1: Remove unused npm artifacts**
   - [ ] Remove `package.json` and `package-lock.json` from version control with `git rm` (`REQ-001`; rows 1-2 `package.json`, `package-lock.json`).
   - [ ] Delete the local untracked `node_modules/` working-tree directory (`REQ-001`; artifact of row 1 `package.json`).
   - [ ] Remove the `node_modules/` line from `.gitignore` (`REQ-002`; row 3 `.gitignore`).
2. **Phase 2: Validation**
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm `AC-1` through `AC-6` (`REQ-001`, `REQ-002`; all rows).
   - [ ] Confirm `git diff -- pyproject.toml uv.lock` is empty (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit. Phase 1 is a single atomic cleanup whose deletions do not break any caller or test until Phase 2 runs the gates; each acceptance criterion is independently checkable.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `package.json`, `package-lock.json` | Static / VCS state | `git ls-files package.json package-lock.json` | No output (files untracked) | Files tracked before change |
| `.gitignore` | Static | `rg -n "node_modules" .gitignore` | No output | Line 231 `node_modules/` before change |
| Repository gates | Integration (full suite) | `uv run python tools/run_validation_gates.py` | Pass | Pass at current HEAD `4047e96b` |

## Risks
- **Risk**: An external JavaScript consumer outside this repository relies on `@ai-sdk/openai-compatible` and breaks when the manifests are removed. → **Mitigation**: The repository is Python-only with zero in-repo consumers (verified); the deletion is a single commit that a `git revert` fully restores. The owner-guided recommendation is to proceed (UNK-01, non-blocking).
- **Risk**: Removing the `node_modules/` `.gitignore` line could let a stray local `node_modules/` be tracked later. → **Mitigation**: Phase 1 also deletes the local untracked `node_modules/` directory, and the generic directory-name filters in `tools/` still exclude `node_modules` from scans; no future Python work creates a `node_modules/` tree.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove `package.json`, `package-lock.json`, the local `node_modules/` directory, and the `.gitignore` `node_modules/` line | Completed | — | 20261224-011520 |  |
| 2 | Run validation gates and confirm acceptance criteria | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-231513_01_package.json.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-231513_02_package-lock.json.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-231513_03_.gitignore.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-220650_dep001_remove-unused-npm-artifacts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-223820
- **Evidence revision**: 4047e96b14f3e246c565ac6e225e31ef93eaeee8
- **Related target files**: `package.json`, `package-lock.json`, `.gitignore`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes and Background consumer-scan; evidence: `git ls-files` lists both manifests, `git grep ai-sdk` over scripts/ tools/ docs/ returns no matches | `package.json` | 1 | AC-1 | Validation plan: `git ls-files` absence check plus `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes and Background consumer-scan; evidence: `git ls-files` lists both manifests, `git grep ai-sdk` over scripts/ tools/ docs/ returns no matches | `package-lock.json` | 1 | AC-1 | Validation plan: `git ls-files` absence check plus `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; evidence: `.gitignore` line 231 is the standalone `node_modules/` entry | `.gitignore` | 1 | AC-3 | Validation plan: `rg -n node_modules .gitignore` returns nothing | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-231513 -->

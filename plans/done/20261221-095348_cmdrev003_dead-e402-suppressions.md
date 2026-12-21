## Goal
- Delete the four unused `noqa: E402` directives in `scripts/agent/commands/cmd_config.py` and correct the `pyproject.toml` E402 comment so it names only sites that still need the ignore.

## Priority
Medium

## Scope
- **In-Scope**: The four directives at lines 21, 23, 24, and 25 of `scripts/agent/commands/cmd_config.py`; the E402 comment block above `ignore = ["E501", "E402"]` in `pyproject.toml`, re-measured before it is restated.
- **Out-of-Scope**: Enabling `RUF100` repo-wide; the remaining E402 findings in `scripts/eventbus/`, `tests/`, and `tools/` (separate debt); removing the `E402` ignore entry; the `E501` entry.
- **Dependencies**: Repeats the fix pattern of the earlier crawler-side dead-suppression cleanup (crawlrev005, landed); nothing open blocks this Plan.

## Background
- `uv run ruff check --isolated --select E402 scripts/agent/commands/cmd_config.py` reports "All checks passed!"; `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` reports exactly four RUF100 findings, all in `cmd_config.py` (lines 21, 23, 24, 25). The imports already sit in the top block after `from __future__` and `typing`.
- `pyproject.toml` lines 112-116 say 28 findings remain (5 in `scripts/eventbus/`, 23 in `tests/`), measured 2026-12-17, and that `cmd_config.py` "has working pragmas, so the entry is load-bearing".
- Re-measured in this cycle: `uv run ruff check --isolated --select E402 scripts tests` reports 28 findings (5 in `scripts/eventbus`, 23 in `tests`: 14 `tests/db`, 4 `tests/tools`, 3 `tests/agent/services`, 2 `tests/agent/shared`), so the counts are still current. The same isolated run over `tools` reports 17 more findings (for example `tools/sync_plan_workitem_status.py` lines 34-35), which the comment does not name although they also rely on the ignore through the pre-commit `ruff` hook, which has no path filter.

## Problem
A dead suppression stays under a justification that cites it as the reason the repo-wide ignore exists, and the replacement justification would be incomplete if it named only the eventbus and tests sites.

## Reason for Change
Each suppression must suppress something real and each configuration justification must name current load-bearing sites (the suppression governance posture of `skills/python-lint-typecheck`).

## Implementation Intent
Delete the four directives, then rewrite the comment to name the current load-bearing sites with figures re-measured by the command the comment cites, including the `tools/` sites the Issue did not list.

## Requirements
- `REQ-001`: No `noqa: E402` directive remains under `scripts/agent/commands/`.
- `REQ-002`: The `pyproject.toml` E402 comment no longer cites `cmd_config.py`, and names the current load-bearing sites (`scripts/eventbus/`, `tests/`, and `tools/`) with figures re-measured at implementation with the command the comment states.
- `REQ-003`: The `E402` entry in `ignore`, the `RUF100` deferral comment, and every other `pyproject.toml` setting stay unchanged.
- `REQ-004`: `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` reports no finding and `uv run ruff check scripts/agent/commands` stays clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config.py` | Modify lines 21, 23, 24, and 25 to remove the trailing `# noqa: E402`. | The directives suppress nothing (RUF100 reports them unused). | REQ-001, REQ-004; AC-1, AC-3 | `scripts/agent/commands/cmd_config.py` lines 21-25 and the `RUF100` run over `scripts/agent/commands` (4 findings) (checked in Step 2) | N/A: lint-only row | Verified |
| `pyproject.toml` | Modify the E402 comment (lines 112-116) to name current load-bearing sites; the `ignore` list is unchanged. | The comment names `cmd_config.py` as load-bearing and omits the `tools/` sites. | REQ-002, REQ-003; AC-2 | `pyproject.toml` lines 109-117; isolated E402 runs over `scripts tests` (28) and `tools` (17) (checked in Step 2) | N/A: configuration row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.pre-commit-config.yaml` | The `ruff` hook has no path filter, so `tools/` files are linted at commit. | REQ-002 |
| `tools/check_suppression_justification.py` | The governance checker that must stay passing (it passes at HEAD). | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "noqa: E402" scripts/agent/commands` finds nothing.
- AC-2 (REQ-002, REQ-003): The comment does not contain `cmd_config.py`, names `scripts/eventbus/`, `tests/`, and `tools/` with the re-measured counts, and `git diff` shows no other `pyproject.toml` change.
- AC-3 (REQ-004): The RUF100 command over `scripts/agent/commands` reports no finding and `uv run ruff check scripts/agent/commands` reports "All checks passed".
- AC-4 (REQ-003): `uv run python tools/check_suppression_justification.py` still passes.

## Tests
- `REQ-001`, `REQ-004`: the two ruff commands above; `uv run ruff format --check scripts/agent/commands/cmd_config.py`.
- `REQ-002`, `REQ-003`: re-run the cited E402 measurement for `scripts tests` and `tools`, and `uv run python tools/check_suppression_justification.py`.
- No pytest run (lint and configuration change only, matching the Issue's Testing Expectations).

## Documentation Impact
N/A: the `pyproject.toml` comment is the documentation, and a search for `cmd_config.py` and `E402` under `docs/` finds no page that depends on it (checked in Step 2).

## Assumptions
- The `tools/` E402 findings count as load-bearing because the pre-commit `ruff` hook lints changed `tools/` files without a path filter; the CI `lint` job covers `scripts/` only (`.github/workflows/ci.yml`).
- The two figures 5 and 23 stay current; the total and the `tools/` figure are re-measured when the comment is written, because the Issue's own instruction is to re-measure before restating.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the `tools/` sites named in the comment. | The Issue lists only eventbus and tests. | The Plan names them because they depend on the ignore; the owner may drop the clause at plan review. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_config.py` | Modify | Low: trailing comments | 2 | High (87% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Low: comment only | 5 | High (95% single author) | not applicable (not rsynced) |

## Design
- Path A (2 rows, no interface or schema change). Direct verification: the four directives sit on top-block imports after `from __future__ import annotations`, `import logging`, and `from typing import TYPE_CHECKING`; deleting a comment cannot change imports, and `ruff check` with the repo configuration (E402 ignored) is unaffected.
- Fallout: no code is added, so the module size gate and pinned counts do not apply; `pyproject.toml` is not a covered instruction file; no tool inventory or generated block changes.
- Alternative rejected: enabling `RUF100` repo-wide; the deferral decision (224 findings) stands.
- diff-cover baseline: not run; the only `scripts/` change deletes trailing comments and the tree is clean against `master`, so there are no changed executable lines.

## Implementation steps
1. **Phase 1: Suppression cleanup**
   - [ ] Delete the four trailing `# noqa: E402` directives (`REQ-001`; `scripts/agent/commands/cmd_config.py`).
   - [ ] Re-measure the E402 findings for `scripts tests` and `tools`, then rewrite the comment (`REQ-002`, `REQ-003`; `pyproject.toml`).
2. **Phase 2: Deployment & Verification**
   - [ ] Run the ruff commands, the suppression checker, and `uv run python tools/run_validation_gates.py` (`REQ-004`; `scripts/agent/commands/cmd_config.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/commands/cmd_config.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/cmd_config.py` | Lint | `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` and `uv run ruff check scripts/agent/commands` | No RUF100 finding; all checks passed. |
| `pyproject.toml` | Lint and governance | `uv run python tools/check_suppression_justification.py` | Pass. |
| Both rows | Gates | `uv run python tools/run_validation_gates.py` | The selected gates pass. |

## Risks
- **Risk**: Deleting a directive turns out to matter for another tool. → **Mitigation**: The E402 rule is ignored in the configuration and an isolated `--select E402` run passes on the file, so no rule consumes the directives; the lint commands in the Validation plan confirm it.
- **Risk**: The restated counts drift again. → **Mitigation**: The comment names the measurement command and date, as it does now.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Suppression cleanup: four directives and the comment | Completed | — | 20261221-192600 | Documents 01/02 executed in order; tools/ figure re-measured at implementation as 16 (Plan recorded 17, stale); comment rewritten with date 2026-12-21. |
| 2 | Deployment and verification | Completed | — | 20261221-192600 | No docs/ page depends on the comment (rg finds none); no runtime deployment impact (lint configuration only); gates Pass; targeted 52 passed; batch-end full suite 20303 passed, diff coverage 100%. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-103354_01_scripts_agent_commands_cmd_config.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261221-103354_02_pyproject.toml.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-031937_cmdrev003_dead-e402-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095348
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/commands/cmd_config.py`, `pyproject.toml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/commands/cmd_config.py` | 1, 2 | AC-1, AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria 1 and 2 | `scripts/agent/commands/cmd_config.py` | 1, 2 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Required Changes 2; Implementation Intent (tools/ sites added from re-measurement) | `pyproject.toml` | 1 | AC-2 | N/A | Derived from confirmed evidence |
| REQ-003 | Constraints; Out of Scope | `pyproject.toml` | 1 | AC-2 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-103354 -->

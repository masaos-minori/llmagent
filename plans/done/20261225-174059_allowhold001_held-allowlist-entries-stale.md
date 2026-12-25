## Goal
- Remove the three held entries (`ack_route.py`, `route_helpers.py`, `github_server.py`) from `DEFAULT_ALLOWLIST` (36 to 33) by deleting two obsolete markers, moving three deferred imports to module level, and justifying the one deferred import that has a real reason, then update the rule text that describes the held class.

## Priority
Low

## Scope
- **In-Scope**: two obsolete `noqa` deletions (`F401`, `F821`); three import moves; one em-dash justification; three allowlist entries and their comment; the held-class sentence in `rules/coding.md`; eventbus and github-server verification; a deploy hand-off.
- **Out-of-Scope**: the other allowlist entries (the 32 test entries and the detector-fixture entry); the `db_conn` deferred import's design (it stays deferred); any behavior change in the eventbus or the GitHub server; running the deploy.
- **Dependencies**: N/A: none

## Background
`plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md` justified the six verifiable sites and kept three entries whose markers had no verifiable reason (its Design item 8). The allowlist skips a file entirely, so these entries also hide new violations in these files. At HEAD `eadadb91c` the empty-allowlist run reports six findings in the three files, and the held-class sentence exists in `tools/check_suppression_justification.py:43-48` and `rules/coding.md:42` (checked in Step 2).

## Problem
Measured in Step 2: (a) `scripts/eventbus/route_helpers.py:15` `# noqa: F401` and `scripts/mcp_servers/github/github_server.py:65` `# noqa: F821` suppress nothing: `uv run ruff check --select F401,F821` reports nothing on either file with the marker removed, and `uv run mypy --no-namespace-packages` passes on both. (b) `PLC0415` is not an enabled rule (`pyproject.toml` selects `E,W,F,I,UP,BLE001`), so the four `# noqa: PLC0415` markers suppress nothing; the Issue's claim that no test patches the imports is wrong for one of them. (c) A probe moved the imports to module level (applied and reverted): `scripts/eventbus/ack_route.py:88` (`delivery_repo.ack_event_for_consumer`) is redundant to defer because the module already imports `eventbus.delivery_repo` at the top (`:19`), `scripts/eventbus/ack_route.py:191` (`eventbus.dlq`) and `scripts/eventbus/route_helpers.py:217` (`orjson`, a declared dependency, `pyproject.toml:13`) import cleanly with no cycle, and `lint-imports` kept all 10 contracts; but moving `scripts/eventbus/route_helpers.py:171` (`eventbus.db_conn.get_db_lock`, `is_shutting_down`) broke 2 tests of `tests/eventbus/test_eventbus_route_helpers_metrics.py` because they replace `eventbus.db_conn.get_db_lock` (`:224`) and a top-level import binds the name before the replacement.

## Reason for Change
The allowlist is meant to shrink, and the three entries mask any new unjustified suppression in files that are changed often (`github_server.py` 16 commits in 30 days).

## Implementation Intent
Delete the two obsolete markers, move the three safe imports to module level and drop their markers, keep `db_conn` deferred with a true justification (resolved at call time so the module-level lock getter can be replaced), remove the three entries, and shorten the held-class text in the tool comment and in `rules/coding.md`. Path B: five files and eventbus behavior to re-verify; procedure route.

## Requirements
- `REQ-001`: `route_helpers.py`: delete `# noqa: F401` at `:15`, move `import orjson` from `_row_to_dict` to module level, and keep the `eventbus.db_conn` import in `run_with_db_lock` deferred with `# noqa: PLC0415 — resolved at call time so tests can replace eventbus.db_conn.get_db_lock`.
- `REQ-002`: `ack_route.py`: move `ack_event_for_consumer` (`:88`) into the top-level `eventbus.delivery_repo` import and `is_promotable`, `promote_single` (`:191`) into a top-level `eventbus.dlq` import; no marker remains.
- `REQ-003`: `github_server.py`: delete `# noqa: F821` at `:65`; no other line changes.
- `REQ-004`: `DEFAULT_ALLOWLIST` loses the three entries (36 to 33) and the comment above it drops the held-class bullet, after the three files report no finding under an empty allowlist.
- `REQ-005`: `rules/coding.md` Suppression governance no longer lists held `scripts/` entries as an accepted class; the two remaining classes and the removal rule stay.
- `REQ-006`: No behavior change: the eventbus suite, the GitHub server tests, `lint-imports`, ruff and mypy pass.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Delete the `F401` marker (`:15`); move `orjson` to the import block; justify the `db_conn` deferral at `:171`; drop the marker at `:217`. | Two obsolete or removable markers and one deferral that needs its true reason. | REQ-001, REQ-006; AC-1, AC-4 | `scripts/eventbus/route_helpers.py:15,171,217`; `tests/eventbus/test_eventbus_route_helpers_metrics.py:205,224` (checked in Step 2) | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Verified |
| `scripts/eventbus/ack_route.py` | Move the two deferred imports to the top-level import block and drop both markers. | The markers suppress nothing and the deferral has no reason (module already imported, no cycle). | REQ-002, REQ-006; AC-1, AC-4 | `scripts/eventbus/ack_route.py:19,88,191` (checked in Step 2) | `tests/eventbus/test_eventbus_ack_nack.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Delete the `F821` marker at `:65`. | The marker is obsolete: `GitHubConfig` is imported at `:30-32`. | REQ-003, REQ-006; AC-1, AC-4 | `scripts/mcp_servers/github/github_server.py:30-32,65` (checked in Step 2) | `tests/mcp_servers/github` | Verified |
| `tools/check_suppression_justification.py` | Remove the three entries from `DEFAULT_ALLOWLIST` and the held-class bullet of the comment above it. | The entries hide new violations in files that no longer need them. | REQ-004; AC-1, AC-2 | `tools/check_suppression_justification.py:43-56` (checked in Step 2) | `tests/tools/test_check_suppression_justification.py` | Verified |
| `rules/coding.md` | Drop the held `scripts/` entries from the accepted-entry classes in Suppression governance. | The rule text must match the allowlist. | REQ-005; AC-3 | `rules/coding.md:42` (checked in Step 2) | `tools/run_validation_gates.py` docs checks | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Read-only: the test that replaces `eventbus.db_conn.get_db_lock` (`:205,224`), the reason `db_conn` stays deferred. | REQ-001 |
| `pyproject.toml` | Read-only: ruff `select` (no `PLC0415`) and the `orjson` dependency (`:13`). | REQ-001, REQ-002 |
| `.importlinter` | Read-only: the 10 import contracts the moves must keep. | REQ-002, REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003): `uv run python tools/check_suppression_justification.py --allowlist <empty file>` reports no finding for the three `scripts/` files (baseline: 6 findings in them), and `rg -n 'PLC0415|F401|F821' <the three files>` shows only the justified `db_conn` marker.
- `AC-2` (REQ-004): the parsed `DEFAULT_ALLOWLIST` has 33 entries (baseline 36); the empty-allowlist run totals 296 findings (304 at plan time, minus the 2 removed by the suppr006 fix that landed before this implementation, minus the 6 findings above); `uv run python tools/check_suppression_justification.py` reports no new finding.
- `AC-3` (REQ-005): `rg -n 'held until a verifiable reason' rules/coding.md` reports no match (baseline: 1 match).
- `AC-4` (REQ-006): `uv run pytest tests/eventbus -q -n logical` (baseline 765 passed), `uv run pytest tests/mcp_servers/github -q -n logical` (baseline 647 passed), `PYTHONPATH=scripts uv run lint-imports` (10 kept), `uv run ruff check` and `uv run mypy --no-namespace-packages` on the three files all pass.

## Tests
No new test: the change removes comments and moves imports without changing behavior; verification is the existing eventbus and GitHub server suites (`REQ-006`) and the suppression detector (`REQ-001` to `REQ-004`). The `db_conn` seam is already pinned by `test_contended_call_waits_and_increments_contention_counter` (`REQ-001`).

## Documentation Impact
`rules/coding.md` changes (`REQ-005`); no `docs/` file names the held class (`rg -n 'held until a verifiable' docs` reports none, checked in Step 2).

## Assumptions
- `from eventbus.dlq import ...` at module level in `ack_route.py` is safe at application startup: the probe imported `eventbus.app` with the move and the eventbus suite passed apart from the `db_conn` case.
- Keeping `eventbus.db_conn` deferred is the smallest change that preserves the tests' replacement seam; making it a module-attribute access (`db_conn.get_db_lock()`) would also work but changes more lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the deferred imports hid a startup-cost reason. | Not measured. | Recommended and adopted: treated as no reason: the probe showed the modules already load at app import (`eventbus.app` imports `ack_route`, which imports `delivery_repo`); not blocking. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Modify | High: imported by 10 eventbus modules; one import moves and comments change, no signature | 5 | High (100% single author) | not applicable (rsynced); the binary is rebuilt at deploy |
| `scripts/eventbus/ack_route.py` | Modify | Medium: imported by `eventbus.app` only | 3 | High (100% single author) | not applicable (rsynced); the binary is rebuilt at deploy |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low: one comment deleted; high churn | 16 | High (97% single author) | not applicable (rsynced); the binary is rebuilt at deploy |
| `tools/check_suppression_justification.py` | Modify | Low: used by the validation gate and pre-commit | 4 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: rule text | 8 | High (97% single author) | not applicable (not rsynced) |

## Design
1. Split by evidence, not by file: each of the six sites gets the outcome its measurement supports (delete 2, move 3, justify 1).
2. `db_conn` stays deferred because tests replace `eventbus.db_conn.get_db_lock`; the justification states that true reason.
3. The empty-allowlist expected total follows the earlier plan's counting (304 before): removing 5 markers and 1 justification leaves the db_conn marker justified, so 304 − 2 (suppr006 fix landed first) − 6 = 296.
4. Order: the three `scripts/` rows first (each re-verified with the empty-allowlist run), then the allowlist, then the rule text, so no entry is removed before its file is clean.
5. Step 2 corrections to the Issue: the claim "no test patches them" is false for `scripts/eventbus/route_helpers.py:171`, and the expected count of three imports to decide is four (one stays).
6. Deploy: the three `scripts/` rows change the eventbus and GitHub server binaries, so the last step is a hand-off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision.
7. Overlap: no other open Plan targets these files (`check_plan_target_overlaps.py` reports none).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-run the empty-allowlist detector and confirm the six findings in the three files (REQ-001, REQ-002, REQ-003; `scripts/eventbus/route_helpers.py`, `scripts/eventbus/ack_route.py`, `scripts/mcp_servers/github/github_server.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Edit `route_helpers.py`: delete the `F401` marker, move `orjson`, justify `db_conn` (REQ-001; `scripts/eventbus/route_helpers.py`)
   - [ ] Edit `ack_route.py`: move the two imports and drop the markers (REQ-002; `scripts/eventbus/ack_route.py`)
   - [ ] Edit `github_server.py`: delete the `F821` marker (REQ-003; `scripts/mcp_servers/github/github_server.py`)
   - [ ] Remove the three allowlist entries and the held-class comment bullet (REQ-004; `tools/check_suppression_justification.py`)
   - [ ] Remove the held class from the rule text (REQ-005; `rules/coding.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the eventbus and GitHub suites, `lint-imports`, ruff, mypy, the detector with an empty allowlist, and the standard validation gates (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006; all five target files)
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision and has an approval gate (REQ-006; `scripts/eventbus/route_helpers.py`, `scripts/eventbus/ack_route.py`, `scripts/mcp_servers/github/github_server.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| three `scripts/` files | Detector | `uv run python tools/check_suppression_justification.py --allowlist <empty file>` | no finding in the three files; total 296 | 6 findings in them; total 304 at plan time (302 after the suppr006 fix) |
| `tools/check_suppression_justification.py` | Content | parse `DEFAULT_ALLOWLIST`; `uv run pytest tests/tools/test_check_suppression_justification.py -q` | 33 entries; 14 passed | 36 entries; 14 passed |
| `scripts/eventbus` | Unit | `uv run pytest tests/eventbus -q -n logical` | all pass | 765 passed (2026-12-25; a probe that also moved the `db_conn` import failed 2 of them) |
| GitHub server | Unit | `uv run pytest tests/mcp_servers/github -q -n logical` | all pass | 647 passed (2026-12-25) |
| imports and types | Static | `PYTHONPATH=scripts uv run lint-imports`; `uv run ruff check` and `uv run mypy --no-namespace-packages` on the three files | 10 kept; clean | 10 kept; clean |
| `rules/coding.md` | Content | `rg -n 'held until a verifiable reason' rules/coding.md` | no match | 1 match |
| diff-cover baseline (Step 5 record) | Coverage floor | `rules/toolchain.md` section 7 after the implementation run | moved lines covered by the eventbus suite | not run at plan time: only import positions and comments change, no new executable line |

## Risks
- **Risk**: a module-level `eventbus.dlq` import changes startup order of `ack_route` → **Mitigation**: the probe imported `eventbus.route_helpers`, `eventbus.ack_route` and `eventbus.app` and ran the eventbus suite; `lint-imports` keeps all contracts
- **Risk**: the justification for the `db_conn` deferral rots if the tests stop replacing the getter → **Mitigation**: the marker names the test seam; `test_contended_call_waits_and_increments_contention_counter` fails first if the deferral is removed
- **Risk**: a `scripts/` change is not live until deploy → **Mitigation**: the plan ends with a hand-off to `skills/deploy/SKILL.md`; nothing is deployed by this Plan
- **Risk**: `github_server.py` has high churn (16 commits in 30 days) → **Mitigation**: the edit is one comment on one line and is committed immediately after verification

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the detector baseline (`tools/check_suppression_justification.py`) | Completed | 20261225-200723 | 20261225-200723 |  |
| 2 | Edit `scripts/eventbus/route_helpers.py` | Completed | — | 20261225-200705 |  |
| 3 | Edit `scripts/eventbus/ack_route.py` | Completed | 20261225-200723 | 20261225-200723 |  |
| 4 | Edit `scripts/mcp_servers/github/github_server.py` | Completed | 20261225-200723 | 20261225-200723 |  |
| 5 | Remove the allowlist entries (`tools/check_suppression_justification.py`) | Completed | 20261225-200723 | 20261225-200723 |  |
| 6 | Edit `rules/coding.md` | Completed | 20261225-200723 | 20261225-200723 |  |
| 7 | Run the verification and gates (all five target files) | Completed | 20261225-200723 | 20261225-200723 |  |
| 8 | Deploy hand-off (user decision) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-194051_01_scripts_eventbus_route_helpers.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261225-194051_02_scripts_eventbus_ack_route.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261225-194051_03_scripts_mcp_servers_github_github_server.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261225-194051_04_tools_check_suppression_justification.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-194051_05_rules_coding.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164932_allowhold001_held-allowlist-entries-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25
- **Evidence revision**: eadadb91c1fd67a40353a5af16f3cdc8453f2eed
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/ack_route.py`, `scripts/mcp_servers/github/github_server.py`, `tools/check_suppression_justification.py`, `rules/coding.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem (a)(c); `scripts/eventbus/route_helpers.py:15,171,217` | `scripts/eventbus/route_helpers.py` | Phase 2 step 1 | AC-1, AC-4 | Validation plan rows 1, 3, 5 | Confirmed by repository evidence |
| REQ-002 | Problem (c); `scripts/eventbus/ack_route.py:19,88,191` | `scripts/eventbus/ack_route.py` | Phase 2 step 2 | AC-1, AC-4 | Validation plan rows 1, 3, 5 | Confirmed by repository evidence |
| REQ-003 | Problem (a); `scripts/mcp_servers/github/github_server.py:65` | `scripts/mcp_servers/github/github_server.py` | Phase 2 step 3 | AC-1, AC-4 | Validation plan rows 1, 4, 5 | Explicit in issue |
| REQ-004 | Issue Required Changes bullet 3 | `tools/check_suppression_justification.py` | Phase 2 step 4 | AC-1, AC-2 | Validation plan rows 1, 2 | Explicit in issue |
| REQ-005 | Issue Documentation Impact | `rules/coding.md` | Phase 2 step 5 | AC-3 | Validation plan row 6 | Explicit in issue |
| REQ-006 | Issue Constraints and Acceptance Criteria | all five target files | Phase 3 | AC-4 | Validation plan rows 3, 4, 5, 7 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-194051 -->

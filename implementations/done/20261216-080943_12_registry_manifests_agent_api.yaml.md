## Goal

- Manifest regeneration (tool-owned): `uv run python tools/generate_reference_table.py --manifests` indexes the new public `LogWarningSink` class as an entry beside `WarningSink` (registry/manifests/agent_api.yaml:1727-1728 today); unlike sessrev008's no-op check this is a real manifest change (REQ-008).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001: the manifest holds `name: WarningSink` / `signature: class WarningSink` at :1727-1728 and no `_LogWarningSink` entry - the private class was never indexed, so deleting it removes no entry.
- Manifest entries record class signatures and first-line docstrings, not dataclass fields or method bodies; the new class's compliant docstring is what REQ-001 supplies.
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Tool-owned file: no hand edits. The Plan runs `--manifests`, reviews the diff entry-by-entry, then `--check`.

## Alternatives considered

- Hand-write the manifest entry (rejected - tool-owned files are regenerated, never edited).
- Skip the regeneration (rejected - REQ-008 and AC-5 pin the new entry).

## Implementation

### Target file
`registry/manifests/agent_api.yaml`

### Procedure

1. In the docs commit (Plan phase 4): run `uv run python tools/generate_reference_table.py --manifests`, review the diff (expected: exactly one new `LogWarningSink` entry in the `scripts/agent/session_persister.py` block), then `uv run python tools/generate_reference_table.py --check`.
2. Report unrelated churn from predecessors instead of hiding it (Plan Risks mitigation).

### Method

- Tool invocation plus reviewed diff; zero hand edits.

### Details

- The regeneration reflects the code state at this Plan's execution, after the 005/006/007/008 procedures landed (Assumptions, Step 8b).

## Compatibility considerations

- Generated file; content changes only as the tool emits it.

## Security considerations

- Documentation pipeline only.

## Rollback considerations

- The regenerated entries land in the docs commit and revert with it.

## Validation plan

- `--check` green; the new entry reviewed and recorded (AC-5, REQ-008).

## Completion criteria

- The public API manifest shows the one published fallback sink (REQ-008; AC-5).

## Out of Scope

- the class itself (sibling procedure 01) and the generated chapter row (sibling procedure 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run --manifests, review the diff, run --check | Completed | — | 2026-12-17 | REQ-008; commit 2; Plan step 4 |
| 2 | Record the reviewed entry addition | Completed | — | 2026-12-17 | AC-5 |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `registry/manifests/agent_api.yaml`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the `WarningSink` entry sits at :1723-1726 (census :1727-1728, shifted by predecessor entries), the only `WarningSink` spelling in the manifest.
- Executed in commit c9e1cf103 (tool-owned, zero hand edits): `generate_reference_table.py --manifests` rewrote every manifest and the reviewed diff held exactly the expected changes - a new `LogWarningSink` entry beside `WarningSink` in the `scripts/agent/session_persister.py` block and the `clear_conversation` signature gaining `out` (REQ-008; a real manifest change, unlike sessrev008's no-op). One execution finding reported rather than hidden (the Plan's Risks mitigation): `agent_subpackages` renders its guarded block from this same manifest with no manifest of its own (`MANIFESTS_BY_DOMAIN` design), so the regenerated signature also had to re-render `agent_14`; the first `--type agent` run missed that doc, the full pytest run's two drift tests caught it, and re-running the tool unrestricted fixed it inside this same commit - the other manifests re-wrote byte-identically (no predecessor churn to report). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `generate_reference_table.py --check` reports "No drift found" and `tests/tools/test_generate_reference_table.py` is 34/34 green. Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).

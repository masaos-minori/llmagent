## Goal

- Make `tools/run_validation_gates.py` include deleted paths in the changed-file set, feed the deleted count to the summary, and expand sentinel and per-file gate arguments only with paths that exist (Plan REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: `_changed_files` queries git with `--diff-filter=AMRC` at `tools/run_validation_gates.py:137` and `:138`; `run_gate` computes the expansion inputs at `:303` and calls the expansion at `:308`; `main` computes the changed list at `:394` and calls `report.render_summary` at `:405`.
- The overlap report against the other Frozen Plans finds no shared target file for this Plan (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle): no cross-Plan ordering or conflict judgment is needed for these three files.
- `git diff --name-only` detects renames by default on this host's git, so adding `D` does not double-count a rename (Plan Assumptions; pinned by the rename test in the tests row document).
- Re-verification 2026-12-21 (memo3 batch): two `tools/TOOL_DESCRIPTIONS.md` rows (the `run_validation_gates.py` Index row at line 243 and the gate-reference row at line 403) state "untracked and deleted files never seen" — the claim goes stale under REQ-001. Both rows are corrected in the same change (the frozen Plan's target table omits the descriptions file; this is the only stale claim the change produces). `render_summary`'s zero deleted count is passed as absent so runs without deletions keep today's header bytes (pinned by the ci-parity and only-option header tests).

## Design decisions

- Filter `matched` once at its computation site (`tools/run_validation_gates.py:303`) rather than only inside `_expand_changed_files`: the same list feeds both the sentinel call at `:308` and the per-file expansion, so one existence filter satisfies AC-003 (no gate command receives a path that does not exist) while gates whose commands carry no file arguments are untouched.
- Keep `_changed_files` first-seen union order: `D` joins the existing filter string in both queries (`AMRCD` (new)), no new collection step (Plan Design).

## Alternatives considered

- Filter inside `_expand_changed_files` only: rejected — it would leave per-file gate commands able to receive deleted paths, which AC-003 forbids, and `_expand_changed_files` has no existence knowledge.

## Implementation
### Target file
`tools/run_validation_gates.py`

### Procedure
1. In `_changed_files`, change `--diff-filter=AMRC` to `--diff-filter=AMRCD` in both the staged and the unstaged query (`tools/run_validation_gates.py:137` and `:138`), keeping the union order code unchanged.
2. In `main`, after `changed = _changed_files(base)` at `tools/run_validation_gates.py:394`, compute the deleted subset as the changed paths that do not exist as files under the working tree, and pass its size to `report.render_summary` as the new optional count parameter added by the report row document (call site at `:405`).
3. In `run_gate`, extend the list comprehension at `tools/run_validation_gates.py:303` so `matched` keeps only paths that exist in the working tree; the sentinel call at `:308` and the per-file expansion then receive existing paths only.

### Method
- Existence is tested with `Path(path).exists()` against the process working directory, which is the repository root for every documented invocation of this runner; no git plumbing is re-queried.
- Deleted-path bookkeeping is a size only: no deleted path list is printed, per Plan REQ-003 (count in the summary line).

### Details
- `_changed_files` is defined at `tools/run_validation_gates.py:130`; its two `_git_diff_name_only` calls at `:137` (`--staged`) and `:138` (unstaged) each carry `--diff-filter=AMRC`.
- `run_gate` is defined at `tools/run_validation_gates.py:278`; the expansion block is `:300-310`, with `matched` computed at `:303` and `_expand_changed_files(cmd, matched)` at `:308`.
- The mapping-consistency output at `tools/run_validation_gates.py:425` prints `len(ROUTING_GATES)`; this Plan adds no gate, so it stays valid.
- `adapt_coverage` consumes the changed list at `tools/run_validation_gates.py:398` and tolerates entries for missing files (its covered-source test simply pattern-matches); `adapt_ci_parity` does not consume the list.

## Compatibility considerations

- Fast-mode selections on the current tree must be identical after the change (AC-005): the repository has no staged or unstaged deletions at execution time of the verification runs, so the enlarged changed set is empty and no selection changes.
- The `Pass` / `Fail` / `Not available` vocabulary and exit-code rules are not touched (REQ-004).

## Security considerations

- N/A: gate-selection bookkeeping change; no secrets, network, or production access.

## Rollback considerations

- `git revert` of the implementing commit restores all three files; no state migrates.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/run_validation_gates.py` | Unit (via the tests row document) | `uv run pytest tests/tools/test_run_validation_gates.py -m "not integration and not production_paths_allowed" --randomly-seed=1234` | New deletion-selection and existence-filter tests pass |
| Repository | Gate run | `uv run python tools/run_validation_gates.py` | Selections identical to the pre-change fast run (AC-005) |
| Scratch clone | Integration (Plan Tests row 5) | in a clone under `/tmp/opencode`: `git rm tools/<one tool file>` then `uv run python tools/run_validation_gates.py` | `check_tool_descriptions_sync` selected; summary shows a deleted count; no command carries the deleted path (AC-001, AC-003) |

## Completion criteria

- A deletion-only change selects the removal-trigger gates in fast mode; no gate command receives a missing path; the summary line prints the deleted-path count next to the changed-file count; the existing suite for these modules passes (Plan AC-001..AC-005).

## Out of Scope

- The report parameter itself and its header rendering (the report row document). The new unit tests (the tests row document). Adding new gates (Plan Out-of-Scope). The `propose_step_mapping.py` defect (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-151144 | 20261221-151144 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261221-151144 | 20261221-151144 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-151144 | 20261221-151144 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261221-151144 | 20261221-151144 |  |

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
- **Requirement ID**: REQ-001 (deletions in the changed set), REQ-002 (existence-filtered expansion), REQ-003 (deleted count in the summary)
- **Source issue**: issues/20261220-122354_gatesdel001_gates-skip-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-073836_gatesdel001_gates-skip-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-113045
- **Related target files**: `tools/run_validation_gates.py`

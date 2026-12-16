## Goal

- Regeneration check of the generated index: run the manifest pipeline and review - the two dataclass rows (docs/23_agent/agent_14_reference-api-subpackages-generated.md:215, :246 at HEAD) render first-line docstrings this Plan does not change, so the expected diff is empty; any emitted change is reviewed and recorded (REQ-005).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001 (306 lines): the `SessionRestoreResult` row is :215 and the `SessionTransitionSnapshot` row is :246 (the Plan's :214/:245 shifted via predecessor regeneration - corrected during revalidation); the unrelated `render_export` row at :184 and the `write_export` name surface stay untouched.
- Manifest entries record class signatures and first-line docstrings; dataclass fields are not manifest entries (REQ-005), so neither deletion should move a row (UNK-02).
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Tool-owned file: no hand edits. The Plan's action is `--manifests` regeneration, a row-by-row diff review (reporting unrelated churn rather than hiding it, UNK-02), then `--check` green.

## Alternatives considered

- Skip the regeneration check (rejected - Issue Required Changes bullet 4 pins the re-verification of the generated index).

## Implementation

### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure

1. In the docs commit (Plan phase 3): run `uv run python tools/generate_reference_table.py --manifests`, review the diff row-by-row (expected empty for :215/:246), then `--check`; `agent_13` and the :184 row must be absent from the diff (AC-4).

### Method

- Tool invocation plus reviewed diff; zero hand edits.

### Details

- The sessrev006 regeneration row (:50-51 region) reflects its own execution state - each regeneration reflects the code state at its own execution (Assumptions step 8b).

## Compatibility considerations

- Generated file; content only changes if the tool emits it.

## Security considerations

- Documentation pipeline only.

## Rollback considerations

- Any emitted regeneration lands in the docs commit and reverts with it.

## Validation plan

- `--check` green; regeneration diff reviewed row-by-row and recorded (AC-4, UNK-02).

## Completion criteria

- The generated index is confirmed to still describe the shipped DTO/snapshot shapes (REQ-005; AC-4).

## Out of Scope

- the :184 export row, agent_13, and every source file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run --manifests, review the diff, run --check | Completed | — | 2026-12-17 | REQ-005; commit 2; Plan step 3 |
| 2 | Record the reviewed outcome (expected empty for the two rows) | Completed | — | 2026-12-17 | AC-4, UNK-02 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD b5f1d5b63: the rows had shifted again since the revalidation - `SessionRestoreResult` is at `:213` and `SessionTransitionSnapshot` at `:245` (pinned `:215`/`:246`, moved by the sessrev007 regeneration), both still rendering the unchanged first-line docstrings; the unrelated `write_export` row stayed in the export name surface, and `rg` confirmed `agent_13` has no row for either dataclass.
- Executed in commit e230836c2 (tool-owned, zero hand edits): `generate_reference_table.py --manifests` rewrote the manifests and `git diff` over `docs/` and `registry/` showed no change to `agent_14`, `agent_13` or any manifest - the predicted no-op, confirming dataclass fields are not manifest entries (UNK-02 resolved as empty; UNK-01's predicted shift was the row positions recorded above, not content). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): models.py 453 -> 467 lines (class at :130, the docstring sentence :133-134 -> :135-136, field :138 -> :140, ExportResult :360-364 -> :373-379); session_restore.py 257 -> 256 (construction :247-254 -> :246-253, kwarg :249 -> :248, `fetched` :250 -> :249); session_transition.py 223 lines unchanged with the :63 and :75 pins exact, while the `refresh_session_correlation` import moved :29 -> :31 (the sessrev006 repoint) and `_rollback()` reads :197-207 (pinned :197-208); test_session_restore.py 781 -> 733 (sites :70 -> :72, :166-170 -> :168-172, :572-573 -> :574-575); test_agent_cmd_session.py 1729 -> 1827 (construction :390-392 -> :394-395); agent_14 rows :215/:246 -> :213/:245; cmd_session.py consumer prints :548-550 -> :534-536 and the export call :243 -> :227.
- Gates in the commit: `generate_reference_table.py --check` reports "No drift found" (AC-4); `agent_13` and the export row are absent from the diff (AC-4). Full gates Pass at base b5f1d5b63ec46984e909bdc983ac6a8cce7eec62 (tests/agent 5787 = the sessrev007 closeout count, zero delta as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).

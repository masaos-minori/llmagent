## Goal

Stop presenting latency as a reported `/stats` counter: remove latency from the reports statement at `:155` and remove the implementation note at `:162`, at behavior level, with no historical note about the retired recording path (REQ-004, REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 6 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this documentation page, two lines.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: `:155` lists latency among what `/stats` reports; `:162` states that the `Latency (mean/max)` section aggregates only the `"llm"` samples of `ctx.stats.stat_latency` (checked in Step 3).
- On the recorded branch the display block is removed (row 3), so the page must state current behavior only; `:162` describes a block that no longer exists and is removed, not rewritten.
- The statement at `:155` keeps everything else it lists; only the latency name is dropped.

## Design decisions

- Behavior-level edits only; no historical note (REQ-004).

## Alternatives considered

- Rewriting `:162` to describe a producer branch: rejected; the page states the recorded decision's behavior, and an owner override reopens this row.

## Implementation
### Target file
`docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`

### Procedure

Remove "and latency" from the reports list at `:155`; delete the implementation note at `:162`. No other line changes.

### Method

Documentation-only edit under the document-quality and consistency gates.

### Details

- The remaining `/stats` statements on the page are unchanged (REQ-008).

## Compatibility considerations

- The sibling monitoring page's persisted-counter list is row 7; this document does not edit it.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Changed page | `uv run python tools/check_docs_consistency.py`; `uv run python tools/run_validation_gates.py` | Pass; no documentation presents latency as reported |

## Completion criteria

- The page no longer lists latency among what `/stats` reports (AC-003).
- No historical note is added (REQ-004).

## Out of Scope

- The display block itself (row 3); the handler docstring `scripts/agent/commands/cmd_config_stats.py:103` (`cmdrev003` issue of this batch); row 7.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 7 | Remove the latency name at `:155` and the note at `:162` per Procedure (REQ-004) | Completed | 2026-12-20 | 2026-12-21 | Both pins verified at HEAD `7dd780828` and edited: the `/stats` reports sentence no longer names latency, and the `Latency (mean/max)` implementation note line is deleted. Behavior level only, no historical note (plan Documentation Impact) |
| 9 | Run the documentation gates for this page (REQ-004) | Completed | 2026-12-21 | 2026-12-21 | `uv run python tools/check_docs_consistency.py --domain agent` Pass; `uv run python tools/run_validation_gates.py` Pass. Coverage gate for this row alone is `N/A: documentation-only change; replaced by run_validation_gates.py` (the full-suite coverage run was executed once for the whole pass because `scripts/` changed) |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`

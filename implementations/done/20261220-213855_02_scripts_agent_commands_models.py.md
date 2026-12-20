## Goal

Remove LatencySnapshot and the `StatsViewModel.latency` field: the type and field exist only to carry a mapping no production code fills, and the `tool_name` wording cannot be verified against a producer (REQ-002, REQ-003, REQ-007; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this module, the class block `:12-15` and the dataclass field `:39`.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: class `:12`, docstring `:13`, data field `:15`, view-model field `:39`, module 1046 B, graph fan-in 1 fan-out 0 matching the plan's scan revision `bc8a76223`; the single production importer is `scripts/agent/commands/cmd_config_stats.py:19`, whose import the same pass removes (row 3).
- No test asserts the docstring or the field by name; the reference-table gate pins the generated row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51`, which is regenerated from the manifest entry `registry/manifests/agent_api.yaml:104-108` (row 5), not hand-edited. Corrected 2026-12-21 at HEAD `7dd780828` against the full-verification findings: the generated row is `:51`, not the recorded `:52`, and the manifest entry is `:104-108`, not the recorded `:109-113` (the plan's own Assumptions already recorded the manifest correction).
- The removal shrinks the file, so the `ADR-019` candidate row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231` size figure must be re-read at the landing commit (REQ-007); the candidate record itself belongs to the `cmdrev007` plan and this document does not write it.

## Design decisions

- Execute the recommended removal branch; the field decision does not assume the merge and no merge is executed (REQ-007).

## Alternatives considered

- Keep the type for a future producer: rejected on the recorded branch; an owner override to the producer branch reopens this row.

## Implementation
### Target file
`scripts/agent/commands/models.py`

### Procedure

Remove the class block at `:12-15` and the `latency` field at `:39`. No other dataclass fields change.

### Method

Type and field deletion; removing the snapshot type changes no import edge, so `uv run lint-imports` stays 10 kept, 0 broken.

### Details

- The `tool_name` key-domain statement goes with the removed docstring; no key-domain statement remains on the recommended branch (REQ-003).

## Compatibility considerations

- The importer's build and display go in the same pass (row 3); the generated reference row and the manifest entry leave through their source in the same pass (row 5).
- Module 1046 B, shrinking, below the size gate; no baseline row.

## Security considerations

- N/A: type removal only.

## Rollback considerations

- N/A: revert the commit; the whole latency surface lands in one pass.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Reference gate | `uv run python tools/generate_reference_table.py --manifests`; `uv run python tools/generate_reference_table.py --check` | Pass after row 5 removes the manifest entry; the LatencySnapshot row is gone |
| Import contracts | `uv run lint-imports` | 10 kept, 0 broken |
| Size figure re-read | `wc -c scripts/agent/commands/models.py` at the landing commit | Reported to the `cmdrev007` record (REQ-007) |

## Completion criteria

- The type and the field no longer exist (AC-002).
- The candidate record stays consistent with the shrunk size at the landing commit (REQ-007).

## Out of Scope

- Executing the `ADR-019` merge of this module into `scripts/agent/commands/cmd_config_stats.py`; the display and build removals (row 3); the manifest entry (row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 3 | Remove the class block and the view-model field per Procedure (REQ-002, REQ-003) | Completed | 2026-12-20 | 2026-12-21 | Landed at the pass commit: class LatencySnapshot and its docstring and data field, and `StatsViewModel.latency`, removed as pinned at HEAD `7dd780828` (`:12`, `:13`, `:15`, `:39`); module 1046 B at HEAD, 832 B at landing, shrinking, below the gate, no baseline row |
| 9 | Run the validation sequence including this document's gates and re-read the size figure at the landing commit (REQ-007, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `tools/generate_reference_table.py --manifests` then `--check` Pass, the LatencySnapshot row is gone (the agent_14 row `:51` was regenerated, not hand-edited); `uv run lint-imports` 10 kept 0 broken, no import edge change; size figure re-read at the landing commit: 832 B, reported to the `cmdrev007` record (the `ADR-019` row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231` still shows the evidence-revision figure 1046 B and the record is not written by this document) |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-007`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `scripts/agent/commands/models.py`

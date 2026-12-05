## Goal

State the Session DB document as the implemented shape at HEAD: the JSONL store and the `/memory` command are
not implemented today.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 3 (Phase 3) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 4): Modify — reword the line that states the JSONL store and `/memory` are implemented today.

## Assumptions

- `SHARED-003` stays open for the surviving sub-claims (Plan A5), so the citation itself is not removed;
  only the present-tense implementation claim is wrong.
- `scripts/agent/memory/` has no `jsonl_store.py` and `/memory` is not in
  `scripts/agent/commands/command_defs_list.py` `_COMMANDS` at HEAD.
- `pinned` is not a retired name (`scripts/shared/types.py:27`), so any mention of it in the file is not a
  violation (Plan A3).

## Design decisions

- The sentence keeps its historical framing with a marker from `tools/_docs_consistency_lib.py`, because the
  retired names must survive as historical record (Plan `Design`).

## Alternatives considered

- Deleting the sentence: rejected, because the historical record of what ADR-008 retired is what the docs-side
  check permits and what the citation graph expects.

## Implementation
### Target file
`docs/23_agent/agent_09_01_data-layer-session-db.md`

### Procedure

Reword the sentence so the JSONL store and the `/memory` command are described as retired, with the open
governance item cited for the surviving sub-claims only.

### Method

Use a marker the checker recognizes on the same line as the retired name, and state the present-tense facts as
they are at HEAD: no JSONL store, no `/memory` route.

### Details

Line to correct: `docs/23_agent/agent_09_01_data-layer-session-db.md:48` ("the JSONL store and the `/memory`
command are still implemented today and are tracked as removal-pending (SHARED-003)"). The file is read by
`tools/check_docs_consistency.py --domain agent`, which currently reports it among the 15 warnings.

## Compatibility considerations

Cited by 17 files in `docs/`; the wording change does not alter the governance citation graph, so no other
document needs updating.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py`: no findings.
- `uv run pytest tests/tools/test_check_agent_docs_consistency.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The sentence matches `scripts/` at HEAD, the retired names carry a historical marker, and the agent domain
reports no issues (AC-002, AC-003).

## Out of Scope

`docs/23_agent/agent_11_01_memory-overview-and-modes.md` (row 3); the ADR index invariant evidence rows owned
by `issues/20261127-085938_amem010_final-validation-gate.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:48` per Procedure/Method/Details | Pending | — | — | Plan step 3, frozen row 4 |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs rows |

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
- **Requirement ID**: `REQ-002` (current-state claims match `scripts/` at HEAD); `AC-002`, `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`

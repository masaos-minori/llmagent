## Goal
- Mark the "Memory Injection" step of "Processing Order within a Turn" as conditional in `docs/01_overview/overview_01_02-arch-pipelines.md` (`REQ-001`: conditional Memory injection with the `agent_11_01` link; `REQ-005`: other statements preserved).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: list item 1 of "Processing Order within a Turn" (`:69` at generation time).
- Out of scope: see the Out of Scope section.

## Assumptions
- Step 3a re-verification: `_inject_episodic_memory` in `scripts/agent/conversation_state_manager.py` (uncommitted edits exist in the working tree; the behavior below was read from the working tree) returns without appending when `ctx.services_required.memory` is `None`; appends the framed block (marked `_memory_injected`) only when snippets come back; never blocks the turn on an exception; sets `ctx.conv.memory_disabled = True` on failure; clears it on the next success and logs one recovery warning. The Plan claim holds, including the correction that the degraded state self-clears.
- Overlap judgment (Step 2): the open procedure `implementations/20261222-105643_12_docs_01_overview_overview_01_02-arch-pipelines.md.md` replaces the module name on the line at `:61` only; this edit touches `:69` only. Compatible; apply one at a time and re-read the file before editing.
- The Overview states the behavior, not the `_memory_injected` marker (Plan Assumptions).

## Design decisions
- Keep the step number and position; add "(conditional)" to the bold title and replace the one sentence body, keeping the existing `agent_11_01` link as the owner of timing and scope.

## Alternatives considered
- N/A: one list item.

## Implementation
### Target file
`docs/01_overview/overview_01_02-arch-pipelines.md`

### Procedure
1. Replace the list item `1. **Memory Injection** — Adds memory retrieved for the user prompt as a system message with flags; injection timing and scope are defined in [agent_11_01_memory-overview-and-modes.md](../23_agent/agent_11_01_memory-overview-and-modes.md).` with `1. **Memory Injection (conditional)** — Runs only when a Memory service is wired and returns snippets for the user prompt; it then adds them as a system message with flags (ephemeral, removed at the next system prompt synchronization), and otherwise adds nothing. A failure never blocks the turn: Memory is marked degraded until the next successful injection clears it. Injection timing and scope are defined in [agent_11_01_memory-overview-and-modes.md](../23_agent/agent_11_01_memory-overview-and-modes.md).`

### Method
- Use `Edit` with the exact old text; it occurs once. Keep items 2 to 5 and the closing paragraph about flagged messages unchanged.

### Details
- Do not edit the line at `:61` (the other open procedure), the RAG statement, or the "hardcoded" sentence.

## Compatibility considerations
- N/A: no checker pins this list item (the Plan Step 3 `rg` over `tests/` found none); the validation gates confirm.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q` (evidence run; no code change).
- `uv run python tools/run_validation_gates.py` reports no new finding.

## Completion criteria
- The per-turn order labels Memory injection conditional and links `agent_11_01_memory-overview-and-modes.md` (`REQ-001`).
- Items 2 to 5 are unchanged and the gates report no new finding (`REQ-005`, `REQ-006`).

## Out of Scope
- Line `:61` of this file (other open procedure), the features page (seq 02), db_08 (seq 03), and any code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite list item 1 of "Processing Order within a Turn" | Completed | 20261222-154955 | 20261222-155011 | Files: docs/01_overview/overview_01_02-arch-pipelines.md |
| 2 | Run the evidence tests and the documentation checkers (`rules/tool-gates.md`, `tools/run_validation_gates.py`) | Completed | 20261222-155011 | 20261222-155011 | tests/agent/memory 370 pass; gates pass; documentation-only |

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
- **Requirement ID**: `REQ-001` (conditional Memory injection), `REQ-005` (other statements preserved), `REQ-006` (checks)
- **Source issue**: issues/20261222-113439_overview004_overview-memory-wal-accuracy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-130024_overview004_overview-memory-wal-accuracy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144600
- **Related target files**: `docs/01_overview/overview_01_02-arch-pipelines.md`

## Goal

Update the `_corpus_capability` and `check_health` docstrings that state no tracker is wired for the mdq process (`REQ-011`, dormancy text replaced with the wired behavior).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two docstring passages in `scripts/mcp_servers/mdq/health_check.py`.
- Out of scope: the mapping code itself (it already maps a supplied level through the shared producer mapping); the server call site (row 23).

## Assumptions
- The mapping code is unchanged (it exists since amem006); only the dormancy statements are rewritten.

## Design decisions
- Replace both dormancy passages with the wired statement while keeping the INV-23 mapping semantics and the `dry_run`-availability sentence word-for-word: the mapping already implements them, so only the false unwired statements change.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`

### Procedure
1. In `_corpus_capability` (`scripts/mcp_servers/mdq/health_check.py:95`), replace the "no plan row constructs one" passage (lines 108-111) with the wired statement: the mdq server supplies its sampler's tracker.
2. In `check_health` (`scripts/mcp_servers/mdq/health_check.py:400`), replace the "nothing in the plan wires one" sentence (line 410) likewise.

### Method
Docstring text only; the critical-to-degraded mapping semantics (INV-23: a capacity-critical store is never reported normally available) and the `dry_run`-availability statement stay word-for-word correct because the mapping already implements them.

### Details
N/A: no code path changes in this file (the `capacity` keywords and mapping exist since amem006).

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Phase 5 gate: `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py -q` passes unchanged; row 25's health-body assertion proves the wired level reaches the body.

## Completion criteria

- No docstring in this file states the tracker is unwired, and the posture tests still pass (`AC-3` text half).

## Out of Scope

- Sampler and server wiring (rows 22, 23); docs-directory text (rows 27 to 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the two dormancy docstring passages (`REQ-011`) | Completed | 2026-12-19 | 2026-12-19 | `_corpus_capability`: "None when no tracker is wired, which is the case today..." replaced with "None when a caller supplies none; the mdq server supplies its capacity sampler's tracker (REQ-011)"; `check_health`: the "nothing in the plan wires one ... stays None" passage replaced with the wired wording naming the recorded `mdq` level |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check clean on `health_check.py` (docstring-only change); posture tests re-ran inside the `tests/mcp_servers/` tree run: 4810 passed, 4 skipped |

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
- **Requirement ID**: `REQ-011` (mdq dormancy statements replaced with the wired behavior)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`

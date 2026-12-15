## Goal
Update `docs/23_agent/agent_11_01_memory-overview-and-modes.md` at the Memory Modes section (lines 70-95) (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the Memory Modes section (lines 70-95). English only.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer; connect the counters) recorded in the Issue; the live-read design replaces the Issue's forward-into-`ctx.stats` idea because the legacy `/stats` read the counters live and the `RuntimeStats` fields were never written (Plan Problem).
- Legacy live reads: `git show 34e285b12^:scripts/agent/commands/cmd_config_stats.py`.
- Procedures of this Plan are gated on the wiring Plan; the owner clears the marker in each Notes cell.
- Documentation-only row; verify with `rg` and edit through `skills/python-documentation/SKILL.md`.

## Design decisions
- Add one sentence naming the short mode labels `/stats` prints beside the mode table.

## Alternatives considered
N/A: wording.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
1. Edit the Memory Modes section (lines 70-95). 2. Run the doc gates.

### Method
Use the short mode labels the code returns: `hybrid`, `fts-only`, `degraded`, `disabled`.

### Details
Add one sentence naming the short mode labels `/stats` prints beside the mode table.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The passage matches the command and the doc gates pass.

## Out of Scope
- The startup banner mode, a consistency counter source, the injection step, the construction, `/context`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the passage | Completed | 20261215-153850 | 20261215-153850 | Gated marker was stale: the wiring plan phase 1 had landed and the order tool reported ready; Step2 clean; Files: docs/23_agent/agent_11_01_memory-overview-and-modes.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261215-153850 | 20261215-153850 | Gated marker cleared (stale); ruff, mypy, lint-imports, bandit, check_docstrings, module size, docs consistency, reference --check clean; full suite 19758 passed; diff-cover 100% |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-192205_memrev005_address-stats-memory-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111239_memrev005_address-stats-memory-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113355
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

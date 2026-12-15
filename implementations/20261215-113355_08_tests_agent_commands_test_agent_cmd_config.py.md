## Goal
Remove the consistency fixture line and add `/stats` memory tests (``REQ-003`, `REQ-004`, `REQ-007``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Remove the consistency fixture line and add `/stats` memory tests. Not in scope: the other documents of this Plan.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer; connect the counters) recorded in the Issue; the live-read design replaces the Issue's forward-into-`ctx.stats` idea because the legacy `/stats` read the counters live and the `RuntimeStats` fields were never written (Plan Problem).
- Legacy live reads: `git show 34e285b12^:scripts/agent/commands/cmd_config_stats.py`.
- Procedures of this Plan are gated on the wiring Plan; the owner clears the marker in each Notes cell.

## Design decisions
- Read live at call time; delete what nothing writes.

## Alternatives considered
Forwarding into `ctx.stats` was rejected (stale snapshot).

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_config.py`

### Procedure
1. Remove `ctx.stats.stat_memory_consistency_failures = 0` at `:51`. 2. Add tests: with a stub facade returning non-zero counters `/stats` prints the three memory lines; with `memory = None` it prints none.

### Method
Write the tests first where a companion exists; run them after each step.

### Details
Lines `test_agent_cmd_config.py:51,100-180`.

## Compatibility considerations
N/A: the memory lines appear only when the layer exists.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py tests/agent/commands/test_agent_cmd_config.py tests/agent/commands/test_cmd_config_char.py`
- `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`
- `rg -n "stat_memory_" scripts tests docs`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The startup banner mode, a consistency counter source, the injection step, the construction, `/context`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the counters are read through the optional `AppServices.memory` attribute that Plan adds |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the counters are read through the optional `AppServices.memory` attribute that Plan adds |
| 3 | Update documentation: covered by the documentation documents of this Plan | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the counters are read through the optional `AppServices.memory` attribute that Plan adds |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-007`
- **Source issue**: issues/20261214-192205_memrev005_address-stats-memory-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111239_memrev005_address-stats-memory-counters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113355
- **Related target files**: `tests/agent/commands/test_agent_cmd_config.py`

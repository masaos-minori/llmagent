## Goal

Point the drift-detection statement in the `scripts/shared/tool_registry.py` docstring at the typed verification outcome introduced by row `01`, so a reader of the static registry cannot read an empty container from the retained functions as a verified check (REQ-001, REQ-005, AC-01, AC-04).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the "Drift detection" block of the module docstring (`scripts/shared/tool_registry.py:31-34`).
- Out of scope: every method and statement in the module; `scripts/shared/tool_routing_validation.py` (row `01` owns the outcome type and entry points); the ownership-model block (`:16-29`), which already states the drift-reference role correctly.

## Assumptions

- The current block (`:31-34`) names only `validate_routing_against_live()` as the canonical validation entry point and describes its dictionary return, which is exactly the shape that cannot express a skipped check (`scripts/shared/tool_routing_validation.py:35-36`).
- The static registry keeps its drift-reference role and is not used for routing (`scripts/shared/tool_registry.py:16-29`, ADR-003 Decision Detail #15 / INV-04 already cited in the module header at `:7`); this row states that role together with the typed outcome, without changing it (REQ-005).
- The typed entry points are `verify_routing_against_live()`, `verify_tool_safety_tiers()` and `verify_unknown_tool_safety_tiers()` as defined in row `01`; the docstring reference names them as the outcome-bearing entry points.

## Design decisions

- Docstring-only change: the added text says that an empty dictionary from `validate_routing_against_live()` means "no drift found **or the comparison did not run**", and that the `verify_*` entry points report `skipped` with a reason for the second case — the statement fix REQ-001 requires at this consumer-facing surface.
- Keep the existing "Canonical validation module: `shared.tool_routing_validation`" line: the module remains canonical; only the entry-point guidance is extended.
- No code change: the registry's findings stay identical, since this row touches no executable line (AC-04).

## Alternatives considered

- Change the docstring to describe only the new entry points: rejected by REQ-002 — the retained functions remain the shapes the current consumers use, and the documentation must state the ambiguity of their empty return rather than pretend they are gone.
- Also restate the typed outcome's status names in this registry docstring: rejected as duplication that code owns (`skills/DESIGN.md` "Avoid implementation-reference duplication"); the row points at the outcome module, it does not copy its vocabulary.

## Implementation
### Target file
`scripts/shared/tool_registry.py`

### Procedure

- Edit only the "Drift detection" block (`scripts/shared/tool_registry.py:31-34`); leave every statement from `:36` onward byte-for-byte unchanged.
- Keep the canonical-module line (`:32`) and the `validate_routing_against_live()` line (`:33`), and add two lines: one stating that an empty return from the retained functions does not distinguish "nothing found" from "nothing compared", and one pointing at the `verify_*` typed entry points in `shared.tool_routing_validation` as the outcome-bearing surface that reports `skipped` with a reason.

### Method

- Wording anchors: reuse the existing list style (`  - name(): description`); no new heading, no ADR restatement (ADR-003 and INV-04 citations already exist at `:7` and in the ownership-model block).

### Details

- Coverage note from the Plan affected-areas: this file's per-file baseline is 0.8955, the lowest of the targets; a docstring-only change adds no executable statement, so the rate and the gate are unchanged.
- File size 9260 B, far below the 32768 B gate.

## Compatibility considerations

- 24 importers and 18 test files consume the module; none is affected by a docstring-only change.
- `tests/shared/test_tool_registry.py` — which pins the retained drift-dict behavior (`:68-71`) — must keep passing unchanged (AC-02 companion), and the drift, ownership and safety-tier reports still produce the same findings (AC-04).

## Security considerations

- The startup drift gate is safety-relevant: making the empty-container ambiguity visible at the registry documentation surface is part of the REQ-001 fix, and no severity or fatality changes (ADR-004 fail-closed tiers untouched).

## Rollback considerations

- Revert the docstring alone. It references the outcome type from row `01`; if row `01` is reverted, this statement becomes stale and must be reverted or updated with it — record the pairing in the commit message.

## Validation plan

- `uv run pytest tests/shared/test_tool_registry.py` — passes; findings identical to the baseline.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` — clean.
- `uv run lint-imports` — contracts kept; `uv run python tools/check_docstrings.py` — no new finding.

## Completion criteria

- The drift-detection statement names both the retained function and the typed entry points, and states that an empty container is not a verified check (AC-01, AC-04).
- `tests/shared/test_tool_registry.py` passes unchanged.

## Out of Scope

- Any change to `ToolRegistry` methods, the ownership model or the import-time seed from `tool_constants.py`.
- Restating the outcome vocabulary (status or reason names) in this file.
- Editing `scripts/shared/tool_routing_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | No new tests; confirm `tests/shared/test_tool_registry.py` passes unchanged | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-001` (typed outcome surfaced in the drift statement), `REQ-005` (static registry keeps its drift-reference role)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `scripts/shared/tool_registry.py`

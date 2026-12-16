## Goal

- Define the moved `SessionTarget` frozen dataclass (semantics and class docstring unchanged) beside the `DeletedRow` precedent, and correct the module docstring to its real import set (REQ-001, REQ-007).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: the module is 453 lines; its imports are `db.models` (`ConsistencyFinding`, `PurgeCounts`, `RagConsistencyReport`, `WalCheckpointCounts`), `shared.config_field_types` (`ConfigFieldTypeError`, `strict_mapping`, `strict_str_list`), `agent.services.enums` (4 names), and `agent.services.exceptions` (`ConfigReloadValidationError`); the module docstring at `:5-7` claims "Imports only from agent.services.enums to avoid circular dependencies", which is false (REQ-007).
- `DeletedRow` sits at `:146` (frozen dataclass, `@dataclass(frozen=True)` at `:145`); `dataclass` is already imported at `:12`, so the moved class needs no new import.
- The source class is `scripts/agent/session.py:39-48`: `@dataclass(frozen=True)`, fields `session_id: int | None` and `generation: int`, docstring "Immutable identity of a session at one point in time. ...".
- `tools/check_docstrings_baseline.txt` is 256 lines at the re-capture HEAD.
- Re-verified at execution HEAD c0c5ce828 (post-sessrev013): all anchors hold - docstring false claim at `:5-7`, `DeletedRow` at `:146` (decorator `:145`, block ends `:152`), module 453 lines / 14591 bytes. One drift: the `dataclasses` import is at `:13` (`from dataclasses import dataclass, field`), not the captured `:12`.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Append the class immediately after the `DeletedRow` block (`:152`), keeping the session value types adjacent as the Plan's destination evidence states (REQ-001).
- Rewrite the module docstring body to name its four real import sources and note that it hosts session value types including `SessionTarget` alongside `DeletedRow` (REQ-007, AC-6).

## Alternatives considered

- Defining the type in `agent.services.enums`: rejected - that module hosts enums; `models.py` is the DTO/value-type host and `DeletedRow` is the placement precedent (Plan Background).
- Keeping the docstring untouched: rejected - it misstates the import policy at the exact destination module (Plan Problem bullet 3, REQ-007).

## Implementation

### Target file
`scripts/agent/services/models.py`

### Procedure

1. In commit 1 (Plan Phase 2): append the `SessionTarget` class after `DeletedRow` with the decorator, fields, and class docstring byte-identical to `scripts/agent/session.py:39-48`.
2. Rewrite the module docstring at `:3-7` to the four real import sources plus the session-value-type hosting note.

### Method

- Pure relocation plus a docstring fix; no behavior and no new imports (REQ-011 commit 1 side, the gaining half of the atomic move).

### Details

- The class stays `@dataclass(frozen=True)`; equality semantics are locked by `tests/agent/test_orchestrator_bg_failure_threshold.py:416` after commit 4 repoints the import (the class body itself is unchanged by the move).
- `check_module_size.py` sees the file grow by the class block (~10 lines); the gate must stay green and the resulting size is reported as the `UNK-03` headroom finding.

## Compatibility considerations

- `agent.services.models` already has 21 runtime importers across `scripts/`, so the hub grows consumer-neutral (Plan Risks mitigation 1).
- No `agent.*` package `__init__` gains an import (REQ-010); `tests/agent/test_import_smoke.py` (17) must pass unchanged.

## Security considerations

- Value-type move only; the frozen semantics that refuse stale session writes (`scripts/agent/session.py:96-100` checks) are unchanged.

## Rollback considerations

- Reverting commit 1 restores the facade-owned state exactly (Plan Release unit 1); this file's half of the revert deletes the class and the docstring rewrite.

## Validation plan

- `rg -n "class SessionTarget" scripts/` lists exactly `scripts/agent/services/models.py` (AC-1).
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent`: green (the moved type must type identically).
- `uv run python tools/check_docstrings.py` and `uv run python tools/check_module_size.py`: green; record the file size (UNK-03).
- `uv run pytest tests/agent/test_import_smoke.py -q`: 17 pass, no file edited (AC-5).

## Completion criteria

- `SessionTarget` has exactly one definition site (this module) and the docstring names its four real import sources (REQ-001, REQ-007; AC-1, AC-6).

## Out of Scope

- the title constants ownership (`sessrev010` Plan) and any `.importlinter` contract edit (`sessrev006` Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the SessionTarget class after DeletedRow and rewrite the module docstring | Completed | — | 2026-12-16 | REQ-001, REQ-007; commit f66805cdc; Plan step 2 |
| 2 | Run the AC-1 grep, ruff, mypy, docstring/size gates, and the import-smoke suite | Completed | — | 2026-12-16 | AC-1, AC-5, AC-6; UNK-03: 15017 bytes vs the 32768 gate |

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
- **Requirement ID**: REQ-001, REQ-007
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/services/models.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: drift recorded (annotation bullet): the `dataclasses` import sits at `:13`, not the cited `:12`; the `DeletedRow` decorator `:145`, class `:146`, block end `:152`, and next class `UndoResult` `:155` matched byte-identical. UNK-03 headroom measured: 14591 bytes against the 32768-byte `check_module_size.py` gate.
- Executed in commit f66805cdc: `SessionTarget` appended after `DeletedRow` byte-identical to the frozen class (decorator `:157`, class `:158`); the module docstring rewrite replaced the false `Imports only from agent.services enums`-style claim with the four real import sources (db.models, shared.config_field_types, agent.services.enums, agent.services.exceptions) plus the session-value-types sentence naming `SessionTarget` alongside `DeletedRow` (REQ-007).
- Gates: `ruff check` and `ruff format --check` clean; UNK-03 result 15017 bytes vs 32768 (Pass); import check `import OK`; import-smoke suite 17 passed at baseline; full `run_validation_gates.py --full --base c0c5ce828` all Pass.

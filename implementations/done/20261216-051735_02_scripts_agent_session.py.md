## Goal

- End the facade's ownership of `SessionTarget`: delete the class at `:39-48`, extend the models import at `:20` to bind the type from its new owner, and drop the now-unused `dataclass` import at `:11` (REQ-001, REQ-002).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:11` is `from dataclasses import dataclass` and the only `@dataclass` use in the module is `SessionTarget` at `:39` (the `agent.config_dataclasses` TYPE_CHECKING import at `:25` is a different import and stays).
- `:20` is `from agent.services.models import DeletedRow`; the behavior around the type - `capture_target()` (`:96-98`), `is_current_target()` (`:100`), `set_title()` (`:335`) - is out-of-scope behavior that must stay byte-identical.
- Facade baselines: `tests/agent/test_agent_session.py` 68 at HEAD `e18fd3440`, 69 after the landed `sessrev013` guard test; `tests/agent/commands/test_agent_cmd_session.py` 84.
- Re-verified at execution HEAD c0c5ce828: `:11`, `:20`, `:39-48`, `capture_target` `:96-98`, `is_current_target` `:100`, `set_title` `:335` all byte-identical. One drift: the `if TYPE_CHECKING:` block spans `:24-26` (it also binds `agent.context.ConversationState` at `:26`), not `:24-25`; both TYPE_CHECKING lines stay untouched.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Extend `:20` to `from agent.services.models import DeletedRow, SessionTarget`: the import binds the name in this module's namespace, so `:98` construction and the `:100` / `:335` signatures stay byte-identical (REQ-002).
- Leave no alias or re-export: the binding exists because the facade uses the type, not to re-export it; the four test repoints (commit 4) remove the last name-based consumers (REQ-001).

## Alternatives considered

- Keeping a `dataclass` import as harmless: rejected - ruff reports the unused import (REQ-002) and the Plan names the deletion explicitly.
- Keeping the class as a thin subclass for transitional imports: rejected - AC-1 requires exactly one `class SessionTarget` in `scripts/`.

## Implementation

### Target file
`scripts/agent/session.py`

### Procedure

1. In commit 1 (Plan Phase 2): delete the class block at `:39-48` (blank lines collapsed to match the surrounding spacing), change `:20` to the extended import, and delete `:11`.
2. Confirm `capture_target()`, `is_current_target()`, and `set_title()` bodies and signatures show zero diff beyond the import/usage lines the grep in the Validation plan enumerates.

### Method

- Deletion plus a one-line import extension in the same commit as the gaining half in `scripts/agent/services/models.py`; the tree stays importable at every commit boundary (REQ-011 commit 1).

### Details

- `rg -n "SessionTarget" scripts/agent/session.py` after the commit shows only the `:20` import and the use lines (`capture_target()` return construction, the check, the signature annotations) (AC-1).
- The `TYPE_CHECKING` import block at `:24-25` (`agent.config_dataclasses.DiagnosticsConfig`) is untouched.

## Compatibility considerations

- The facade suites must land at their re-captured baselines unchanged (68/69, 84); `tests/agent/test_agent_session.py:183` (`capture_target() == SessionTarget(None, 0)`) is the behavior lock that proves semantics did not change.
- Commit 1 leaves `from agent.session import SessionTarget` importable for the four test sites until commit 4 repoints them (namespace binding); no intermediate broken state.

## Security considerations

- Generation-safety behavior (`capture_target` / `is_current_target` refusing stale-session writes) is untouched and stays test-locked.

## Rollback considerations

- Commit 1 reverts as one unit (Plan Release unit 1), restoring the class, `:20`, and `:11` together.

## Validation plan

- `rg -n "class SessionTarget" scripts/agent/session.py` reports no match (AC-1).
- `uv run pytest tests/agent/test_agent_session.py tests/agent/commands/test_agent_cmd_session.py -q` at re-captured baselines (AC-1).
- `uv run ruff check scripts/agent`: no unused-import finding for `dataclass` (REQ-002).

## Completion criteria

- The facade imports but no longer defines the type, keeps its three behavior methods byte-identical, and has no unused import (REQ-001, REQ-002; AC-1).

## Out of Scope

- `capture_target()` / `is_current_target()` / `set_title()` bodies and the title constants that stay on this module for `sessrev010`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the class, extend the models import, drop the dataclass import | Completed | — | 2026-12-16 | REQ-001, REQ-002; commit f66805cdc; Plan step 2 |
| 2 | Run the facade suites at baseline and the AC-1 greps | Completed | — | 2026-12-16 | AC-1; behavior-lock suites 69/84 passed unchanged |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: drift recorded (annotation bullet): the `TYPE_CHECKING` block measures `:24-26` with `ConversationState` at `:26`; the class body `:39-48`, the `dataclass` import `:11` (sole use at `:39`), and the models import `:20` matched byte-identical. UNK-01 guard `rg "agent\.session\.SessionTarget" tests/ scripts/`: no match, so no string-form dependency exists.
- Executed in commit f66805cdc: the class block deleted; the models import extended to `from agent.services.models import DeletedRow, SessionTarget` (now `:19`); the `dataclass` import dropped. `capture_target`, `is_current_target`, `set_title` and both title constants byte-identical; the facade keeps `SessionTarget` bound in its namespace, so un-repointed import sites stayed importable until the commit-4 test repoints (REQ-011 ordering).
- Gates: AC-1 - `rg "class SessionTarget" scripts/` matches only `agent/services/models.py:158`; test_agent_session 69 and cmd_session 84 passed at baseline with the behavior-lock patch strings unchanged.

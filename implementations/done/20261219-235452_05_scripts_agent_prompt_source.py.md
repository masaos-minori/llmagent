## Goal

- State the caller-selected-name contract in the `PromptSource.content` docstring of `scripts/agent/prompt_source.py`, replacing the "historical lookup" framing with the keep decision (REQ-005: the fallback shape is recorded as a contract, not a leftover shape).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: the docstring body of `PromptSource.content`.
- **Out-of-Scope**: the `content` lookup expression itself, `_validate_entries`, and every reader behavior.

## Assumptions

- Owner decision (Plan UNK-002, non-blocking, resolved with the recommended option): keep the fallback shape and state the contract in the docstring. Recorded for the owner: because `system_prompt_name` is never assigned in `scripts/` (declared once as `system_prompt_name: str = "default"` in `scripts/agent/context.py`), an unknown name today silently yields the `default` prompt; a strict lookup that raises is the alternative the owner can order as a follow-up.
- Repository evidence (verified again in this cycle): `PromptSource.content` falls back to `_REQUIRED_ENTRY` (`default`); the reader raises when `default` is absent (`_validate_entries`); the production call sites pass `ctx.conv.system_prompt_name` (`scripts/agent/startup.py`, `scripts/agent/services/config_reload.py`); `registry/manifests/prompt_source.toml` holds `default`, `strict`, `creative`.
- No overlap with the other replrev Plans reaches this file (`tools/check_plan_target_overlaps.py` lists no sibling Plan targeting it).

## Design decisions

- Docstring-only change: the lookup expression `self.entries.get(name, self.entries[_REQUIRED_ENTRY])` stays, because deleting the fallback would break the declared default contract (Plan Out-of-Scope: "any prompt-source behavior change").
- The wording names the contract positively (requested name, then the guaranteed `default` entry) and drops "historical", which framed a evaluated decision as a leftover.

## Alternatives considered

- Strict lookup raising on an unknown name: kept as the recorded owner-orderable follow-up (Plan UNK-002); not implemented here because the Issue's Constraint treats the shape as a possible contract and the evaluation asked for a decision, not a behavior change.

## Implementation
### Target file
`scripts/agent/prompt_source.py`

### Procedure
1. In the `content` docstring, replace the sentence "The fallback shape matches the historical lookup (requested name, then the default entry), which is guaranteed to exist by the reader." with a contract sentence: the caller-selected-name contract is requested name, then the `default` entry, which the reader guarantees; production callers pass `ctx.conv.system_prompt_name`, which `scripts/` never assigns away from `default`, so an unknown name resolves to the default prompt by design.

### Method
- One sentence replacement inside the docstring; the lookup body and the rest of the docstring stay unchanged.

### Details
- Keep the existing first line ("Return the content for *name*, falling back to ``default``.") and the "The caller passes the name; this module does not select it." sentence — both are accurate and already contract-shaped.

## Compatibility considerations

- AC-4 (Plan): `uv run pytest tests/agent/test_prompt_source.py -q` passes unchanged; no `content()` behavior changed.
- `docs/` statements about prompt selection stay accurate; this Plan names no docs target for item 5.

## Security considerations

- N/A: docstring text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_prompt_source.py -q` passes unchanged (Plan Phase 4).
- `uv run python tools/check_docstrings.py` through `uv run python tools/run_validation_gates.py` reports no finding for `scripts/agent/prompt_source.py` (AC-7).

## Completion criteria

- The `content` docstring states the caller-selected-name contract as the recorded keep decision, the lookup code is unchanged, and the prompt-source test module passes unchanged.

## Out of Scope

- A strict lookup that raises on an unknown name (owner-orderable follow-up, Plan UNK-002).
- Assigning `system_prompt_name` anywhere new in `scripts/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the fallback sentence in the `content` docstring | Completed | 20261220-082934 | 20261220-082934 | Plan Phase 3; UNK-002 recorded as keep-with-contract Fallback sentence replaced with the caller-selected-name contract sentence |
| 2 | Add or update tests per Validation plan | N/A | — | — | Docstring-only change; module tests are the behavior lock |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Plan Phase 4; docstring gate included |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` change for this row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (prompt-source fallback shape recorded as contract)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `scripts/agent/prompt_source.py`

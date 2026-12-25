## Goal
Remove the multi-field scaffolding from `update_topics_authorization()`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: replace `replacements`, `changed` and `counts` with the single field and count.

## Assumptions
N/A: none

## Design decisions
- Keep the dictionary inequality as the no-op test and `_changed_count()` for the count.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/eventbus/admin_route.py`
### Procedure
Modify: replace `replacements`, `changed` and `counts` with the single field and count.
### Method
Edit in place; no behavior change.
### Details
Generic shape hides the no-op decision.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Admin role, generation comparison, TTL validation and principal build are not touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/eventbus -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
The existing assertions of the authorization tests pass unmodified.

## Out of Scope
TTL handling, decommission route and authorization rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-202048 | 20261225-202048 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-202048 | 20261225-202048 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-202048 | 20261225-202048 | Implemented and verified |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-170232_authzupd001_simplify-authorization-update-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-201811_authzupd001_simplify-authorization-update-route.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201817
- **Related target files**: `scripts/eventbus/admin_route.py`

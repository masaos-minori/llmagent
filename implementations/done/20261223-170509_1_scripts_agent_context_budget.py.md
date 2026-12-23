## Goal
The module docstring states no claim contradicted by the importers (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/context_budget.py`.
- Out of scope: Rules, constants and dataclasses.

## Assumptions
- The dropped `agent.services.context_view` relationship and the missing import-direction note are decided in the Plan Assumptions (owner-level choices adopted under the owner's standing instruction).
- The generated API reference copies only the first docstring line, which does not change.

## Design decisions
- Keep the true statements, replace only the false clause, and carry the supporting command next to the relationship claim.

## Alternatives considered
Rejected: enumerating the importers in the docstring, because the list drifts when an importer is added.

## Implementation
### Target file
`scripts/agent/context_budget.py`

### Procedure
Rewrite the last sentence of the module docstring.

### Method
Edit the file.

### Details
Replace the final sentence (`The module reads no configuration and calls no tokenizer; the enforcement point (...) and the display view (...) pass the values in, which is why no other agent module imports from here.`) by: `The module reads no configuration and calls no tokenizer; the enforcement point (`agent.context_budget_gate`) passes the values in. The reason codes, category names and the evaluation function are the vocabulary the agent package shares; `rg -n "from agent\.context_budget import" scripts/` lists the importing modules.` Wrap lines at the file's width; the first line and the data-only sentences before it are unchanged.

## Compatibility considerations
Docstring only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`: no new violation.
- `rg -n "from agent\.context_budget import" scripts/`: the importers it lists match the text.
- `uv run python tools/generate_reference_table.py --check --type agent`: no drift.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: no false claim and the data-only statement kept.

## Out of Scope
- Rules, constants and dataclasses.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261223-121941_replref007_context-budget-import-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-165533_replref007_context-budget-import-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170509
- **Related target files**: `scripts/agent/context_budget.py`

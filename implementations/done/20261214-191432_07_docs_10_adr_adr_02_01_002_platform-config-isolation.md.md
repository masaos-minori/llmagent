## Goal
`REQ-005`: update the two non-decision lines of ADR-002 that name `AgentContext.__init__` as the `restrict_to` site.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Only the Implementation Notes bullet and the References bullet change; the Decision text does not name the site (checked in the Plan).
- Apply after procedures 01 and 02, so the text matches the code.

## Design decisions
- Edit the two lines only; keep the ADR's decisions, invariants and test references intact.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (free function in the factory, restrict_to at `__main__.py`, optional `cfg=None`).

## Implementation
### Target file
`docs/10_adr/adr_02_01_002_platform-config-isolation.md`

### Procedure
Edit two lines of `docs/10_adr/adr_02_01_002_platform-config-isolation.md`.

### Method
1. In `## Implementation Notes`, change `The Agent calls `ConfigLoader.restrict_to("agent.toml")` in `AgentContext.__init__` (`scripts/agent/context.py`).` to `The Agent calls `ConfigLoader.restrict_to("agent.toml")` in `AgentContext.create()` (`scripts/agent/context.py`); `AgentContext.__init__` takes an already-loaded configuration and performs no I/O.`
2. In the References list, change `` `scripts/agent/context.py` — `AgentContext.__init__` (`restrict_to("agent.toml")`) `` to name `AgentContext.create()`.
3. Run `uv run python tools/check_adr_preservation.py` and `uv run python tools/check_adr_structure.py`.

### Details
The ADR text is English (docs rule); keep the file's front matter and section structure unchanged.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_adr_preservation.py && uv run python tools/check_adr_structure.py && uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md && uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both lines name `AgentContext.create()`; the ADR checkers report no finding.

## Out of Scope
Any change to the ADR's Decision, invariants or test table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two lines and run the ADR checkers (Method 1-3) | Completed | 20261215-115651 | 20261215-115651 | REQ-005 Method 1-2 applied: the Implementation Notes bullet now reads The Agent calls ConfigLoader.restrict_to("agent.toml") in AgentContext.create() (scripts/agent/context.py); AgentContext.__init__ takes an already-loaded configuration and performs no I/O. The References item names AgentContext.create() and states that __init__ takes a loaded AgentConfig and performs no I/O. Decision text untouched. Method 3: check_adr_preservation.py reports the two Implementation Reference items as changed, which the tool only accepts through --expect-change with --reason, so the run was `--expect-change <prefix of the removed item> --reason REQ-005 rename` and `--expect-change <prefix of the added item> --reason paired add`, and it prints 2 expected change(s) and No issues found with byte counts 27061 to 27218. check_adr_structure.py reports the 3 pre-existing warnings at line 261 (tool_catalog implementation-notes drift), none from this change |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-115651 | 20261215-115651 | docs gates check_docs_structure.py on the file passes; run_validation_gates.py fast mode passes on the changed file, including check_adr_reference, check_adr_structure, generate_reference_table --check and the docs gates. Executed after procedures 01 and 02, which are archived and committed, so the text matches the code |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-092813_startuprev007_context-config-io-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175236_startuprev007_context-config-io-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191432
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`

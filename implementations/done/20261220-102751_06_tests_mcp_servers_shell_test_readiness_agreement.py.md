## Goal

Extend the four-reader readiness agreement to the capability name the shell server publishes, so the `/health` payload half of the agreement covers `shell.execution` alongside the prerequisite entries and the other readers' decisions stay identical (REQ-001, REQ-002, REQ-005: one derivation, four agreeing readers, Plan AC-3).

## Scope
**Release unit**: producer-fix

- In scope: adding cases and one helper argument in `tests/mcp_servers/shell/test_readiness_agreement.py`.
- Out of scope: the producer, the shell handler, and the catalog pairing (rows 1, 2, 7).

## Assumptions

- This document executes after rows 1 and 2 land (its Phase 1 row follows theirs in the target table), so the payload helper can pass `declared_capabilities` and the name `SHELL_CAPABILITY` (created by row 2's document) is the shipped pairing.
- The agreement's gate, display, and dispatch halves decide from the derivation's prerequisite statuses, which gain no new entry, so only the health-payload half moves.

## Design decisions

- Feed the declared name through the module's existing producer helper `_health_payload` (`tests/mcp_servers/shell/test_readiness_agreement.py:111`) so every payload the module builds matches the live shell shape, and assert the new entry inside the existing cases (`test_four_readers_agree_for_the_same_input` line 199, `test_no_reader_reports_a_code_for_a_ready_derivation` line 314, `test_the_four_outputs_carry_names_codes_and_numbers_only` line 394) rather than duplicating the case matrix.
- Reference the capability name as a module-local literal with a comment pointing at `SHELL_CAPABILITY` and `config/tool_catalog.toml:111`: rejected — importing the shell server module for the constant would execute its server bootstrap (config load, auth attach) inside pytest.

## Alternatives considered

- N/A: single test file, one obvious shape (extend the existing matrix); any other split would duplicate the case matrix the module docstring exists to prevent.

## Implementation
### Target file
`tests/mcp_servers/shell/test_readiness_agreement.py`
### Procedure
Add the declared-capability argument to the producer call inside `_health_payload`; in the three named cases assert the published entry for the capability name equals the derivation aggregate (state `ok` with no reason for a ready input; `unavailable` with the failed prerequisite's code; `degraded` with the warning's code, following the module's existing STATES matrix) and that prerequisite entries, counts, and the three non-health reader halves are unchanged.
### Method
Extend existing cases in place; no new reader helper.
### Details
- The reason-code expectation reuses the module's existing state/code tables (for example `REASON_CAPABILITY_UNAVAILABLE` is already imported), and the name-absent case stays asserted in row 7's test, not here.

## Compatibility considerations

- The file is contract-marked (`pytestmark = pytest.mark.contract`) and runs in the shell-suite commands the Plan names; no other suite reads it.

## Security considerations

- N/A: test-only change; no new input surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Agreement contract | `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py` | New capability-name assertions pass for all three states; every existing case unchanged |
| Posture consumers | `uv run pytest tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Gate decisions unchanged by the extra entry (Plan Phase 4 coverage) |

## Completion criteria

- For each of the three prerequisite-state inputs, the four readers report the same state and code with the capability entry present at the health payload, and no reader reports a code for a ready derivation (the module's stated purpose holds for the widened body).

## Out of Scope

- The producer and handler changes, the catalog-and-server pairing test, and the documentation rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | Files: `tests/mcp_servers/shell/test_readiness_agreement.py` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | Targeted agreement + posture-gate runs green (53); unit full suite Pass (rc=0), diff-cover Pass. Assumption line 14 corrected: `classify_capabilities` reads the published entries, so a probe querying a prerequisite name lists `shell.execution` in `degraded_optional`; production queries pass the catalog capability (excluded), so no production decision moved (AC-4) — assertion updated with that comment |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-005 (agreement over the published capability name)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `tests/mcp_servers/shell/test_readiness_agreement.py`

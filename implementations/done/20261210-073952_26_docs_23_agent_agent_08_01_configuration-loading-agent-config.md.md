## Goal

Remove `memory_max_inject_semantic` from the hand-written Agent configuration page, so the documentation no longer describes a key the deployed file must not carry and the dataclass no longer has (`REQ-008`; `AC-008`).

## Scope
**Release unit**: api-surface

Two hand-written lines in one documentation page: the Memory key list entry and the key table row.

## Assumptions

- Verified 20261210: line 60 is the Memory bullet of the key list (`- Memory: ... memory_max_inject_semantic, ...`) and line 201 is the key table row whose reading-component column states that no injection consumer applies the key. These are the only two matches for the name in this file (`rg -n`).
- The Plan's citation note records that this table row sat at line 200 at freeze time and moved to 201 when the memory config Plan added a row above it; the 20261210 line numbers above are the current ones.
- The page is hand-written (not a guarded generated block), so it is edited directly, per `docs/00_governance/governance_01_documentation-policy.md` placement rules the Plan lists as a read-only reference.

## Design decisions

- Delete both mentions rather than mark the key retired: Plan row 5 removes the key from the deployed `config/agent.toml`, and the production validator rejects it as an unknown key (Plan row 16), so no reader of this page can set it. A "retired key" note would describe a setting the validator refuses.
- Keep the surrounding Memory bullets and rows untouched: the neighbouring `memory_max_inject_episodic` and `memory_min_importance` entries describe keys that stay.

## Alternatives considered

- Replace the row with a retired-key note pointing at the replacement: rejected, the Plan states the removed key has no replacement setting, and a note would require `scripts/agent/production_config_validator.py`'s replacement-hint tables to match, which no row of this Plan edits.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
- Line 60: delete `` `memory_max_inject_semantic`, `` from the Memory bullet, keeping the remaining key names and the bullet's line wrapping.
- Line 201: delete the whole `memory_max_inject_semantic` table row, leaving the table header, the `use_memory_layer` row above and the `memory_max_inject_episodic` row below intact.

### Method
- No other section of the page changes; the reload-class and unit columns of other rows are untouched.

### Details
- Run `rg -n memory_max_inject_semantic docs/23_agent/agent_08_01_configuration-loading-agent-config.md` after the edit: no match.
- `uv run python tools/run_validation_gates.py` is what reports a documentation-page claim that no longer matches the sources.

## Compatibility considerations

- Landing order with Plan row 5: this page and the deployed `config/agent.toml` are the same release unit (`config-key-removal` for the code side, and the Phase 6 documentation edit for this row), and the memory config Plan already edited lines near both of these regions, so the line numbers cited here are the post-that-Plan values.

## Security considerations

- Keeping the key table honest about which settings exist is part of the fail-closed configuration contract: an operator following this page cannot produce a config the validator would reject at startup.

## Rollback considerations

- N/A: revert the commit. Rolling back only this row leaves the page describing a key that `ProductionConfigValidator` rejects.

## Validation plan

- `uv run python tools/run_validation_gates.py` exits 0.
- `rg -l '\bmemory_max_inject_semantic\b' docs/23_agent/agent_08_01_configuration-loading-agent-config.md` returns nothing.

## Completion criteria

- The page contains no reference to `memory_max_inject_semantic`, the Memory bullet and key table remain well formed, and the validation gates exit 0.

## Out of Scope

- The generated Agent references (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`, Plan row 25).
- The curated Memory pages: their API and setting descriptions are handed to the design-reconcile Plan (memory design reconcile) by this Plan's `Documentation Impact`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the key list and key table as described in Implementation > Procedure | Completed | 20261210-102022 | 20261210-102022 | Memory bullet key list and the key-table row deleted; rg memory_max_inject_semantic returns nothing in docs/ |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the validation gates | Completed | 20261210-102022 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |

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
- **Requirement ID**: `REQ-008` (update the hand-written key table)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

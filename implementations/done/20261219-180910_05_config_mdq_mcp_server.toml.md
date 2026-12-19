## Goal

Write the eight capacity keys with the interim pairs in the mdq owner config above the `[dedup]` and `[control]` tables and delete its marker comment (`REQ-004`, mdq owner values the startup config parses).

## Scope
**Release unit**: capacity-values-and-config-tests

- In scope: the capacity comment block of `config/mdq_mcp_server.toml`; the companion startup-config test update.
- Out of scope: the `[dedup]` and `[control]` table contents (Plan Out-of-Scope); `tests/mcp_servers/` behavior rows (row 23 wiring).

## Assumptions
- The four pairs are the owner-approved interim values (Plan `Assumptions`); the interim label is carried by the docs rows (`REQ-013`).

## Design decisions

- Write the eight keys as top-level assignments placed before the first table (`config/mdq_mcp_server.toml:29` states this file's top-level-before-tables rule), so TOML keeps them out of `[dedup]`/`[control]`.
- Keep the file's "No filesystem-usage percentage exists in this vocabulary" note: the free-disk pair stays absolute MB (Plan `Assumptions`).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`config/mdq_mcp_server.toml`

### Procedure
1. Delete the marker comment block at `config/mdq_mcp_server.toml:24-27` ("No value is written ... SHARED-006").
2. Replace the commented capacity key enumerations with the eight real top-level assignments from row 1's Method block, above the `[dedup]` table.

### Method
Write exactly the eight keys and values from row 1's Method block, under this file's existing capacity comment headers, before `config/mdq_mcp_server.toml:29`'s top-level-before-tables note position.

### Details
- The parsed values reach `MdqConfig` capacity fields (`scripts/mcp_servers/mdq/mdq_models.py:196-203`, pair-direction check already present) and `StartupConfig.values` (`scripts/mcp_servers/mdq/startup_config.py`), which row 22's sampler consumes; no parsing code changes.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_config.py`
  - Procedure: Step 3a finding — the capacity tests in this file build synthetic payloads and never read the shipped file, so no existing assertion inverts when the values land. Add one shipped-state test that loads `config/mdq_mcp_server.toml` through `ConfigLoader` and pins the eight interim values, parsed through `MdqConfig`, and reword the `UNK-01` citation in `test_omitted_capacity_keys_resolve_to_none` to its model-level meaning (the model default is still `None`).
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_config.py -q` passes.

## Compatibility considerations

Step 3a finding: the original claim that writing real values breaks this companion's unconfigured-state assertions is false; the assertions are model-level (synthetic payloads). The shipped-state pin is the added test, not an inversion.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/check_config_comment_length.py` — within bounds.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_config.py -q` — companion passes.

## Completion criteria

- The eight keys carry the interim pairs above the tables, no Needs-confirmation marker remains (`AC-4` for this file), and the companion startup-config test expects them.

## Out of Scope

- The mdq sampler construction (row 22); `tests/integration/` cases (row 26).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the eight keys above the tables and delete the marker (`REQ-004`) | Completed | 2026-12-19 | 2026-12-19 | Values byte-equal rows 1-4 (growth-rate floats). Files: `config/mdq_mcp_server.toml`, `tests/mcp_servers/mdq/test_mdq_config.py` |
| 2 | Update the companion startup-config test per Validation plan | Completed | 2026-12-19 | 2026-12-19 | Correction (Step 3a finding): existing tests read synthetic payloads, none broke; added shipped-state test `test_shipped_mdq_config_carries_the_interim_capacity_pairs` and reworded the UNK-01 citation |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | comment-length gate pass; 42 passed on companion; end-of-unit full-suite run: 20272 passed, 10 skipped, failures resolved (contract-drift manifest exception, reference-table manifest regeneration) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-004` (write the interim capacity pairs into the mdq owner config)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `config/mdq_mcp_server.toml`, `tests/mcp_servers/mdq/test_mdq_config.py`

## Goal

Add the capacity block for `mdq.sqlite` to its owner configuration file (REQ-003, AC-1 identified owner).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `config/mdq_mcp_server.toml`.

## Assumptions
- Values stay unconfirmed (UNK-01) and carry a `Needs confirmation` marker registered by Plan row 50.
- Keys are unit-suffixed absolute quantities, one quantity per metric, following the EventBus convention.
- Backup age is not written here: its default stays `None` and it is report-only (REQ-006).
- `mdq.sqlite` is a derived store: the capacity policy covers its size and free disk, not a rebuild path, because backup and rotation helpers do not cover it.

## Design decisions
- The mdq process owns its own block, so no other process reads this file.
- The block is optional in configuration: `MdqConfig` keeps every existing key required, and the capacity fields are added as optional with a `None` default (Plan row 28), which is what lets an unconfigured metric assign no level.

## Alternatives considered
- Making the capacity keys required in `MdqConfig` — rejected: a required key forces a value, and REQ-003 keeps unconfigured metrics unassigned.
- A shared capacity file — rejected by configuration isolation and by the Plan.

## Implementation
### Target file
`config/mdq_mcp_server.toml`
### Procedure
- Add the capacity block with the warning/critical pair for the mdq store.
- Comment the severity direction, matching the style of `config/eventbus.toml`.
### Method
- Keys are read through `MdqConfig` (Plan row 28); the existing rule objects in `scripts/agent/services/config_validators.py` supply the field rules.
### Details
- No key is renamed; no existing mdq key changes.
- Execution notes: the block is a commented key list, not a `[capacity]` table, and no value is written while
  the numbers are unapproved (UNK-01). The keys stay top-level above the `[dedup]` and `[control]` tables. Each
  metric is its own comment block because `tools/check_config_comment_length.py` reports a run of more than 5
  consecutive comment lines. The file names the store it owns, so the copy comparison that the RAG files need
  does not apply here.

## Compatibility considerations
- `deploy/deploy.sh` already copies this file.
- The mdq configuration test is a target row of this Plan (row 32), so the assertion is extended there rather than in a new file.

## Security considerations
- Configuration values only; no new trust boundary.

## Rollback considerations
- Revert the commit. The block has no reader before `MdqConfig` gains the optional fields.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_config.py` (Plan row 32)
- `uv run python tools/check_docs_consistency.py` for the documentation claims that name the mdq owner file

## Completion criteria
- The mdq store has configuration-managed thresholds in its owner file that change behavior by editing this file alone (AC-1, AC-2).

## Out of Scope
- `MdqConfig`, the admission decision at the index-refresh path, and the health-body mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | commented key list added in the mdq owner file; no value written (UNK-01); keys stay top-level above [dedup] and [control]. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-03 | 2026-12-03 | no test added here; the assertion is extended by Plan row 32, which is still pending. Nothing observable while no value is configured. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/mcp_servers/mdq passes (715 passed) and validation gates pass, including check_config_comment_length.py. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; the prose that names the mdq owner file is Plan row 47. |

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
- **Requirement ID**: `REQ-003`, `AC-1`, `AC-2`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `config/mdq_mcp_server.toml`

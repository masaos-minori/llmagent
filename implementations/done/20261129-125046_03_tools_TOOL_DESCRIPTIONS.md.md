## Goal
- Add the inventory row and the description row of `generate_requirement_traceability.py` to `tools/TOOL_DESCRIPTIONS.md` (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Row 1 (the tool) is implemented first. `check_tool_descriptions_sync.py` fails until the inventory row exists.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 13 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Place the inventory row after the `fill_affected_areas.py` row of the `## Index` table and the description row after the `fill_affected_areas.py` row of the `## Work Items` description table (`:300`).

## Alternatives considered
N/A: documentation rows.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Insert the two rows with Edit, anchored on the unique start of the `fill_affected_areas.py` rows.

### Method
Use Edit; match each anchor row's start so the insertion lands directly after the whole row.

### Details
- Inventory row (3 columns): `| `generate_requirement_traceability.py` | Work item | Read-only: print the mechanical columns of a Plan's Requirement Traceability table (requirement, target file, citing steps, acceptance criteria, tests); `Status` and the source column stay empty; `--insert` fills a placeholder-only table; see the description row |`.
- Description row (4 columns, like the neighboring rows `| tool | reads | description |`): read the `fill_affected_areas.py` row for the exact column count, then: `| `generate_requirement_traceability.py` | `plans/*.md` | Reads the `Implementation Target Files` rows, the phase citations of `Implementation steps`, and the `## Acceptance Criteria` bullets, and prints one row per requirement and target file: the requirement ids of the requirement cell (ranges `REQ-001..REQ-003`, `REQ-001 to REQ-003`, and `REQ-001–REQ-003` expanded), the citing phase numbers (listed for the author to prune), the `AC-n` ids of the cell or, when it has none, of the bullets that name the requirement, and the test paths of `Related Tests` (or `N/A`). A cell with no `REQ` id, a file no phase cites, and a requirement no criterion names are printed as `unmapped:` lines on standard error, never guessed. Read-only by default; `--insert` replaces the placeholder-only table and refuses a table that has another row; `--dry-run` prints the diff. Exit 0, 1 refusal, 2 usage error. `generate_requirement_traceability.py <plan> [--insert] [--dry-run]` |`.

## Compatibility considerations
N/A: documentation text; `check_tool_descriptions_sync.py` reads the tool-name column.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
Both rows exist and the sync checker exits 0.

## Out of Scope
- Other rows of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the two rows | Completed | 20261129-130500 | 20261129-130500 | Added the inventory row and the description row to tools/TOOL_DESCRIPTIONS.md |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-130500 | 20261129-130500 | check_tool_descriptions_sync passes |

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
- **Requirement ID**: `REQ-007` (the two rows)
- **Source issue**: issues/20261127-120107_flowopt009_traceability-table-generator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-122749_flowopt009_traceability-table-generator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-125046
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

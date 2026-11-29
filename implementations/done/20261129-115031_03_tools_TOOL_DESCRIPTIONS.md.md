## Goal
- Add the inventory row and the description row of `move_markdown_section.py` to `tools/TOOL_DESCRIPTIONS.md` (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Row 1 (the tool) is implemented first, so the rows describe a tool that exists. `check_tool_descriptions_sync.py` fails until the inventory row exists.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 11 unchanged, 0 changed); the helper names and the two description tables of `tools/TOOL_DESCRIPTIONS.md` were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Place the inventory row after the `rename_doc.py` row of the `## Index` table, and the description row after the `rename_doc.py` row of the `## Docs Structure Validation and Formatting Helpers` table.

## Alternatives considered
N/A: documentation rows.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Insert the two rows with Edit, anchored on the unique start of the `rename_doc.py` rows.

### Method
Use Edit; match each anchor row in full so the insertion lands directly after it.

### Details
- Inventory row (3 columns): `| `move_markdown_section.py` | Refactor helper | Move a text region between two Markdown files verbatim: exact unique start and end anchors, a whitespace-normalized equality proof, both files written atomically, sizes printed; `--dry-run` writes nothing; see the description row |`.
- Description row (2 columns): `| `move_markdown_section.py` | Takes `--source`, `--start`, optional `--end` (exact text occurring once; without `--end` the region runs to the end of the section), `--dest` with `--after-heading HEADING` or `--create-heading HEADING`, and optional `--replace-with TEXT`. Refuses a missing or ambiguous anchor or heading, the same file twice, and a failed equality proof (the region compared with all whitespace collapsed), writing nothing and exiting 1; otherwise prints before and after sizes, writes the destination then the source through `_atomic_write.py`, and exits 0. The moved text is never edited. For a skill file run `check_skills_heading_cycles.py` afterwards. Exit 0, 1 refusal, 2 usage error. `move_markdown_section.py --source S --start A [--end B] --dest D (--after-heading H | --create-heading H) [--replace-with T] [--dry-run]` |`.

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
| 1 | Insert the two rows | Completed | 20261129-121500 | 20261129-121500 | Added the inventory row and the description row to tools/TOOL_DESCRIPTIONS.md |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-121500 | 20261129-121500 | check_tool_descriptions_sync passes |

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
- **Source issue**: issues/20261127-120106_flowopt008_markdown-section-move-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-114011_flowopt008_markdown-section-move-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-115031
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

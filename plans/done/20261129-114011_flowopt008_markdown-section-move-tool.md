## Goal
- Add `tools/move_markdown_section.py`, a tool that moves a text region between Markdown files verbatim, proves the moved text unchanged, writes both files atomically, and reports the sizes, so the one-off scripts used for skill text moves are no longer needed.

## Priority
Low

## Scope
- **In-Scope**: the new tool and its tests, and the tool's inventory and description rows in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: Python code moves (`tools/module_nodes.py`); choosing what to move; a heading-cycle check inside the tool (`tools/check_skills_heading_cycles.py` already runs as a gate for skill files); editing the moved text.
- **Dependencies**: N/A: none. It reuses `tools/_atomic_write.py` as it stands.

## Background
- Rule: `AGENTS.md` Global Rule 7 asks for a tool after three repetitions. Verified (Step 2): commits `a832d84f5` and `eb202c0a2` relocate text between `skills/plan-to-implementation-procedure/workflow.md` and its edge file (and the three other pipeline skills), as the Issue says; the moves were done with one-off scripts that are not in the repository.
- No existing tool moves Markdown text: `tools/module_nodes.py` moves Python nodes, `tools/rename_doc.py` renames a file, `tools/fix_docs_section_marks.py` edits section marks (checked in Step 2 by listing `tools/` and reading their docstrings).
- Reusable helpers (checked in Step 2): `tools/_atomic_write.py` provides `stage_write` (a staged write whose `commit()` is an `os.replace`, built for a change that spans two files), `render_diff`, `print_dry_run`, and `add_dry_run_argument`; the dry-run convention is in `tools/TOOL_DESCRIPTIONS.md` "--dry-run Convention".
- The moved text is usually re-indented or re-wrapped (the stale-mismatch paragraph moved from a nested bullet to an unindented section), so the equality proof must be whitespace-normalized, as the Issue states.
- The Issue's `不明` (should the tool warn about a heading cycle) is decided here: no. `check_skills_heading_cycles.py` exists and is a gate in `tools/run_validation_gates.py` (`_validation_gate_defs.py:253`), and the tool row will tell the user to run it after a skill move.

## Problem
Each move rewrites extraction, insertion, and the equality check by hand, and the verbatim guarantee depends on a fresh script each time.

## Reason for Change
Repeated code and review cost; a tool makes the guarantee a property of the tool.

## Implementation Intent
A small standard-library tool with exact unique anchors, a mandatory whitespace-normalized equality check, a staged two-file write, and a dry run.

## Requirements
- `REQ-001`: the tool takes `--source`, `--start` (exact text occurring once), an optional `--end` (exact text occurring once, after the start; absent means the end of the section that contains the start), and selects the region from the start of the start anchor to the end of the end anchor, inclusive, ignoring headings inside fenced code.
- `REQ-002`: placement in `--dest` is `--after-heading HEADING` (append at the end of that section, one blank line before it) or `--create-heading HEADING` (append the heading and the region at the end of the file); exactly one is required, and a missing or ambiguous destination heading is a refusal.
- `REQ-003`: the source region is removed (without leaving a double blank line) or replaced by `--replace-with TEXT` when given; source and destination must be different files.
- `REQ-004`: before any write the tool verifies that the whitespace-normalized region occurs in the new destination text and, when there is no replacement, no longer occurs in the new source text; a failure writes nothing. It prints source and destination sizes before and after, writes both files through `stage_write` and commits both only after both are staged, and exits 1 on any refusal.
- `REQ-005`: `--dry-run` prints both unified diffs and the equality result and writes nothing; exit codes are 0, 1 (refusal), and 2 (usage).
- `REQ-006`: tests cover identical text under re-indentation, an ambiguous anchor, a missing anchor, the end-of-section default, `--after-heading` and `--create-heading`, a missing destination heading, replacement text, same source and destination, an equality failure, a dry run that writes nothing, and nothing written on any refusal.
- `REQ-007`: `tools/TOOL_DESCRIPTIONS.md` has the inventory row and the description row, naming `check_skills_heading_cycles.py` as the follow-up check for skill files.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/move_markdown_section.py` | Create: the new tool (new file) | No tool moves Markdown text verbatim | `REQ-001` to `REQ-005`; AC-1 to AC-5 | `tools/_atomic_write.py` `stage_write`, `render_diff`, `add_dry_run_argument`; `tools/module_nodes.py` as the sibling move tool; `tools/` exists, the file does not (checked in Step 3) | `tests/tools/test_move_markdown_section.py` | Verified |
| `tests/tools/test_move_markdown_section.py` | Create: unit tests for the tool (new file) | The new tool needs its tests | `REQ-006`; AC-6 | `tests/tools/` holds one test module per tool, for example `test_fill_affected_areas.py` (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the inventory row and the description row | A new `tools/*.py` needs both rows (`check_tool_descriptions_sync.py`) | `REQ-007`; AC-7 | Inventory table at `## Index` (`rename_doc.py` row at `:149`) and the description table of `## Docs Structure Validation and Formatting Helpers` (`rename_doc.py` row at `:252`) (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_atomic_write.py` | The staged write, diff, and `--dry-run` helpers to reuse | `REQ-004`, `REQ-005` |
| `tools/module_nodes.py` | The sibling move tool and its CLI conventions | `REQ-001` |
| `tools/check_skills_heading_cycles.py` | The follow-up check the tool row names | `REQ-007` |

## Acceptance Criteria
- AC-1 (`REQ-001`): a region selected by a start and an end anchor, and by a start anchor alone, is the expected text.
- AC-2 (`REQ-002`): the region is appended after the named heading's section, or under a created heading; a missing or ambiguous heading refuses with exit 1 and no write.
- AC-3 (`REQ-003`): the source region is removed or replaced, and same-file use refuses.
- AC-4 (`REQ-004`): a move across a re-indentation reports the equality result and both sizes; an anchor that is missing or occurs twice writes nothing and exits 1; a forced equality failure writes nothing.
- AC-5 (`REQ-005`): `--dry-run` writes nothing and prints both diffs; usage errors exit 2.
- AC-6 (`REQ-006`): the listed cases pass; `ruff`, `mypy`, and `bandit` are clean on both files.
- AC-7 (`REQ-007`): `tools/check_tool_descriptions_sync.py` passes and both rows state the usage, the equality rule, and the follow-up check.

## Tests
- `REQ-001` to `REQ-006`: `tests/tools/test_move_markdown_section.py` on temporary files.
- A smoke run (Step 5 of `routing.md` "Adding a new tool", item 4): `--dry-run` of a real move between two repository skill files, written to the report, not applied.

## Documentation Impact
Yes. The two rows of `tools/TOOL_DESCRIPTIONS.md` (`REQ-007`); `docs/*.md` is not affected.

## Assumptions
- Design decision: the region is an inclusive text range between exact anchors, not a heading section, because the moves seen so far were single paragraphs inside a section; the end of the section is only the default when `--end` is omitted. Alternative considered: heading-based selection only; rejected, it cannot move a paragraph.
- Design decision: the equality proof compares whitespace-collapsed text (runs of whitespace become one space, ends stripped), so re-indenting and re-wrapping pass and any changed word fails.
- Design decision: the tool never runs `check_skills_heading_cycles.py` itself; the tool row and the report tell the user to.
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan adds two rows at the places named above, a compatible overlap.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the destination heading syntax should accept a heading level (`## X` against `### X`) or text only | No example of an ambiguous same-text heading at two levels was found | The tool matches the full heading line (`### X`); an ambiguity is a refusal, so no wrong placement is possible | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/move_markdown_section.py` | Create | Low: a new tool with no importer | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/tools/test_move_markdown_section.py` | Create | Low: its own suite | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | 89 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B (3 target rows, one a new module). Architecture: the tool imports the standard library and `tools/_atomic_write.py` only, with the guarded bootstrap `if __package__ in (None, ""): sys.path.insert(...)` used by the tools that import `tools._tool_common`; no layering contract applies. Dependency graph: no importer. Historical: a new file. Operational: none.
- Structure: `parse_headings(text)` ignores fenced code; `find_unique(text, anchor)` returns the offset or raises `Refusal`; `select_region(text, start, end)`; `place(dest_text, heading, region, create)`; `normalize(text)`; `verify(region, new_src, new_dest, replaced)`; `main()` parses arguments, builds both new texts, verifies, then dry-runs or commits both staged writes; a `Refusal` exits 1 with the reason on standard error.
- Consumer scan (Step 3): a new file with no importer: not affected. Predictable fallout check (Step 3): module size: new file, expected below 5 KB against the 24576 B gate; skill size not affected; pinned counts: `rg` finds no test pinning the number of tools; tool inventory: two rows added (`check_tool_descriptions_sync.py`); generated blocks not affected.
- Validation baseline (Step 5): new file, no baseline; `radon cc` is run in the implementation phase; diff-cover is `N/A: tools/ is not measured by --cov=scripts`.

## Implementation steps
1. **Phase 1: Tool and tests (`REQ-001` to `REQ-006`)**
   - [ ] Create `tools/move_markdown_section.py` (`REQ-001` to `REQ-005`).
   - [ ] Create `tests/tools/test_move_markdown_section.py` (`REQ-006`).
2. **Phase 2: Tool rows (`REQ-007`)**
   - [ ] Add the inventory row and the description row to `tools/TOOL_DESCRIPTIONS.md` (`REQ-007`).
3. **Phase 3: Validation (`REQ-006`, `REQ-007`)**
   - [ ] Run the `tools/` validation sequence of `routing.md` "Adding a new tool" (ruff, mypy, bandit), the smoke `--dry-run` on two real skill files, `tools/check_tool_descriptions_sync.py`, and the module size gate; no deploy step, since no `scripts/` or `config/` file changes (`REQ-006`, `REQ-007`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/move_markdown_section.py` | Unit | `uv run pytest tests/tools/test_move_markdown_section.py`; `ruff format`, `ruff check`, `mypy`, `bandit` on both files | all pass |
| `tools/move_markdown_section.py` | Smoke | `--dry-run` of one real move between two skill files | a diff, the equality result, and no file changed |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | exit 0 |

## Risks
- **Risk**: whitespace-normalized equality hides a change that only differs in whitespace inside a code block → **Mitigation**: that is the stated contract (the Issue asks for a whitespace-normalized proof); the tool row states it, and the tool never edits the text, so a whitespace-only difference can only come from the placement, which the diff shows.
- **Risk**: an anchor that occurs once in the source also occurs in the destination, making the "no longer occurs" check ambiguous → **Mitigation**: the check applies to the new source text only.
- **Risk**: a two-file write is interrupted between the two commits → **Mitigation**: both are staged first and committed back to back; the destination is committed first, so an interruption leaves a duplicated region, never a lost one.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool and tests | Completed | — | 20261129-122204 |  |
| 2 | Tool rows | Completed | — | 20261129-122204 |  |
| 3 | Validation | Completed | — | 20261129-121600 | ruff, mypy, bandit, size gate, sync checker pass; smoke dry-run recorded; full suite 16513 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-115031_01_tools_move_markdown_section.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-115031_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120106_flowopt008_markdown-section-move-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-114011
- **Evidence revision**: 01358fed4f640fc016e0dc82dbf941299e75f995
- **Related target files**: `tools/move_markdown_section.py`, `tests/tools/test_move_markdown_section.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 (arguments, anchors) | `tools/move_markdown_section.py` | 1 | AC-1 | unit tests | Explicit in issue |
| REQ-002 | Required Changes 1 (destination heading) | `tools/move_markdown_section.py` | 1 | AC-2 | unit tests | Explicit in issue |
| REQ-003 | Required Changes 1 (replacement text) | `tools/move_markdown_section.py` | 1 | AC-3 | unit tests | Explicit in issue |
| REQ-004 | Required Changes 2 (refusals, atomic write, equality, sizes) | `tools/move_markdown_section.py` | 1 | AC-4 | unit tests | Explicit in issue |
| REQ-005 | Required Changes 3 (dry run) | `tools/move_markdown_section.py` | 1 | AC-5 | unit tests; smoke run | Explicit in issue |
| REQ-006 | Testing Expectations | `tests/tools/test_move_markdown_section.py` | 1 | AC-6 | pytest | Explicit in issue |
| REQ-007 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-7 | `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-115031 -->
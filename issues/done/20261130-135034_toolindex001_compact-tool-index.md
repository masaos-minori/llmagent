# Let an agent find a tool without reading the whole tool description file

## Priority
Low

## Summary
Provide a way to find a tool by keyword and read one short line per match, so that choosing a tool does not require reading `tools/TOOL_DESCRIPTIONS.md` in full.

## Background
Filed from the tool re-investigation requested in `memo-issue-order.md` (2026-11-30). Verified against current master:
- Confirmed (`Explicit in data`): `tools/TOOL_DESCRIPTIONS.md` is 138557 B in 400 lines. Its inventory table has 134 rows for 121 tools (name, category, description); 60 rows of its tables exceed 700 B and 13 exceed 1500 B.
- Confirmed (`Explicit in data`, measured 2026-11-30): the first sentence of an inventory description has a median of 78 characters and a 90th percentile of 215; 106 of the 134 first sentences are at most 160 characters. A name, category, and first sentence for every row would be about 20 KB, about 14% of the file.
- Confirmed (`Explicit in code`): `tools/check_tool_descriptions_sync.py` checks only that every tool file is mentioned; nothing summarizes the file, and `routing.md` and `rules/toolchain.md` point to the file for details.
- `apply_test_taxonomy_markers.py` is described in a table other than the inventory table, so a reader must consider every table.

## Problem
An agent that needs a tool has to read most of a 138 KB file or guess by name, and the descriptions that matter most (what the tool does) are buried among exit codes and option lists.

## Reason for Change
Choosing among 121 tools is a repeated step in every workflow, and the file grows with each tool. No defect is observed, so this is a usability improvement and is Low priority.

## Implementation Intent
Add a small read-only command that searches the descriptions by keyword (name, category, and text) and prints the tool name, its category, and the first sentence of its description, from the inventory and the other tables. Prefer the command to a committed generated index, because it has no second file to keep in sync; decide in the first change, and add a generated index only if the search proves insufficient. Do not change the descriptions' content.

## Target Files or Areas
- A new command under `tools/` (name: Unknown, a verb-first name such as `find_tool.py`) and its tests
- tools/TOOL_DESCRIPTIONS.md (one row for the command)
- routing.md and rules/toolchain.md (one pointer sentence, if size allows)

## Required Changes
- Implement the keyword search over every table of `tools/TOOL_DESCRIPTIONS.md`, with a text and a JSON output.
- Define how the first sentence is taken, and what happens for a long or sentence-less description.
- Add tests, document the command, and point to it where the file is referenced for choosing a tool.

## Constraints
- Read-only: it writes no file.
- It reads the description file as it is; the file's format does not change.
- The output of a query stays short (one line per tool).

## Acceptance Criteria
- [x] A keyword query prints one short line per matching tool, from every table of the description file, including a tool that is only in a secondary table.
- [x] A query for a verb such as `archive` or `stale` returns the tools a reader would expect (checked against the current file).
- [x] The command never modifies a file (proven by a test).
- [x] `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Tests over a fixture description file for each table form, a long first sentence, and a query with no match.
- A smoke run over the real file, recording the output size of a few typical queries.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` (one row) and, if size allows, one pointer sentence in `routing.md` or `rules/toolchain.md`.

## Out of Scope
- Rewriting or shortening the descriptions.
- A committed generated index (unless the first change shows the search is insufficient).
- Tool behavior changes.

## Dependencies
- Independent; `tools/TOOL_DESCRIPTIONS.md` is also edited by every tool issue and named by three open Plans (`plans/20261128-220018_adrr009_db-separation-mdq.md`, `plans/20261128-230626_adrr011_adr-stable-decision-ids.md`, `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`), so serialize those edits.

## Unresolved Questions
- Resolved: the command is `tools/find_tool.py`; a query matches the name, the category, and the text of every row of every table (option names inside a description included).
- Resolved: no explicit one-line summary is needed for now; a first sentence is cut at the first sentence end outside backticks and at 160 characters with `...` (a sentence-less row reads as its first 160 characters).

## Result (2026-11-30)
- `find_tool.py KEYWORD ...` prints one line per matching tool (name, category, first sentence), `--limit` (default 15) with a count of the rest, `--format json`, exit 1 on no match; it writes nothing (test proves it). A committed generated index was not needed.
- Smoke run over the real file: `archive` 16 lines / 2812 B, `stale` 16 lines / 2865 B (15 shown plus a count line), `taxonomy markers` 2 lines / 397 B, `plan overlap` 5 lines / 850 B. `archive` returns `manage_workitem_stage.py`, `close_procedures_batch.py`, and the archived-status checker; `stale` returns `detect_stale_references.py` first among the checkers.
- The new naming check (wftidy001 Part 2) flagged `find_tool.py`; `find` was added to `ALLOWED_VERBS`.
- `routing.md` got one pointer clause; `tools/TOOL_DESCRIPTIONS.md` got one row. `tests/tools` 2883 passed; the gate runner and the description sync pass.

## AI Implementation Instruction
Keep the command read-only and the output short. Do not change the description file's content. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-135034
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`, `tools/check_tool_descriptions_sync.py`, `routing.md`, `rules/toolchain.md`

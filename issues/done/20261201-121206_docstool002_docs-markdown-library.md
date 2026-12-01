# Migrate the docs tools to one shared Markdown module

## Priority
Medium

## Summary
Replace the duplicated document discovery, Front Matter splitting, and section parsing in the existing docs tools with the shared `tools/_docs_markdown.py` created by issues/20261201-121205_docstool001_docs-viewer-tool.md, one tool at a time, with no change to any tool's output or exit code.

## Background
The docs tools each carry their own copy of the same basic parsing (Explicit in code, checked 2026-12-01):
- document discovery: `tools/check_docs_quality.py`, `tools/_docs_consistency_lib.py` (with a prefix filter), and `tools/_docs_content_policy_helpers.py` each define a `DocFile` record and a `discover_md_files`-style function that reads every `.md` file under `docs/`;
- Front Matter handling: `tools/check_adr_preservation.py` (a text split), `tools/check_metadata_field_policy.py` (a split plus YAML parse), `tools/check_docs_structure.py`, `tools/rename_doc.py` (the `related:` entries), and `tools/manage_frontmatter.py` each have their own;
- headings and sections: `tools/check_docs_quality.py`, `tools/check_adr_preservation.py` (H2 only), and `tools/check_known_deviation_sync.py` each parse sections their own way, and `tools/_docs_consistency_lib.py` has its own heading-slug logic.

The work item side has one shared module (`tools/_workitem_markdown.py`), and the Front Matter field schema is already shared (`tools/_front_matter_schema.py`). A first partial check found the two splitters of `tools/check_adr_preservation.py` and `tools/check_metadata_field_policy.py` agree on whether a document has Front Matter for all 176 documents; the other copies were not compared.

## Problem
A change to a document rule (for example how Front Matter ends or how a heading is detected) must be made in several parsers, and they can silently drift apart. After the viewer in issues/20261201-121205_docstool001_docs-viewer-tool.md lands there will also be a new, shared parser that the older tools do not use.

## Reason for Change
The duplication raises the cost of every docs rule change and of every new docs tool, and it grows with each tool added. The checkers are fast and correct today, so this is maintainability work, not a defect: Medium priority, and it must wait for the shared module to exist.

## Implementation Intent
- Migrate one tool per change, in this order: the three `DocFile` and discovery copies first (they are the most alike), then the Front Matter splitters, then the section parsers. Extend `tools/_docs_markdown.py` only when at least two tools need a function.
- Before migrating a tool, record its output on the live `docs/` tree (stdout and exit code) and its existing tests as the characterization; after the migration the output must be byte-identical.
- Keep every tool's name, flags, exit codes, gate id, and pre-commit hook unchanged. Do not merge checkers.
- Leave `tools/check_adr_preservation.py` out until the open Plan that edits it is archived, then include it if its behavior stays identical.
- Where a copy differs from the shared function on purpose (for example a YAML parse versus a text split), keep the difference as a documented parameter or leave that copy in place and say why.

## Target Files or Areas
- `tools/_docs_markdown.py`
- `tools/check_docs_quality.py`, `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`
- `tools/check_docs_structure.py`, `tools/check_metadata_field_policy.py`, `tools/manage_frontmatter.py`, `tools/rename_doc.py`
- `tools/check_known_deviation_sync.py`
- `tools/check_module_size_tools_baseline.txt` (entries of migrated tools whose size drops)
- The existing tests of the migrated tools under `tests/tools/`
- `tools/TOOL_DESCRIPTIONS.md` (the module row, if the module's functions change)

## Required Changes
- For each tool in the order above: snapshot its output and exit code on the live tree, replace its local copies of discovery, `DocFile`, Front Matter split, or section parsing with the shared functions, delete the local copies, and show the output is identical.
- Add to `tools/_docs_markdown.py` only the parameters the migrated tools need (for example a prefix filter for discovery), with unit tests for each.
- Update `tools/check_module_size_tools_baseline.txt` for any tool that drops under the 24576 B gate (a stale entry fails `tools/check_module_size.py`) or shrinks.
- Keep `tools/TOOL_DESCRIPTIONS.md` consistent with the module's functions.

## Constraints
- No behavior change: stdout, stderr, and exit code of every migrated tool are identical on the live tree and in its existing tests.
- Each migration is independently revertable (one tool per change) and keeps the gate ids and hook ids, so `uv run python tools/run_validation_gates.py drift` stays clean.
- The tools are wired into pre-commit and CI, so a migration is verified with `uv run pytest tests/tools` and the tool's own gate before it is committed.
- `tools/check_adr_preservation.py` is a target of the open Frozen Plan `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`; do not edit it until that Plan is archived.

## Acceptance Criteria
- For each migrated tool, its output and exit code on the live `docs/` tree are byte-identical before and after, and its existing tests pass unchanged.
- After the issue, `rg` finds one `DocFile` and one discovery function for the docs tools instead of three, and no migrated tool keeps a local Front Matter split or section parser that the module provides.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py drift`, ruff, mypy, bandit, and `uv run pytest tests/tools` pass.
- Any parser left unmigrated is listed with the reason (an intentional difference or a pending Plan).

## Testing Expectations
- The existing tests of each migrated tool, unchanged.
- New unit tests in `tests/tools/test_docs_markdown.py` for each function or parameter added during migration.
- A before and after output comparison of every migrated tool on the live tree (stdout and exit code), recorded in the implementing change.
- `uv run mypy --no-namespace-packages scripts/ tools tests/eventbus` and `uv run python tools/check_test_taxonomy.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must stay accurate for the module. The behavior of the checkers does not change, so `docs/00_governance/governance_04_documentation-checks.md` needs no update; confirm this when the change lands.

## Out of Scope
- Merging checkers into one tool, changing any checker's rules, or adding checks.
- Editing `tools/check_adr_preservation.py` while its Plan is open.
- Changing `tools/_front_matter_schema.py` or the Front Matter schema.
- Any change to `docs/*.md` content.

## Dependencies
- Depends on: issues/20261201-121205_docstool001_docs-viewer-tool.md, which creates `tools/_docs_markdown.py` and its first functions.
- Related: the open Plan `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md` (see Constraints).

## Unresolved Questions
- 不明: whether every difference between the existing parsers is intentional. Only the Front Matter presence check of two splitters was compared; the characterization step of each migration decides whether a difference is kept or removed.
- 不明: how many of the migrations fit in one Plan. Assumption: the issue is filed once and the Plan may split the work into several phases, one tool each.
- Assumption: no tool outside `tools/` imports the private helpers being removed (to be confirmed with a consumer scan per migration).

## AI Implementation Instruction
- Migrate one tool at a time and verify identical output before starting the next; stop and report if any output differs.
- Do not change any checker's rules, flags, exit codes, gate ids, or hook ids, and do not edit `tools/check_adr_preservation.py` while its Plan is open.
- Delete a local copy only after its replacement is verified; do not leave aliases or wrappers for removed private names.
- Report unresolved differences between parsers instead of choosing one silently.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-121206
- **Related target files**: `tools/_docs_markdown.py`, `tools/check_docs_quality.py`, `tools/_docs_consistency_lib.py`, `tools/_docs_content_policy_helpers.py`, `tools/check_docs_structure.py`, `tools/check_metadata_field_policy.py`, `tools/manage_frontmatter.py`, `tools/rename_doc.py`, `tools/check_known_deviation_sync.py`, `tools/check_module_size_tools_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`

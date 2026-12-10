## Goal

Bring the `tools/TOOL_DESCRIPTIONS.md` rows for `check_docs_consistency.py`, `_docs_consistency_lib.py` and `check_docs_structure.py` in line with the behavior the two tool rows of this Plan describe, and remove the stale "disabled by default" claim about `--schema` (`REQ-003`; `AC-001`, `AC-003`).

## Scope
**Release unit**: N/A: not part of a release unit

One file: `tools/TOOL_DESCRIPTIONS.md`, three table rows inside it. No tool file is edited here; the described behavior changes come from Plan row 1 (the removed-name rule) and Plan row 2 (the corrected `--schema` documentation).

## Assumptions

- Verified 20261210: `tools/TOOL_DESCRIPTIONS.md` line 117 (Index table) describes `check_docs_consistency.py` as "Cross-check `docs/` claims (ports, config keys, symbol references, command contracts) against `config/agent.toml` and `scripts/`, per `--domain`" and does not name the removed-document-name rule this Plan changes. The same table's line 122 describes `check_docs_structure.py` in one clause, which stays accurate.
- Verified 20261210: `tools/TOOL_DESCRIPTIONS.md` line 257 (Domain Documentation Consistency Checkers table) describes `_docs_consistency_lib.py` as owning "references to deleted files" among its generic checks, which is the rule whose pattern and exemption change.
- Verified 20261210: `tools/TOOL_DESCRIPTIONS.md` line 304 (Docs Structure Validation table) states, for `--schema`, "it is disabled by default and does not affect existing behavior", contradicting `tools/check_docs_structure.py` lines 461-463, where omitting the flag loads the canonical schema through `tools/_front_matter_schema.py` line 60 `load_front_matter_schema`.
- Verified 20261210: `tools/check_tool_descriptions_sync.py` compares the set of documented tool file names against the set of `tools/*.py` files and reports naming violations; it does not compare row description text, so these edits are accuracy work that the checker can only confirm by staying green.
- The Index table and the detailed tables must agree with each other; a change described in one and not the other is the drift the governance rule this file exists to prevent.

## Design decisions

- Describe behavior, not implementation: the rows name what the check reports and when it exempts, without importing regex names or helper names from Plan row 1. A private symbol rename there cannot make this file stale.
- Update three rows, not one. The frozen row authorizes the `check_docs_consistency.py` row, and the other two rows describe the same two changed tools inside the same file; leaving "references to deleted files" unqualified or "disabled by default" in place would keep a false claim in the inventory after this Plan is done.
- Keep each row on one line and keep the pipe-delimited table shape, matching the surrounding rows.
- Do not add a new row for the sentence-scoping helper: the file documents tools, not functions, and `tools/_docs_consistency_lib.py` already has a row.

## Alternatives considered

- Edit only the `check_docs_consistency.py` row and report the `--schema` claim in `tools/TOOL_DESCRIPTIONS.md` as a follow-up finding: rejected, the Plan's row 2 exists precisely because the checker now documents `--schema` as default-on; leaving the inventory contradicting the tool it inventories defeats that row's purpose.
- State the exemption rule in full prose ("a marker word in the same sentence as the named basename, drawn from the marker set `retired`, `removed`, `historical`, ..."): rejected as inventory bloat; the row states the rule shape and points at `docs/00_governance/governance_04_documentation-checks.md` for the marker list, which the follow-up finding brings up to date.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Rewrite the Index row at line 117 so the description also names the removed-document-name check and its exemption: cross-check `docs/` claims (ports, config keys, symbol references, command contracts, references to removed documentation files) against `config/agent.toml` and `scripts/`, per `--domain`; a removed-file name is exempt only when the same sentence marks it as historical.
- Rewrite the detailed `_docs_consistency_lib.py` row at line 257 in the same terms: the "references to deleted files" clause becomes "references to removed documentation file names, current-style basenames included, exempt only when the sentence naming the file marks it as historical record".
- Rewrite the `--schema` sentence in the `check_docs_structure.py` row at line 304: `--schema [PATH]` validates Front Matter against a JSON Schema file, the bare flag and the omitted flag both use the canonical `schemas/doc_front_matter.json`, and schema validation is on by default; delete "it is disabled by default and does not affect existing behavior".
- Leave the `check_docs_structure.py` Index row at `tools/TOOL_DESCRIPTIONS.md` line 122 unchanged, and leave the `_front_matter_schema.py` and `_docs_markdown.py` Index rows unchanged: their described behavior does not change.

### Method
- Three in-place row edits, one per table, each keeping the single-line table-row format.
- After editing, re-read the three rows against the tools' own `--help` output and module docstrings so the inventory and the tools state the same contract.

### Details
- The wording must stay true whether or not Plan row 1 has landed when this file is read: the exemption clause describes the rule after the Plan, so this row lands in the same commit series as Plan row 1 and Plan row 3.
- The row at line 257 sits in a table whose intro paragraph at line 250 already says the checkers share `Issue` from `_docs_consistency_lib.py`; keep that paragraph untouched.
- `tools/check_docs_structure.py`'s "A glob that matches no file is an error" sentence in the same row at line 304 stays: Plan row 2 fixes the docstring example, not that behavior.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` must stay green: it validates documented-name presence and naming rules, both unaffected by description text.
- `docs/00_governance/governance_04_documentation-checks.md` line 153 carries the same stale `Opt-in --schema` claim; it is a Reference File of this Plan and a follow-up finding, not an edit target.
- `rules/toolchain.md` and the CI workflow call the tools by flag, not by description text; no command changes.

## Security considerations

- N/A: an inventory document. No executable content, and the described tools write nothing during a check run.

## Rollback considerations

- Revert this file alone (`git checkout -- tools/TOOL_DESCRIPTIONS.md`). It carries no behavioral dependency, so reverting it never breaks a checker or a test.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- `uv run python tools/check_docs_structure.py docs/23_agent/*.md --area agent` and `uv run python tools/check_docs_consistency.py --domain agent` exit 0, so the tools match the rows written about them.
- `uv run python tools/run_validation_gates.py` exits 0 after `git add -N` of the new procedure files.
- Manual read of the three edited rows against `uv run python tools/check_docs_structure.py --help` for wording agreement.

## Completion criteria

- No row in `tools/TOOL_DESCRIPTIONS.md` claims that `--schema` validation is disabled by default, and the `check_docs_structure.py` row states that the omitted flag uses the canonical schema.
- Both the Index row and the detailed row describe the removed-document-name rule with its same-sentence exemption.
- `check_tool_descriptions_sync.py` and `run_validation_gates.py` exit 0, with commands and exit codes recorded.

## Out of Scope

- `docs/00_governance/governance_04_documentation-checks.md` line 153 and `tests/tools/test_check_docs_structure.py` line 7 (follow-up findings).
- Any change to a tool's behavior, flags or output (`tools/check_docs_consistency.py` is a Reference File of this Plan).
- The tool files themselves: `tools/_docs_consistency_lib.py` (Plan row 1) and `tools/check_docs_structure.py` (Plan row 2).
- `docs/23_agent/agent_00_document-guide.md` (Plan row 5) and `docs/10_adr/adr_01_index.md` (Plan row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the three rows | Completed | 20261210-125121 | 20261210-125121 | rows 117, 257 and 304 rewritten in place; row 122 untouched |
| 2 | Confirm the wording matches the tools after Plan rows 1 and 2 land | Completed | 20261210-125121 | 20261210-125121 | wording re-checked against tools/_docs_consistency_lib.py and tools/check_docs_structure.py after Plan rows 1 and 2 landed 20261210-124940 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-125121 | 20261210-125121 | check_tool_descriptions_sync.py exit 0, run_validation_gates.py fast mode green |
| 4 | Report the follow-up findings this file surfaces | Completed | 20261210-132847 | 20261210-132847 | check_tool_descriptions_sync.py exits 0 and check_docs_consistency --domain tools exit 0; batch end: full suite and diff-cover gates pass |

### Verification Findings
- (confirmed) dependency gate 20261210-122718: the Plan is `Ready` and not `Gated`; structure and stale-reference checks pass for this document.
- (confirmed) the four cited rows sit where the Procedure states: the `check_docs_consistency.py` Index row at line 117, the `check_docs_structure.py` Index row at line 122 ("Validate structural conventions of `docs/*.md`", still accurate), the `_docs_consistency_lib.py` detailed row at line 257 and the `check_docs_structure.py` detailed row at line 304.
- (confirmed) line 117's parenthetical list ("ports, config keys, symbol references, command contracts") names no removed-document-name rule, and the line 257 clause about "references to deleted files" states no exemption rule; line 304 states "it is disabled by default and does not affect existing behavior" against `tools/check_docs_structure.py` lines 461-463, which load the canonical schema when the flag is absent: `AC-003` reproduced for the inventory.
- (confirmed) the overlap the gate reports is compatible: the two other open Plans it names each rewrite a different row of `tools/TOOL_DESCRIPTIONS.md`, one for a test-integrity checker and one for the reference-table generator, and ci002's own Step 8b overlap judgment already records this Plan as compatible; no row this document rewrites is a target of those two Plans.
- (confirmed) `docs/00_governance/governance_04_documentation-checks.md` line 153 repeats the stale "Opt-in `--schema <file>`" claim; it is a Reference File, so it stays a follow-up finding.
- (confirmed) `tools/check_tool_descriptions_sync.py` validates documented names and naming rules rather than description prose, and every table row in this file is a single line: the three rewrites must stay single-line rows.
- (confirmed) evidence-freshness pass 20261210-122718 reports five changed Reference Files (`config/agent.toml`, `docs/00_governance/governance_04_documentation-checks.md`, `tests/tools/test_check_docs_structure.py`, `tools/TOOL_DESCRIPTIONS.md`, `tools/check_tool_descriptions_sync.py`) against revision `affcbd475c83`; re-reading them confirms the described behavior and the cited line numbers.

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Plan rows 1 and 2 must land before the rows written about them can be confirmed accurate | Yes: Plan rows 1 and 2 landed 20261210-124940 and the three rows were re-checked against both tools | 20261210-125121 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261207-160244_memc006_memory-docs-gate-regen.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110540_memc006_memory-docs-gate-regen.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-085517
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

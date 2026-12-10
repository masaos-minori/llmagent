# Clear the two content failures that keep the Governance Docs Consistency workflow red

## Priority
High

## Summary
Two checkers of the Governance Docs Consistency workflow exit 1 on the current repository content, independent of the missing PyYAML install: the issue inventory conformance check rejects the `Related` field of `MCP-003`, and the document structure check rejects ADR-008 because it exceeds its recorded size ceiling. Resolve both without weakening the checks, so the workflow can conclude `success` once its dependency install is fixed.

## Background
- Reproduced this cycle with PyYAML and orjson installed, in the project venv and in an isolated Python 3.13 environment (identical results) (Operationally observed):
  - `uv run python tools/check_issue_inventory_conformance.py` exits 1: `governance_03_issue-and-uncertainty-management.md:94: MCP-003: Related -> ADR-004 unresolved (neither heading nor placeholder exists)`.
  - `uv run python tools/check_docs_structure.py "docs/**/*.md"` exits 1: `adr_02_05_008_db-seven-sqlite-store-separation.md: size 68132 bytes exceeds 66597 byte limit`. The same finding makes the `--schema schemas/doc_front_matter.json` invocation exit 1. The `--check-duplicates` invocation also exits 1 on duplicate links, but its workflow step is labeled informational.
- MCP-003 cause: the `Related` value is `ADR-004 Approval Record (RAG derived-index classification, approved 2026-12-04), registry/component_mandatoriness.yaml` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:106`). The checker splits that value on commas and whitespace and treats every token matching `^[A-Z]+-\d+$` as an inventory ID, so the document identifier `ADR-004` is looked up as an entry and not found (`tools/check_issue_inventory_conformance.py:551-581`) (Explicit in code). No other `Related` or `Related NC` value in the file names an `ADR-NNN` token (Operationally observed).
- The `Related` text was written by `23ac5048d` (2026-12-04) (git history).
- ADR-008 cause: `tools/_docs_size_exceptions.py` records a ceiling of 66597 bytes for this file, described as "equals the file's accepted size", added by `e31ce577a` (2026-12-08). The file is 68132 bytes at that same commit and at HEAD, so the recorded ceiling was already 1535 bytes below the real size when it was set (`git show e31ce577a:docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md | wc -c`) (Operationally observed). The default limit is `MAX_SIZE = 65536` in `tools/check_docs_structure.py:41`.
- The gate has therefore been red for these two causes since 2026-12-04 and 2026-12-08, hidden behind the earlier `ModuleNotFoundError` crash of the same workflow.
- The two memc006 procedures that touch neighboring files already record the ADR-008 size breach as a Plan blocker and write nothing to that file (`implementations/20261210-085517_02_tools_check_docs_structure.py.md`, `implementations/20261210-085517_06_docs_10_adr_adr_01_index.md.md`), so it is acknowledged but not owned by any issue.

## Problem
The workflow that verifies the governance and ADR documents cannot go green. A reader cannot tell a real regression from this standing noise, and a genuine new violation in the same two checkers would be indistinguishable from it.

## Reason for Change
The dependency fix (the install issue for these workflows, ci003) will let the workflow run past its first step for the first time, and it will then fail on these two findings. Fixing them together with that change gives a first green run. Timing follows that issue; severity is High because a documented CI gate stays permanently red.

## Implementation Intent
Resolve each finding at its cause and keep every checker as strict as it is now.

- MCP-003: make the entry state its ADR reference in a form the inventory checker accepts, or make the checker ignore document identifiers that are not inventory prefixes. Prefer the smaller change that keeps the checker's rule for real inventory IDs unchanged; decide it once and apply it to every entry.
- ADR-008 size: either bring the file within the limit it was accepted at by removing content that the Current-Specification-Only Policy allows removing, or record a corrected ceiling with its owner approval. Do not raise a ceiling, remove protected ADR content, or write an approval on behalf of the owner.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `tools/check_issue_inventory_conformance.py`
- `tests/tools/test_check_issue_inventory_conformance.py`
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- `tools/_docs_size_exceptions.py`

## Required Changes
- Decide the MCP-003 path (entry wording or checker rule) and apply it; if the checker changes, add a positive fixture (a `Related` value with a document identifier such as `ADR-004` passes) and keep a negative fixture (an unknown inventory ID such as `MCP-999` still fails).
- For ADR-008, classify what is removable versus protected (`## Approval`, Known Deviations, invariants, decisions, related and implementation references), then either compress only removable content or record a corrected ceiling with the owner's approval and a dated comment naming the change, as the exceptions file requires.
- Re-run every governance workflow command locally after the dependency install, and record each exit code.
- Keep the diff to the target files.

## Constraints
- Approved decisions, invariants, approval records, Known Deviations, and pending amendments stay unchanged; `tools/check_adr_preservation.py` reports no ERROR for the ADR file.
- A new or raised ceiling in `tools/_docs_size_exceptions.py` requires the repository owner's approval per the exceptions rule of `docs/00_governance/governance_04_documentation-checks.md`; an implementer MUST NOT write or infer that approval. `MAX_SIZE` is not changed.
- The inventory checker keeps failing on an unresolved real inventory ID.
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy.
- `tools/` module size baselines only shrink (`tools/check_module_size_tools_baseline.txt`): measure a changed tool's bytes before editing.

## Acceptance Criteria
- `uv run python tools/check_issue_inventory_conformance.py` exits 0.
- `uv run python tools/check_docs_structure.py "docs/**/*.md"` and the same command with `--schema schemas/doc_front_matter.json` exit 0.
- Every command of the blocking steps (all checker steps except the informational duplicate-link report) of `.github/workflows/governance-docs-consistency.yml` exits 0 locally with `pyyaml` and `orjson` installed in a clean Python 3.13 environment.
- No protected ADR content changed and no approval text was written by the implementer.
- After the dependency install lands and this change is pushed, the Governance Docs Consistency workflow run concludes `success`, or each remaining failing step is classified separately.

## Testing Expectations
- Run the commands above before and after, and record exit codes.
- If `tools/check_issue_inventory_conformance.py` changes: unit tests in `tests/tools/test_check_issue_inventory_conformance.py` with the positive and negative fixtures; mutation check by reverting the fix.
- `uv run python tools/check_adr_preservation.py`, `check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, and `uv run python tools/run_validation_gates.py --full`.
- Confirm the workflow conclusion with `gh run list --workflow governance-docs-consistency.yml` after the confirming push.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md` changes only if the entry wording path is chosen (the `Related` field of `MCP-003`). The ADR-008 file changes only if the compression path is chosen, and then only removable content. `tools/TOOL_DESCRIPTIONS.md` changes only if the checker's documented behavior changes.

## Out of Scope
- The missing PyYAML and orjson install in the workflows (`issues/done/20261210-071734_ci003_docs-workflows-missing-pyyaml.md`, planned in `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md`).
- The informational duplicate-link report.
- The decision recorded in MCP-003 itself (the registry `failure_category`), which stays pending with the maintainer.
- Raising `MAX_SIZE` or any other file's ceiling.
- The memc006 procedures' own edits.

## Dependencies
- Coordinated with `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md` (sequencing, not blocking): the workflow only reaches these two steps after that Plan's install change lands, so the first green run needs both.
- Avoid editing `tools/_docs_size_exceptions.py` or the ADR-008 file in parallel with `implementations/20261210-085517_02_tools_check_docs_structure.py.md` and `implementations/20261210-085517_06_docs_10_adr_adr_01_index.md.md`; both procedures leave those files untouched today, so re-check before editing.
- Re-verify the sizes and line numbers above against current source before editing.

## Unresolved Questions
- Which MCP-003 path the maintainer prefers: reword the `Related` entry or narrow the checker (`不明`; no recorded decision).
- Whether the owner accepts a corrected ceiling for ADR-008 or expects compression to the recorded 66597 bytes (`不明`; the exceptions file records the 2026-12-08 approval for 66597 bytes, not for 68132).
- Whether the workflow's other blocking steps pass in CI (`Needs confirmation`; the local run covers the checker commands, not the Actions environment).

## AI Implementation Instruction
Fix each finding at its cause and keep the checkers' strictness. Do not write an approval, raise `MAX_SIZE`, add `continue-on-error`, or remove protected ADR content. Measure the ADR-008 byte size and the changed tool's size before editing. Run the governance commands and the ADR checkers and report commands and exit codes. Stop and report if the ADR-008 fix needs an owner decision.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-094739
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `tools/check_issue_inventory_conformance.py`, `tests/tools/test_check_issue_inventory_conformance.py`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `tools/_docs_size_exceptions.py`

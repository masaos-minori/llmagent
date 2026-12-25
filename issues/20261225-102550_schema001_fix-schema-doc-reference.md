# Fix the stale policy file name in the front matter schema description

## Priority
Low

## Summary
The `description` of the `class` property in `schemas/doc_front_matter.json` names a file, `00_governance_01_documentation-policy.md`, that does not exist. Correct the reference to the current file `governance_01_documentation-policy.md`.

## Background
Found while reconciling `docs/00_governance/` (a documentation compression and consistency review). The governance documents were renamed from the `00_governance_NN_*` form to `governance_NN_*`; the schema description kept the old name. `plans/done/20261224-122632_govdoc001_class-value-set-divergence.md` already aligned the `class` enum of this schema with `governance_01` but did not touch the description text. Evidence: `rg -n "00_governance_0" schemas/` reports exactly one hit, `schemas/doc_front_matter.json:55`; `ls docs/00_governance/governance_01_documentation-policy.md` succeeds. (Explicit in code)

## Problem
A reader or tool consumer of the schema is pointed at a nonexistent file when looking up the six document classes. No checker or test reads this description string (`rg -n "Document class" tools tests` reports no hit on it), so the error is invisible to every gate.

## Reason for Change
Low-risk correction of a documentation-only string in a configuration artifact. It is not time-sensitive; it only keeps the schema's own pointer to its canonical source (`governance_01` Document Classification) valid.

## Implementation Intent
Replace only the stale file name inside the `description` string with the current file name. Do not change the `class` enum, the property set, or any other description. Keep the schema valid JSON.

## Target Files or Areas
- `schemas/doc_front_matter.json` (the `class` property `description`)

## Required Changes
- Change `00_governance_01_documentation-policy.md` to `governance_01_documentation-policy.md` in the `class` property description.

## Constraints
- The schema is consumed by `tools/check_docs_structure.py --schema` and `tools/_front_matter_schema.py`; the edit must leave the JSON valid and the schema semantics unchanged.
- `description` strings carry no validation semantics; no enum, `required`, or type may change.

## Acceptance Criteria
- `rg -n "00_governance_0" schemas/` reports no hit.
- The description names `governance_01_documentation-policy.md`, which exists under `docs/00_governance/`.
- `uv run python tools/check_docs_structure.py --schema schemas/doc_front_matter.json` reports no new finding.

## Testing Expectations
- Run `uv run python -c "import json; json.load(open('schemas/doc_front_matter.json'))"` to confirm valid JSON.
- Run `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_docs_structure.py -q` to confirm the schema consumers are unaffected.
- No new test is required: the change is a documentation-only string.

## Documentation Impact
No documentation page changes. Distribution note: `deploy/deploy.sh` syncs `schemas/` to production, so the corrected string reaches `/opt/llm/` only through a deploy; it has no runtime effect.

## Out of Scope
- Any other schema property, enum, or description text.
- The historical rename comment in `tools/check_needs_confirmation_inventory.py` (it names the old files deliberately, to explain the rename).
- Whether the schema `area` enum should keep the unused `adr` and `security` values (`governance_02` states the active set does not use them).
- Archived plans and implementation procedures under `*/done/`.

## Dependencies
N/A: none. The sibling check found `plans/done/20261224-122632_govdoc001_class-value-set-divergence.md` (archived, same file, different defect); it does not overlap this issue. Command: `uv run python tools/view_workitem.py list --dir all --since 20261101 --grep "doc_front_matter|front_matter.json|schemas/"`.

## Unresolved Questions
N/A: none.

## AI Implementation Instruction
Change only the one file name inside the `class` description of `schemas/doc_front_matter.json`. Do not reformat the JSON, reorder keys, or touch other properties. Run the Testing Expectations commands and stop on any unexpected finding.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-102550
- **Related target files**: `schemas/doc_front_matter.json`

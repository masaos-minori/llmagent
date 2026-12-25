## Goal
- Make the `class` property description in `schemas/doc_front_matter.json` name the existing file `governance_01_documentation-policy.md` instead of the nonexistent `00_governance_01_documentation-policy.md`.

## Priority
Low

## Scope
- **In-Scope**: replace the stale file name inside the `class` property `description` string of `schemas/doc_front_matter.json`.
- **Out-of-Scope**: any other schema property, enum, or description; the historical rename comment in `tools/check_needs_confirmation_inventory.py`; the unused `adr` and `security` values of the `area` enum; archived plans and implementation procedures under `*/done/`; archived file names that contain `00_governance_01` in `tools/check_archived_status_baseline.txt` and `tools/check_status_value_baseline.txt`.
- **Dependencies**: N/A: none. The only sibling found is the archived Plan for the `class` enum alignment (`govdoc001`), which touched the same file but a different defect and is complete.

## Background
Found while reconciling `docs/00_governance/` (a documentation compression and consistency review). The governance documents were renamed from the `00_governance_NN_*` form to `governance_NN_*`; the schema description kept the old name. `plans/done/20261224-122632_govdoc001_class-value-set-divergence.md` already aligned the `class` enum of this schema with `governance_01` but did not touch the description text. Evidence: `rg -n "00_governance_0" schemas/` reports exactly one hit, `schemas/doc_front_matter.json:55`; `ls docs/00_governance/governance_01_documentation-policy.md` succeeds. (Explicit in code)

Verification update (plan-to-implementation-procedure Step 3a, 20261225): the edit was already made by commit `9a7caa3e3` (`fix(schemas): correct the policy file name in the class description`, 20261225 11:41), one changed line in `schemas/doc_front_matter.json`. `rg -n "00_governance_0" schemas/` reports no hit, the JSON is valid, `check_docs_structure.py --schema` reports `All checks passed`, and the two consumer test modules report 88 passed. No implementation procedure is needed; REQ-001 and REQ-002 hold. The deploy hand-off (Step 2, second item) stays the owner's decision and is not performed. (Explicit in code)

## Problem
A reader or tool consumer of the schema is pointed at a nonexistent file when looking up the six document classes. No checker or test reads this description string (`rg -n "Document class" tools tests` reports no hit on it), so the error is invisible to every gate.

## Reason for Change
Low-risk correction of a documentation-only string in a configuration artifact. It is not time-sensitive; it only keeps the schema's own pointer to its canonical source (`governance_01` Document Classification) valid.

## Implementation Intent
Replace only the stale file name inside the `description` string. Keep the `class` enum, the property set, key order, and formatting unchanged, and keep the JSON valid.

## Requirements
- `REQ-001`: The `class` property `description` in `schemas/doc_front_matter.json` MUST name `governance_01_documentation-policy.md`.
- `REQ-002`: No other byte of the schema changes, and the schema consumers keep passing.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `schemas/doc_front_matter.json` | Modify: change `00_governance_01_documentation-policy.md` to `governance_01_documentation-policy.md` in the `class` property `description`. | The string at line 55 points at a file that does not exist. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2`, `AC-3` | `rg -n "00_governance_0" schemas/` reports one hit at line 55 (`"description": "Document class ..."`); the `class` enum has 6 values matching the six classes of `governance_01` section `## Document Classification` (line 49) (checked in Step 2) | `tests/tools/test_front_matter_schema.py`, `tests/tools/test_check_docs_structure.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Confirms the file exists and defines the Document Classification the description points to. | `REQ-001` |
| `tools/_front_matter_schema.py` | Schema loader; confirms `description` carries no validation semantics. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "00_governance_0" schemas/` reports no hit.
- `AC-2` (`REQ-001`): The description names `governance_01_documentation-policy.md`, which exists under `docs/00_governance/`.
- `AC-3` (`REQ-002`): `uv run python tools/check_docs_structure.py --schema schemas/doc_front_matter.json` reports `All checks passed`, and `git diff --stat` shows one file with one changed line.

## Tests
- `REQ-001`: `uv run python -c "import json; json.load(open('schemas/doc_front_matter.json'))"` confirms valid JSON.
- `REQ-002`: `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_docs_structure.py -q` stays green (88 passed at plan time).
- No new test: the change is a documentation-only string and the design adds no branch.

## Documentation Impact
N/A: no `docs/*.md` page changes. The corrected string reaches `/opt/llm/schemas/` only through a deploy (`deploy/deploy.sh` copies `schemas/`), and it has no runtime effect.

## Assumptions
- The other `00_governance_01` occurrences found outside `schemas/` are archived file names and a deliberate historical comment, so they are not defects of this Plan (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None. Every Issue claim was confirmed against current source. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `schemas/doc_front_matter.json` | Modify | Low: the string has no validation semantics and no checker reads it | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one target file, no interface or schema-shape change. Consumer scan: `tools/check_docs_structure.py`, `tools/_front_matter_schema.py`, and `tools/check_metadata_field_policy.py` load the schema and read enums and required keys, not `description` text (checked in Step 3). The edit is a single-line substitution; no reformatting.

## Implementation steps
1. **Phase 1: Edit**
   - [ ] Replace the stale file name in the `class` property `description` (`REQ-001`; `schemas/doc_front_matter.json`).
2. **Phase 2: Verification and deployment hand-off**
   - [ ] Run the JSON validity check and the schema consumer tests, and confirm one changed line in `git diff --stat` (`REQ-002`; `schemas/doc_front_matter.json`).
   - [ ] Hand off to `skills/deploy/SKILL.md` only if the user decides to deploy; prerequisite: the change is committed and pushed first (`REQ-001`; `schemas/doc_front_matter.json`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `schemas/doc_front_matter.json` | Static check and unit | `uv run python tools/check_docs_structure.py --schema schemas/doc_front_matter.json`; `uv run pytest tests/tools/test_front_matter_schema.py tests/tools/test_check_docs_structure.py -q` | `All checks passed`; 88 passed | `All checks passed`; 88 passed (run at plan time) |

## Risks
- **Risk**: an edit reformats the JSON or touches another key → **Mitigation**: replace the one substring and check `git diff --stat` for one changed line (`AC-3`).
- **Risk**: the corrected string stays stale in `/opt/llm/schemas/` → **Mitigation**: no runtime effect; it is delivered by the next deploy, which is the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the `class` description (`schemas/doc_front_matter.json`) | Completed | 2026-12-25 | 2026-12-25 | Done by 9a7caa3e3 |
| 2 | Verify and hand off deployment (`schemas/doc_front_matter.json`) | Completed | 2026-12-25 | 2026-12-25 | Verified (88 passed, schema check passed); deploy not performed, owner decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-102550_schema001_fix-schema-doc-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-112031
- **Evidence revision**: 6165de1b1ed76a4019f3533da340061665315efe
- **Related target files**: `schemas/doc_front_matter.json`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `schemas/doc_front_matter.json:55` | `schemas/doc_front_matter.json` | 1, 2 | AC-1, AC-2, AC-3 | `tests/tools/test_front_matter_schema.py`, `tests/tools/test_check_docs_structure.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints and Testing Expectations | `schemas/doc_front_matter.json` | 1, 2 | AC-1, AC-2, AC-3 | `tests/tools/test_front_matter_schema.py`, `tests/tools/test_check_docs_structure.py` | Confirmed by repository evidence |

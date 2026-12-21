# Decide whether the audit conversion tools can be retired

## Priority
Low

## Summary
Five untested, unreferenced tools drive the audit test-conversion cycle: `tools/apply_audit_test_conversion_loop.py`, `tools/apply_audit_hand_decisions.py`, `tools/write_audit_hand_decisions.py`, `tools/rename_audit_slot_tests.py`, and `tools/normalize_audit_capture_tests.py`. Two earlier Plans kept them because the cycle might still be open. This issue asks the maintainer for that one fact and, if the cycle is closed, retires them.

## Background
- Decision `D3` of `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` retired the six-member conversion cluster and kept the driver and decision tools, because the cycle state lives outside the repository (its `UNK-02`).
- `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` kept the same five again (disposition table; its `UNK-04`) and said a separate Issue should follow "after the maintainer states the cycle is closed".
- Facts (2026-12-20): each of the five has one commit (2026-12-06), no companion test in `tests/tools/`, and no reference from skills, rules, prompts, or docs. The driver `apply_audit_test_conversion_loop.py` is named by no other file. `apply_audit_hand_decisions.py`, `write_audit_hand_decisions.py`, and `rename_audit_slot_tests.py` are named only by the driver and by each other. `normalize_audit_capture_tests.py` is also named by three helper modules outside the family: `tools/_mcp_capture_shapes.py`, `tools/_audit_capture_rules.py`, and `tools/_mcp_capture_rules.py`. The two archived Plans of the migration (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md`, `plans/done/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`) are closed.
- Fact: the cycle's working directory named in the toolinv001 evidence (under the system temporary directory, in a folder named opencode) does not exist on this host. That says nothing about the host where the cycle ran: unknown.

## Problem
Five tools (about 49 KB of source) stay in the inventory only because a maintainer fact is missing, and the run line of `Tool lifecycle` in `tools/TOOL_DESCRIPTIONS.md` keeps listing them.

## Reason for Change
The condition both earlier Plans set for retirement is a single statement from the maintainer; recording it now closes the question for good, or keeps the tools with a reason.

## Implementation Intent
Ask the maintainer the two questions under Unresolved Questions in the Plan step. If the answer is "closed", retire the five tools following `rules/pipeline.md` "Retiring a tool" (remove description rows in the same change, check helper modules that name the normalizer, run the sync check). If "open", record the expected end condition in `tools/TOOL_DESCRIPTIONS.md` so the next inventory does not re-ask.

## Target Files or Areas
- The five tools above; companion tests: none exist.
- `tools/TOOL_DESCRIPTIONS.md` (rows and the `Tool lifecycle` run line)
- The helper modules `tools/_mcp_capture_shapes.py`, `tools/_audit_capture_rules.py`, and `tools/_mcp_capture_rules.py` (they name the normalizer; Unknown whether the name is a live import or a comment)

## Required Changes
- Record the maintainer's answer in the Plan.
- If closed: remove the five tools and their description rows; resolve every helper-module reference first (importers before importees); re-run the inventory command and update the run line.
- If open: add the end condition to the description rows and make no deletion.

## Constraints
- A deletion needs the maintainer's explicit confirmation of the file list (AGENTS.md Policy on multi-file destructive commands).
- The five are one release unit with the description rows (the sync check fails between a script deletion and its row removal).

## Acceptance Criteria
- The maintainer's answer is recorded.
- Closed case: whole-word search for the five names finds no live reference; sync check, drift check, and the default test selection show no new failure compared with the baseline.
- Open case: no file deleted, end condition recorded.

## Testing Expectations
- Same checks as the toolretire001 release unit: whole-word search, `check_tool_descriptions_sync.py`, `run_validation_gates.py` (fast), full default selection against the baseline.

## Documentation Impact
Yes: `tools/TOOL_DESCRIPTIONS.md` (rows and the lifecycle run line).

## Out of Scope
- The kept procedure-cycle aids (issue `procaid001`).
- Any change to the converted tests themselves.

## Dependencies
- Depends on a maintainer statement (no other issue).

## Unresolved Questions
- Is the hand-decision conversion cycle of the audit emission migration closed? (Unknown)
- If open, what event ends it? (Unknown)

## AI Implementation Instruction
Do not start the deletion before the answer is recorded. Ask with the exact list of five file names.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122354
- **Related target files**: `tools/apply_audit_test_conversion_loop.py`, `tools/apply_audit_hand_decisions.py`, `tools/write_audit_hand_decisions.py`, `tools/rename_audit_slot_tests.py`, `tools/normalize_audit_capture_tests.py`, `tools/TOOL_DESCRIPTIONS.md`

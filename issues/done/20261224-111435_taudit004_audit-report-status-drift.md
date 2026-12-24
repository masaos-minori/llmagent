# The stored test-audit report still records an implemented finding as open

## Priority
Medium

## Summary
Update `docs/test_audit_report.md` so its `F-002` finding and its `T-002` task record the state the
repository is actually in.

## Background
`docs/test_audit_report.md` is the stored report of an earlier test-suite audit. Its
`F-002`/`T-002` rows describe a gap between a documented startup failure and the code, and route
the fix through the maintainer decision of 2026-12-09 recorded in
`issues/done/20261209-180644_test002_embedding-dimension-pins.md`. The status claims below were
re-measured at HEAD `1ccb5881b`.

## Problem
The finding is implemented, and the report still presents it as unimplemented:
- `docs/test_audit_report.md:44` states "No implementation exists: `memory_embed_dim` appears in no
  file under `scripts/`, `config/`, or `docs/`, and `embedding_dimensions` appears nowhere in
  `scripts/`." At HEAD the key is configured (`config/agent.toml:151`), the startup check exists
  (`scripts/agent/startup_validation.py:152` `_check_embedding_dimensions`, called at line 336, and
  it reads `ctx.cfg.memory.memory_embed_dim` at line 163), and the module it cites has no skip
  marker left (`rg -n "skip" tests/agent/test_startup_memory_failures.py` reports nothing, over 8
  defs, including `test_embedding_dimensions_fatal_when_mismatch` at line 97 and
  `test_embedding_dimensions_ok_when_match` at line 109).
- The same row names a "third unconditional skip": `tests/agent/test_context.py:22`
  (`skipif(True)`, "Requires real `config/agent.toml`"). At HEAD that decorator is a conditional
  `@pytest.mark.skipif(not _AGENT_TOML.is_file(), ...)` at line 28 on
  `class TestRestrictToUnconditional`, and `config/agent.toml` exists, so the class runs.
- `docs/test_audit_report.md:24` still summarizes "three pins never execute because they carry an
  unconditional skip (F-002)", the task table at line 61 still lists `T-002` as work to do
  ("Implement the check per the maintainer's 2026-12-09 decision"), the traceability table at line 85
  keeps `F-002` at "Confirmed; decision recorded 2026-12-09", and the execution order at line 95 still
  lists `T-002` as pending work.
The report's other findings (`F-001`, `F-003`, `F-004`) are not re-examined here.

## Reason for Change
The report is the document a later agent or reviewer reads to learn what test debt exists. A finding
that reads as open invites re-implementing a check that already runs, and it makes the report's
"weakest area" sentence wrong.

## Implementation Intent
Treat `docs/test_audit_report.md` as a status record, not an immutable transcript: mark `F-002` as
closed with the closing evidence (the configuration key, the startup check, the un-skipped pins) and
the date, mark `T-002` as completed, and remove or date-stamp the pending-work sentence in the
execution order. Keep the finding's original description so the history stays readable.

## Target Files or Areas
- `docs/test_audit_report.md`

## Required Changes
- Update the `F-002` detail paragraph so it no longer claims the key and the check are absent.
- Update the same paragraph's `tests/agent/test_context.py` skip claim so it names the conditional
  decorator the file actually carries.
- Update the summary sentence that names `F-002` as three never-executing pins.
- Move `F-002` and `T-002` to a completed status in the traceability table and the execution order.
- Re-verify each replacement statement against the live tree before writing it.

## Constraints
- Do not rewrite the other findings' content, severity, or IDs.
- Do not delete the finding rows: a status record must show what was closed, not erase it.
- The report's own commands and citations must resolve to real files (`tools/check_docs_structure.py`
  and the docs-content policy checkers read `docs/`).

## Acceptance Criteria
- `rg -n "No implementation exists" docs/test_audit_report.md` reports no stale claim about
  `memory_embed_dim`.
- `rg -n "skipif\\(True\\)" docs/test_audit_report.md` reports no match, and any skip the row still
  names is quoted from the file it cites.
- The `F-002` row and the `T-002` row read as closed, with the closing evidence and date named.
- Every file path and symbol named in the updated rows exists at HEAD.
- `uv run python tools/check_docs_structure.py` and the validation gates that cover `docs/` pass.

## Testing Expectations
- Documentation-only change: no pytest run required for behavior, but the docs gates must pass
  (`uv run python tools/run_validation_gates.py --full --only docs,reference-drift` or the gate
  selection the toolchain reports for a `docs/`-only change).
- Manual verification: each cited path (`config/agent.toml`, `scripts/agent/startup_validation.py`,
  `tests/agent/test_startup_memory_failures.py`) is opened and read.

## Documentation Impact
This is the documentation change: one audit report's status rows and its summary sentence. Record
the closing evidence (file and symbol names, no line numbers) rather than a narrative.

## Out of Scope
- Re-running the audit or re-scoring `F-001`, `F-003`, `F-004`.
- Any change to `tests/agent/test_startup_memory_failures.py` or the startup check.
- Adding new findings to the report.

## Dependencies
None. Related history: `issues/done/20261209-180644_test002_embedding-dimension-pins.md` is the
issue that closed the implementation half of `F-002`.

## Unresolved Questions
- Does the maintainer want the report to keep a "closed findings" section, or to move closed rows
  into a separate archive document?

## AI Implementation Instruction
Read every line you edit and re-verify its claim against the tree first. Keep the finding IDs,
severity, and history intact; change status and stale claims only. Do not invent line numbers in the
replacement text.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111435
- **Related target files**: `docs/test_audit_report.md`

# Resolve the latency stats that no production code records

## Priority
Medium

## Summary
`/stats` prints a latency section, the session persister summarizes it, and two descriptions name two different
key domains, but no production code writes a latency sample anywhere. Decide whether a step must record samples;
if nothing records them, remove the display section, the view-model field, and the persisted summary. Record the
module's `ADR-019` status without proposing a merge.

## Background
- `scripts/agent/context.py:286-287` declares `stat_latency: dict[str, list[float]]` with the comment "Per-step
  latency samples (seconds); keyed by step name". The only writes are the field default and the reset at `:307`;
  no code appends a sample. (Explicit in code)
- `scripts/agent/commands/models.py:13` describes `LatencySnapshot` as "Per-tool latency stats mapping tool_name
  to a list of elapsed-second samples". The generated reference row repeats the same wording
  (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:52`). (Explicit in code)
- `scripts/agent/commands/cmd_config_stats.py:148-158` prints the latency block and iterates a hardcoded
  `["llm"]`, so a key other than `llm` cannot be displayed even when present. (Explicit in code)
- `scripts/agent/session_persister.py:126-131` summarizes every key of the mapping, and `:425` writes the summary
  into `session_summary`; `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:122` lists latency
  among the persisted counters. (Explicit in code)
- `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md:155` states that
  `/stats` reports latency, and `:162` states that the section aggregates only the `"llm"` samples and that
  tool-call latencies are not included. (Explicit in code)
- No test asserts the latency display. Tests set the mapping as fixture state only
  (`tests/agent/test_repl.py:692`, `tests/agent/commands/test_agent_cmd_config.py:46`,
  `tests/agent/commands/test_cmd_config_char.py:63`); the `test_repl.py` fixture carries a `"compress"` key that
  the display cannot print, and that test covers persistence, not output. (Confirmed by repository evidence)
- `ADR-019` candidate rule: `scripts/agent/commands/models.py` is 1046 B with exactly one production importer
  (`scripts/agent/commands/cmd_config_stats.py:19`), so it is a recorded candidate whose target is that importer,
  gated on per-candidate owner approval. The current scan at HEAD `65db5dd16` confirms fan-in 1, fan-out 0, no
  cycle, and is recorded in the confirmation issue of this batch. (Confirmed by repository evidence)

## Problem
Three descriptions of the same data disagree. The state comment says the mapping is keyed by step name, the
docstring and the generated reference say `tool_name`, and the display reads one literal key. Because no
producer exists, the operator-facing latency section never prints in a live session and the persisted latency
summary is always empty, so the documentation presents a reported counter that the system cannot report. The
disagreement also decides the wrong thing: whether the key domain is steps or tools cannot be answered from a
mapping that no code fills.

## Reason for Change
The latency surface is the shape of a recording path that no longer exists: the display, the persisted summary,
and the field survive, and only the producer is gone. Keeping it means `/stats` and `session_summary` present a
counter that is always empty, and the key-domain wording cannot be settled until the producer question is
answered, so the documentation claim depends on a decision rather than on the current code.

## Implementation Intent
Record the producer decision first. If latency samples are meant to be recorded, name the step that records them
and implement the write through the existing session state; the display must then read the mapping instead of one
hardcoded key, and the key domain must be stated once. If nothing is meant to record samples, remove the display
block, the `StatsViewModel.latency` field, and the persisted latency summary, and update the documentation
statements that present latency as a reported counter. Do not add a new timing mechanism.

## Target Files or Areas
- `scripts/agent/context.py` (`:286-287` the mapping, `:307` the reset)
- `scripts/agent/commands/models.py` (`:12-16` `LatencySnapshot`, `:39` the view-model field)
- `scripts/agent/commands/cmd_config_stats.py` (`:98` the build, `:148-158` the display block)
- `scripts/agent/session_persister.py` (`:103`, `:126-131`, `:207-208`, `:425`)
- `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md:155,162`,
  `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:122`
- `tests/agent/test_repl.py:692`, `tests/agent/commands/test_agent_cmd_config.py:46`,
  `tests/agent/commands/test_cmd_config_char.py:63`

## Required Changes
- Record whether a step records latency samples.
- In the removal case: remove the display block, the view-model field, and the persisted summary, and update the
  documentation lines that state latency is reported.
- In the producer case: implement the write at the named step, make the display read the mapping, and state one
  key domain in the code and the documentation.
- Add a test for whichever shape is chosen: a test that the display prints nothing when no producer exists, or a
  test that a recorded sample reaches the display.
- Re-run the reference-table gate so the generated row stays consistent with the docstring.

## Constraints
- The `[usage]` and the other `/stats` rows must not change; only the latency block is in scope.
- `session_summary`'s persisted field set is defined by the builder in code, as the monitoring documentation
  states, so the removal must change the builder, not the documentation's list.
- `ADR-019` governs `scripts/agent/commands/models.py` as a recorded candidate, gated on per-candidate owner
  approval; this issue must not execute the merge, and the field decision must not assume it.
- `skills/DESIGN.md` import-layer contract must stay at 10 kept contracts, 0 broken.
- Documentation must state current behavior only; do not add a historical note about a retired recording path.

## Acceptance Criteria
- Either a test shows a recorded sample reaching the display, or the latency block, the view-model field, and the
  persisted summary no longer exist and no documentation presents latency as a reported counter.
- The key domain is stated once, in the code and in the documentation, and matches what a producer writes.
- `uv run pytest tests/agent/commands/ tests/agent/test_repl.py`, `tools/check_docs_consistency.py`,
  `tools/generate_reference_table.py --check`, and `uv run lint-imports` pass.

## Testing Expectations
- Add the latency-display test that the suite currently lacks; a missing assertion here is what let the section
  present an empty counter as a report.
- Update the fixtures that set the mapping only if the field is removed.
- Documentation consistency check for the commands and observability domains.

## Documentation Impact
`docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md:155,162` and
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:122` must state what `/stats` reports after
the decision. Keep both at behavior level: what the operator sees, and whether latency is part of the persisted
summary. Do not restate the field set.

## Out of Scope
- The `/stats` help text and handler docstring claims, tracked in a separate issue of this batch.
- The `debug_mode` field, tracked in a separate issue.
- Executing the merge of `scripts/agent/commands/models.py` into `scripts/agent/commands/cmd_config_stats.py`.
- Tool-call latency measurement and the tool runner's elapsed-time event, which writes diagnostics rather than
  this mapping.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and the
  approval gate.
- `issues/20261220-115801_cmdrev007_commands-models-merge-candidate.md`, which records the scan this issue cites.

## Unresolved Questions
- Whether a step is meant to record latency samples at all. No producer exists, so the key domain cannot be
  decided from the code. (Needs confirmation; it decides removal versus implementation)
- Whether `tool_name` or `step name` is the intended key domain, since the code comments state both. (Needs
  confirmation)

## AI Implementation Instruction
Do not remove the latency block before the producer decision is recorded. Do not add a timing mechanism or a new
state field. Change only the mapping's consumers, the display block, the persisted summary, and the documentation
statements that present latency as reported. Add the display test before the decision lands so the empty form is
locked, and run the commands tests, the repl test, the documentation gates, and `uv run lint-imports`.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-115805
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/commands/models.py`,
  `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/session_persister.py`,
  `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md`,
  `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`, `tests/agent/test_repl.py`,
  `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`

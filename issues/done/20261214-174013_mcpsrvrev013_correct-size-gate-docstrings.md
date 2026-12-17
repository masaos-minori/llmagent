# Correct the four docstrings that still state a 24576 B module-size limit

## Priority
Low

## Summary
Four module docstrings in the MCP-server startup path describe the `scripts/` module-size gate as 24576 B. The gate has been 32768 B since 2026-12-03. One of the four makes a claim that is false against today's measurement: `dedup_gate.py:7` says the dispatcher and the gate module "both stay under the 24576 B size gate", while `mcp_servers/dispatch.py` is 28750 B. Fix the four sentences so they state the current limit or cite the checker instead of a number.

## Background
The current limit and its history:
- `tools/check_module_size.py:5` - "A file larger than the limit (default 32768 B) is a violation"; `:43` `DEFAULT_LIMIT = 32768`. The tool measures only `scripts/` (`collect_sizes()` walks `scripts_dir`, default `scripts/`), and `tools/` is checked with the same default limit through `--scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (`rules/tool-gates.md:22`).
- `rules/tool-gates.md:21` - "Exits 1 past the 32768 B size gate for `scripts/`".
- `rules/toolchain-extras.md:9` - "scripts/ module byte-size gate (32768 B, baseline-gated, also pre-commit + CI)".
- The raise is a recorded commit: `8488752c6` (2026-12-03) `chore(tools): raise module and docs size limits`, which changed `DEFAULT_LIMIT` from 24576 to 32768 and shrank both baselines (`tools/check_module_size_baseline.txt` -2 lines, `tools/check_module_size_tools_baseline.txt` -5 lines). The earlier raise to 24576 is `9e12a9b2c` `chore(tools): raise module size gate limit to 24576 bytes`.

The four stale docstrings (`rg -n "24576" scripts tools -g '!__pycache__'`):

1. `scripts/mcp_servers/dedup_gate.py:4-7` - present tense, and false:
   > "Split from mcp_servers.dispatch under plan plans/20261123-130937_mcpai001_atomic-dedup-state-machine.md (REQ-008): ... live here so the dispatcher and this module both stay under the 24576 B size gate."
2. `scripts/shared/mcp_dedup_rows.py:4-6` - split narrative with a parenthetical that reads as the current limit:
   > "Split from shared/mcp_dedup.py by the scripts/ module size gate (24576 B); re-exported through the shared.mcp_dedup facade."
3. `scripts/shared/mcp_dedup_claim.py:6-8` - same shape:
   > "Split from `shared/mcp_dedup_ledger.py` by the scripts/ module size gate (24576 B); `shared.mcp_dedup_ledger.DedupLedger` inherits this class ..."
4. `scripts/mcp_servers/mdq/mdq_models_audit.py:8-11` - past tense with a date and a measurement, so the sentence is a correct history statement that names an obsolete value:
   > "Split out of mcp_servers.mdq.mdq_models on 2026-11-29: that module passed the 24576 B size gate at the plan's evidence revision (12071 B) and exceeded it once this plan's field constraints and property descriptions were added ..."

Measured sizes today (`uv run python tools/check_module_size.py --top 5`):
- `mcp_servers/dispatch.py`: 28750 B - over the 24576 B value `dedup_gate.py:7` claims it stays under, and under the real 32768 B limit with 4018 B of headroom.
- `mcp_servers/dedup_gate.py`: 17478 B; `scripts/shared/mcp_dedup_rows.py`: 12570 B; `scripts/shared/mcp_dedup_claim.py`: 11191 B; `scripts/mcp_servers/mdq/mdq_models_audit.py`: 5018 B.
- Gate verdict today: `ALL OK - every scripts/ module is at most 32768 B.` The largest modules are `shared/mcp_health_contract.py` 31720, `mcp_servers/shell/shell_service_static_helpers.py` 30033, `rag/ingestion/chunk_splitter.py` 29704, `db/maintenance.py` 29581, `mcp_servers/dispatch.py` 28750.

Occurrences this issue does not change (same stale number, different domain, recorded so the next reviewer does not re-derive it): `tools/_adr_decision_identifier_rules.py:5`, `tools/_adr_matrix_core.py:5`, `tools/_known_deviation_identifiers.py:6`, and their descriptions in `tools/TOOL_DESCRIPTIONS.md:268-269`. `tools/check_docs_structure.py:36-40` is a deliberate history comment about the *docs* gate ("Raised to 32768 (2026-11-18) and then to 65536 (2026-12-03) by the owner") and is correct as written.
(Explicit in code, Confidence: High; the sizes and the commit are reproducible from the commands above.)

## Problem
`dedup_gate.py:7` is the one sentence that is not merely stale but checkably wrong: it asserts a bound that the file it names already exceeds. A maintainer who reads it before extending the dispatcher will plan against 24576 B and find `dispatch.py` already 4018 B past that number - the module has 4018 B of headroom against the real limit, not the negative headroom the docstring implies. Since `dispatch.py` is the largest MCP-server module and the busiest merge target in this package, a false ceiling on it is a planning error, not a cosmetic one.

The two `shared/` sentences are the other failure mode: "Split from X by the scripts/ module size gate (24576 B)" is a past-tense split record whose parenthetical is indistinguishable from a current limit declaration. A reader deciding whether to merge `mcp_dedup_rows.py` (12570 B) back into `shared/mcp_dedup.py` will compute against the wrong ceiling and conclude the merge is impossible when the real limit is 14198 B higher than stated. That matters right now because this batch is exactly a merge/no-merge review of small modules.

`mdq_models_audit.py:9` is a history record with a date and a measurement and is the model the other three should follow, but it still leaves the reader with an unqualified "24576 B size gate" phrase.

The common cause is that commit `8488752c6` updated the tool, `rules/tool-gates.md`, `rules/toolchain-extras.md`, and the two baselines, but no `scripts/` docstring. `check_module_size.py` measures bytes; it cannot detect a docstring that names a number, so nothing in the gate set catches this class of drift.

## Reason for Change
The repository's gate documentation is the authority for this value (`rules/tool-gates.md:21`, `rules/toolchain-extras.md:9`), and a docstring that contradicts it is the same "documented value disagrees with code" defect this batch files elsewhere (the truncation limit in `issues/20261214-174002_mcpsrvrev002_resolve-response-truncation.md`, the router HTTP claim in `issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md`). This item is the cheapest in the batch: four sentences, no code, no test change, and it removes a false claim about the single largest module in `mcp_servers`.

The fix pattern also has to be chosen deliberately, because "state the current number" re-creates the same staleness the next time the limit changes. The safer wording cites the checker (`tools/check_module_size.py`, `DEFAULT_LIMIT`) and, where a historical split is being recorded, keeps the date and the measured size at that time, as `mdq_models_audit.py:8-11` does.

## Implementation Intent
- `scripts/mcp_servers/dedup_gate.py:7`: drop the number and describe the real intent, e.g. "live here so the dispatcher stays within the `scripts/` module-size gate (`tools/check_module_size.py`)". Do not write 32768 here while `dispatch.py` is 28750 B, because the sentence's purpose is to explain the split, not to declare headroom.
- `scripts/shared/mcp_dedup_rows.py:5` and `scripts/shared/mcp_dedup_claim.py:7`: keep the split record, replace "(24576 B)" with a checker reference, e.g. "Split from `shared/mcp_dedup.py` under the `scripts/` module-size gate (`tools/check_module_size.py`)".
- `scripts/mcp_servers/mdq/mdq_models_audit.py:8-11`: keep the date and the 12071 B measurement, and qualify the limit as the value at that time, e.g. "the then-current 24576 B size gate (the limit is now set by `tools/check_module_size.py::DEFAULT_LIMIT`)".
- Do not change any module's code, and do not split or merge any module as part of this issue.

## Target Files or Areas
- `scripts/mcp_servers/dedup_gate.py` (`:4-7`)
- `scripts/shared/mcp_dedup_rows.py` (`:1-7`)
- `scripts/shared/mcp_dedup_claim.py` (`:1-12`)
- `scripts/mcp_servers/mdq/mdq_models_audit.py` (`:8-11`)

## Required Changes
- `rg -n "24576" scripts -g '!__pycache__'` reports no match.
- Each of the four docstrings either cites `tools/check_module_size.py` / `DEFAULT_LIMIT` or explicitly marks its number as the historical value with its date.
- No statement asserts a numeric bound that a measured module size contradicts.

## Constraints
- Docstring-only change: no import, no signature, no behavior change. `dedup_gate.py`'s import-direction sentence in the same paragraph (`:7-10`, "imports only shared/ and the standard library and never imports mcp_servers.dispatch") must stay truthful and unchanged in meaning, because `issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md` depends on that claim as a constraint.
- `mdq_models_audit.py:8-11` must keep the 2026-11-29 date and the 12071 B measurement: they are the evidence for why the split happened, and the plan reference (`Plan row 01`, `rules/tool-gates.md` `check_module_size.py` row) must stay resolvable.
- Module sizes change only by the edited text length; the gate reports "a baselined file that shrank" as a baseline-tightening hint (`tools/check_module_size.py:14-16`), and none of these four modules is baselined today (`tools/check_module_size_baseline.txt` is 0 bytes), so no baseline line changes.
- Do not add a number to the sentences that today have one only as history. Writing "32768 B" into four more docstrings reproduces the drift this issue is fixing.
- The `tools/` occurrences are intentionally not touched here: `tools/TOOL_DESCRIPTIONS.md:268-269` are the registered descriptions of `_adr_decision_identifier_rules.py` and `_adr_matrix_core.py`, so editing them requires the `tools/`-to-`TOOL_DESCRIPTIONS.md` drift gate in `rules/tool-gates.md` to be re-run, and that is a tools-domain change outside this batch.

## Acceptance Criteria
- `rg -n "24576" scripts -g '!__pycache__'` reports no match.
- `rg -n "check_module_size" scripts/mcp_servers/dedup_gate.py scripts/shared/mcp_dedup_rows.py scripts/shared/mcp_dedup_claim.py scripts/mcp_servers/mdq/mdq_models_audit.py` reports one reference per file.
- `uv run python tools/check_module_size.py` still reports ALL OK, and `uv run python tools/check_docstrings.py` reports no new failure (all four docstrings keep their summary line and separator form; `dedup_gate.py`, `mcp_dedup_rows.py`, `mcp_dedup_claim.py`, `mdq_models_audit.py` are not listed in `tools/check_docstrings_baseline.txt`).

## Testing Expectations
- `uv run python tools/check_docstrings.py` and `uv run python tools/check_module_size.py` (the two gates this change can affect).
- `uv run pytest tests/mcp_servers -k "dedup"` and `uv run pytest tests/shared -k "dedup"` to confirm no test asserts docstring text (none does today: `rg -n "24576" tests` returns no match), then `uv run pytest tests/mcp_servers tests/shared`.
- Static gates: `uv run ruff check scripts`, `uv run mypy scripts`. No new test is needed.

## Documentation Impact
None expected: no document under `docs/` states the `scripts/` module-size limit as 24576 (`rg -n "24576" docs` returns no match), and `rules/tool-gates.md:21` and `rules/toolchain-extras.md:9` already carry the correct value, so they are the reference the new docstring wording points at. `rules/` is not `docs/`, and `docs/` gates (`check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`) apply only if a document is actually edited (`rules/tool-gates.md`). Run `uv run python tools/run_validation_gates.py` before finishing, because this change edits four `scripts/` files and the gate selector decides whether any doc checker applies.

## Out of Scope
- The `tools/` occurrences and their `tools/TOOL_DESCRIPTIONS.md:268-269` descriptions (a tools-domain documentation change with its own drift gate).
- `tools/check_docs_structure.py:36-40`, which is a correct history comment about the docs gate.
- Splitting or merging any module to gain headroom (`dispatch.py` at 28750 B, `shared/mcp_health_contract.py` at 32720 B). Splits are decided with `split_module_nodes.py measure` per `rules/tool-gates.md:21`, not by a docstring edit.
- Raising or lowering `DEFAULT_LIMIT`, which is an owner decision already exercised in `8488752c6`.
- Adding a checker that greps docstrings for gate numbers (a new gate is a larger governance decision).

## Dependencies
- Independent of other `mcpsrvrev` items. It touches `dedup_gate.py`, which `mcpsrvrev004` also edits (`:30` `ToolArgs`); keep them in separate commits so a docstring edit never obscures an import change in review.
- It touches `mdq_models_audit.py`, which `mcpsrvrev014` also reviews (its doc_id rule copies); land the prose fix first so the later edit does not have to restate it.

## Unresolved Questions
- Needs confirmation: whether the repository wants gate numbers written into docstrings at all, or wants them to reference `tools/check_module_size.py` only. The two competing patterns both exist today (`mdq_models_audit.py` cites the number plus a measurement; `rag_pipeline/rag_pipeline_health_probe.py:10-11` says "stays under the module-size gate" with no number) (`不明` preferred pattern; this issue recommends the number-free form for new text).
- Needs confirmation: whether `tools/check_module_size.py` should report the limit in its output so a docstring claim can be compared against a printed value (`不明` whether tool output changes are wanted).
- Needs confirmation: whether the `tools/` docstrings and `tools/TOOL_DESCRIPTIONS.md` rows should be fixed in the same commit as this one to keep one value change atomic, accepting the extra `TOOL_DESCRIPTIONS.md` drift gate run (`不明` preferred commit scope).

## AI Implementation Instruction
Edit only the four docstring sentences listed above, prefer a reference to `tools/check_module_size.py` over a new number, and keep the historical date and measurement in `mdq_models_audit.py`. Verify with `rg`, `check_docstrings.py`, and `check_module_size.py`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174013
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/mcp_servers/mdq/mdq_models_audit.py`, `tools/check_module_size.py`, `rules/tool-gates.md`

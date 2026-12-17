# mcpsrvrev013 Correct the Four Size-Gate Docstrings

## Goal
- Rewrite the four stale `24576 B` size-gate sentences in `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, and `scripts/mcp_servers/mdq/mdq_models_audit.py` so every docstring cites `tools/check_module_size.py` instead of a hard-coded limit number, and `scripts/mcp_servers/dedup_gate.py` stops asserting a byte bound (`24576 B`) that `mcp_servers/dispatch.py` (28750 B frozen, 29384 B at revalidation HEAD `2e05acd4e`) already exceeds — docstring-only, no code change, no test change.

## Priority
Low

## Scope
- **In-Scope**: four docstring sentence rewrites (exact target wording in Implementation Intent): (1) `scripts/mcp_servers/dedup_gate.py:6-7` — replace "so the dispatcher and this module both stay under the 24576 B size gate" with "so the dispatcher stays within the `scripts/` module-size gate (`tools/check_module_size.py`)", leaving the same sentence's import-direction claim (`:7-10`, "The module imports only shared/ and the standard library and never imports mcp_servers.dispatch") byte-identical in meaning and position; (2) `scripts/shared/mcp_dedup_rows.py:5` — replace "by the scripts/ module size gate (24576 B)" with "under the `scripts/` module-size gate (`tools/check_module_size.py`)"; (3) `scripts/shared/mcp_dedup_claim.py:6-7` — same parenthetical swap on the `shared/mcp_dedup_ledger.py` split record; (4) `scripts/mcp_servers/mdq/mdq_models_audit.py:8-9` — replace "passed the 24576 B size gate at the plan's evidence revision (12071 B)" with "passed the size gate then enforced by `tools/check_module_size.py` at the plan's evidence revision (12071 B)", keeping the 2026-11-29 date, the 12071 B measurement, and the `:11` sentence ("(Plan row 01, `rules/tool-gates.md` `check_module_size.py` row)") byte-identical.
- **Out-of-Scope**: all `tools/` occurrences of the number — `tools/_adr_decision_identifier_rules.py:5`, `tools/_adr_matrix_core.py:5`, `tools/_known_deviation_identifiers.py:6` and their `tools/TOOL_DESCRIPTIONS.md:271-272` descriptions (tools-domain change with its own drift gate; Issue cites `:268-269`, anchor corrected in Background); `tools/check_docs_structure.py:36-40` (correct docs-gate history comment); `tests/tools/test_run_validation_gates.py:1401` (`test_run_validation_gates_stays_under_the_tools_size_gate` asserts `run_validation_gates.py` `st_size <= 24576` — a tools-domain size pin, not a docstring-text assertion; recorded as a correction, out of scope); any module split or merge (`dispatch.py` 28750 B frozen / 29384 B revalidated, `shared/mcp_health_contract.py` 31720 B); raising or lowering `DEFAULT_LIMIT`; adding a docstring-number checker; any code, import, signature, or behavior change in the four modules.
- **Dependencies**: `mcpsrvrev004` (landed in batch commit `f6b52ff6c`) targeted `scripts/mcp_servers/dedup_gate.py` — it deleted the `ToolArgs` alias (frozen `:30`) and the orphaned `Any` import name (`:23`), strictly below this Plan's `:6-7` docstring sentence; disjoint lines, and the Issue's Dependencies bullet required separate commits ("a docstring edit never obscures an import change in review"). 004's frozen Dependencies bullet ("no other `mcpsrvrev` item edits `dedup_gate.py`") predates this Plan; the Step 8b note appends there. `mcpsrvrev014` (not yet frozen) reviews `mdq_models_audit.py` doc_id rule copies; the Issue's ordering ("land the prose fix first so the later edit does not have to restate it") is satisfied by memo1 order 013 -> 014 — forward exclusion recorded in Assumptions. `mcpsrvrev002` lists `scripts/shared/mcp_dedup_rows.py` in its Reference Files table as "must not repurpose" (stored-result cap / `truncated` sentinel, Constraint bullet 5): this Plan edits only that file's module docstring wording and never touches the sentinel or its semantics — no contradiction.

## Background
- All Issue claims verified at HEAD `377f13fd7`, with four corrections; revalidated at HEAD `2e05acd4e` (post-001..012): the four `scripts/` docstring occurrences and the five `tools/` occurrences are unchanged, `mcp_dedup_rows.py` (12570 B) and `mcp_dedup_claim.py` (11191 B) and `mdq_models_audit.py` (5018 B) are byte-unchanged since the freeze, `dedup_gate.py` is 17446 B (its `:25` line is now the `RetryPermission` alias after 004's deletions), `dispatch.py` grew 28750 -> 29384 B (Plan 010's accessor), the mdq `check_module_size.py` row reference moved `:11` -> `:12`, and `tests/mcp_servers -k "dedup"` collects 130 (was 129). The gate: `tools/check_module_size.py:5` ("...limit (default 32768 B) is a violation"), `:43` `DEFAULT_LIMIT = 32768`; `rules/tool-gates.md:21` ("Exits 1 past the 32768 B size gate for `scripts/`") and `rules/toolchain-extras.md:9` ("scripts/ module byte-size gate (32768 B, baseline-gated, also pre-commit + CI)") verified verbatim. History commits verified: `8488752c6` "chore(tools): raise module and docs size limits" (stat shows `tools/check_module_size.py | 4 +-`, `check_module_size_baseline.txt | 2 -`, `check_module_size_tools_baseline.txt | 5 -`) and the earlier `9e12a9b2c` "chore(tools): raise module size gate limit to 24576 bytes".
- The four docstrings verified verbatim at the cited regions: `dedup_gate.py:6-7` reads "...the owner-nonce helper lives here so the dispatcher and this\nmodule both stay under the 24576 B size gate. The module imports only shared/..." (correction 1: the Issue quotes "live here" for "lives here"; otherwise exact); `mcp_dedup_rows.py:5` "...Split from\nshared/mcp_dedup.py by the scripts/ module size gate (24576 B); re-exported..."; `mcp_dedup_claim.py:6-7` "...Split from `shared/mcp_dedup_ledger.py`\nby the scripts/ module size gate (24576 B); `shared.mcp_dedup_ledger.DedupLedger`..."; `mdq_models_audit.py:8-9` "...Split out of mcp_servers.mdq.mdq_models on 2026-11-29: that module passed the\n24576 B size gate at the plan's evidence revision (12071 B) and exceeded it once this...".
- Sizes re-measured at HEAD (`uv run python tools/check_module_size.py --top 5`): gate verdict "ALL OK - every scripts/ module is at most 32768 B."; largest modules `shared/mcp_health_contract.py` 31720, `mcp_servers/shell/shell_service_static_helpers.py` 30033, `rag/ingestion/chunk_splitter.py` 29708, `db/maintenance.py` 29581, `mcp_servers/dispatch.py` 28750. The four target files: `dedup_gate.py` 17478 B (17446 B at revalidation HEAD, after 004's import deletions), `mcp_dedup_rows.py` 12570 B, `mcp_dedup_claim.py` 11191 B, `mdq_models_audit.py` 5018 B — all confirmed by direct `wc -c`. The false claim holds exactly: `dispatch.py` 28750 B (29384 B at revalidation HEAD) exceeds 24576 by 4174 B (8108 B revalidated) and sits 4018 B (3384 B revalidated) under the real limit (correction 2: the Issue's Background says chunk_splitter 29704 B — measured 29708 at HEAD; its Out-of-Scope bullet says `mcp_health_contract.py` "at 32720 B" — measured 31720, which its own Background list already states correctly; both immaterial to the claims this Plan depends on).
- Sweep re-run: `rg -n "24576" scripts tools -g '!__pycache__'` returns the four `scripts/` lines plus five `tools/` lines (`_adr_decision_identifier_rules.py:5`, `_adr_matrix_core.py:5`, `_known_deviation_identifiers.py:6`, `check_docs_structure.py:36`, `TOOL_DESCRIPTIONS.md:271-272`). Correction 3: the Issue cites `tools/TOOL_DESCRIPTIONS.md:268-269` for the two row descriptions — the rows are at `:271` and `:272` at HEAD. `rg -n "24576" docs` is empty as claimed; `rg -n "24576" tests` is not empty (correction 4): `tests/tools/test_run_validation_gates.py:1401` asserts `run_validation_gates.py` size `<= 24576` — a tools-file size pin that no test asserts against any docstring text, so the Issue's conclusion ("no test asserts docstring text", bullet 1 of Testing Expectations) stands even though the sweep claim is false. The pinned test is recorded here and out of scope.
- No baseline rows: none of the four files appears in `tools/check_docstrings_baseline.txt` or `tools/test_taxonomy_baseline.txt` (verified by `rg`, zero matches); `tools/check_module_size_baseline.txt` is 0 bytes, so the "baselined file that shrank" hint cannot fire for any of them (Issue Constraint bullet 3 verified). `mdq_models_audit.py` already contains a `check_module_size.py` reference at `:11` (`:12` at revalidation HEAD), so the Plan's per-file "one reference" AC (Issue Acceptance bullet 2) is met there by adding a second citation at `:8-9` and keeping that row reference byte-identical.
- Dependency anchors verified: `dedup_gate.py:30` was `ToolArgs = dict[str, Any]` (004's deletion target, `:23` typing import) — strictly below this Plan's `:6-7` edit; 004 has since landed (alias gone, `from typing import Literal, cast, get_args` at `:23`), shifting the docstring region's post-edit file state by one line. `rag_pipeline/rag_pipeline_health_probe.py:10-11` verified as the Issue describes: "...the server\nmodule stays under the module-size gate." — the existing number-free wording pattern this Plan follows.

## Problem
- `dedup_gate.py:7` asserts "the dispatcher and this module both stay under the 24576 B size gate" while `dispatch.py` measures 28750 B at HEAD — a checkably false bound on the largest, busiest MCP-server module; a maintainer planning headroom against 24576 sees negative headroom where there are 4018 B.
- The two `shared/` split records read as current-limit declarations ("by the scripts/ module size gate (24576 B)"), understating the merge headroom by 8198 B and 14198 B respectively for a merge decision the reader cannot tell is against an obsolete number.
- `mdq_models_audit.py:8-9` is a correct dated history record but names the limit unqualified ("the 24576 B size gate"), so it is indistinguishable from the other three to a reader who does not notice the date.
- Common cause verified: commit `8488752c6` raised the gate and updated the tool, rules, and baselines — but no `scripts/` docstring, and no gate can catch a number in prose.

## Reason for Change
- Same "documented value disagrees with code" defect this batch closes elsewhere (002 truncation limit, 007 router HTTP claim), cheapest in the batch: four sentences, no code, no tests, and it removes a false claim about `dispatch.py`, the largest module in `mcp_servers`.

## Implementation Intent
- Apply the Issue's four-bullet Implementation Intent with one deviation recorded in Unknowns/Assumptions (the Issue's bullet-3 example wording keeps the qualified number "the then-current 24576 B size gate", which contradicts the same Issue's Required Changes bullet 1 / Acceptance bullet 1 "`rg -n \"24576\" scripts` reports no match"; the Plan resolves in favor of the number-free form the Issue itself recommends for new text):
  1. `dedup_gate.py:6-7`: "so the dispatcher stays within the `scripts/` module-size gate (`tools/check_module_size.py`)" — no number, per the Issue's stated purpose (explain the split, not declare headroom).
  2. `mcp_dedup_rows.py:5` and `mcp_dedup_claim.py:6-7`: keep the split-record sentence shape; replace "(24576 B)" with "(`tools/check_module_size.py`)" — the Issue's suggested "under the `scripts/` module-size gate (`tools/check_module_size.py`)" form.
  3. `mdq_models_audit.py:8-9`: keep the 2026-11-29 date and the 12071 B measurement; render the historical limit as "the size gate then enforced by `tools/check_module_size.py`" (no number), keeping `:10-11` byte-identical.
  4. No module code changes; no split or merge performed.

## Requirements
- `REQ-001`: `dedup_gate.py`'s docstring no longer states a numeric bound for `dispatch.py` and cites `tools/check_module_size.py`; the import-direction sentence (`:7-10`) keeps its meaning and its position byte-identical, because Frozen Plan `mcpsrvrev004` depends on that claim as a constraint (Issue Constraints bullet 1).
- `REQ-002`: `mcp_dedup_rows.py` and `mcp_dedup_claim.py` keep their split narratives and re-export/inheritance sentences intact, with the "(24576 B)" parenthetical replaced by the checker citation (Issue Implementation Intent bullet 2).
- `REQ-003`: `mdq_models_audit.py` keeps the 2026-11-29 date, the 12071 B measurement, and the `:11` (`:12` at revalidation) "Plan row 01, `rules/tool-gates.md` `check_module_size.py` row" reference resolvable, and its historical limit no longer states a bare number (Issue Constraints bullet 2).
- `REQ-004`: `rg -n "24576" scripts -g '!__pycache__'` reports no match, and no `scripts/` docstring asserts a numeric bound that a measured module size contradicts (Issue Required Changes bullets 1, 3).
- `REQ-005`: docstring-only change: no import, signature, behavior, or code change anywhere; module sizes change only by edited text length and every target stays far under the limit; `tools/check_module_size.py` reports ALL OK, `tools/check_docstrings.py` reports no new failure, and both size baselines and the docstrings baseline show zero diff (Issue Constraints bullets 3, 4; Acceptance bullet 3).
- `REQ-006`: no test added, removed, or changed; the Issue's listed runs (`pytest tests/mcp_servers -k "dedup"`, `pytest tests/shared -k "dedup"`, `pytest tests/mcp_servers tests/shared`) pass unchanged (Issue Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/dedup_gate.py` | Modify docstring `:6-7` only: number-free gate sentence citing `tools/check_module_size.py`; `:7-10` import-direction sentence preserved | `:7` asserts a bound `dispatch.py` (29384 B at revalidation) already exceeds | REQ-001, REQ-004, REQ-005 | `:6-7` verified verbatim at `2e05acd4e` (file 17446 B); `dispatch.py` 29384 B measured; 004's `:23`/`:30` edits already landed strictly below | `tests/mcp_servers -k "dedup"` (130) | Verified |
| `scripts/shared/mcp_dedup_rows.py` | Modify docstring `:5` only: "(24576 B)" -> checker citation | Stale parenthetical reads as a current limit | REQ-002, REQ-004, REQ-005 | `:5` verified verbatim at `2e05acd4e`; file 12570 B (byte-unchanged since freeze) | `tests/shared -k "dedup"` (171) | Verified |
| `scripts/shared/mcp_dedup_claim.py` | Modify docstring `:6-7` only: same parenthetical swap | Same stale parenthetical | REQ-002, REQ-004, REQ-005 | `:6-7` verified verbatim at `2e05acd4e`; file 11191 B (byte-unchanged since freeze) | `tests/shared -k "dedup"` (171) | Verified |
| `scripts/mcp_servers/mdq/mdq_models_audit.py` | Modify docstring `:8-9` only: historical limit phrased without a number, citing the checker; date, 12071 B, `:10-12` kept | Unqualified obsolete number in a dated history record | REQ-003, REQ-004, REQ-005 | `:8-12` verified verbatim at `2e05acd4e`; file 5018 B (byte-unchanged since freeze) | `tests/mcp_servers -k "dedup"` (130) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size.py` | `:5` docstring and `:43` `DEFAULT_LIMIT = 32768` — the citation target; "ALL OK ... at most 32768 B" output is the printed limit | REQ-001 to REQ-005 |
| `rules/tool-gates.md` | `:21` size-gate row — the authority the new wording points at; not edited | REQ-004 |
| `rules/toolchain-extras.md` | `:9` "32768 B, baseline-gated" — verified correct; not edited | REQ-004 |
| `scripts/mcp_servers/dispatch.py` | 28750 B frozen / 29384 B at revalidation — the measurement proving `dedup_gate.py:7` false; must stay untouched | REQ-001, REQ-005 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | `:10-11` number-free pattern this Plan follows | REQ-002 |
| `tools/check_module_size_baseline.txt` | 0 bytes — must stay 0 bytes (no shrink hint) | REQ-005 |
| `tools/check_docstrings_baseline.txt` | None of the four files is listed (verified) — diff must stay empty | REQ-005 |
| `tests/tools/test_run_validation_gates.py` | `:1401` tools-file size pin at 24576 — recorded sweep correction, out of scope | Out-of-Scope |
| `tools/TOOL_DESCRIPTIONS.md` | `:271-272` tools-domain rows — recorded anchor correction, out of scope | Out-of-Scope |
| `plans/done/20261217-073955_mcpsrvrev004_single-toolargs-alias.md` | Landed Plan that edited `dedup_gate.py` (`:23`/`:30`); separate commits, disjoint lines | Dependencies |

## Acceptance Criteria
- AC-1 (REQ-004): `rg -n "24576" scripts -g '!__pycache__'` reports no match; `rg -n "24576" tools` still reports the recorded `tools/` occurrences — six grep lines across the five recorded spots (untouched).
- AC-2 (REQ-001 to REQ-003): `rg -n "check_module_size" scripts/mcp_servers/dedup_gate.py scripts/shared/mcp_dedup_rows.py scripts/shared/mcp_dedup_claim.py scripts/mcp_servers/mdq/mdq_models_audit.py` reports at least one reference per file (Issue AC wording "one"; `mdq_models_audit.py` legitimately shows two — the new `:8-9` citation plus the preserved `:11` row reference), and `mdq_models_audit.py` still contains "2026-11-29" and "12071 B".
- AC-3 (REQ-005): `uv run python tools/check_module_size.py` ALL OK; `uv run python tools/check_docstrings.py` no new failure; `git diff` shows only the four docstring regions; `git diff --stat tools/ docs/ tests/` empty.
- AC-4 (REQ-005, REQ-006): `uv run ruff check scripts` and `uv run mypy scripts` clean; `uv run pytest tests/mcp_servers -k "dedup" -q` and `uv run pytest tests/shared -k "dedup" -q` pass with the revalidated collects (130, 171); `uv run pytest tests/mcp_servers tests/shared` green.

## Tests
- No test added, removed, or rewritten (docstring-only change; the Issue's Testing Expectations confirm no test asserts docstring text — verified for the four files; the one `tests/` sweep match is a tools-file size pin, out of scope).
- Run order: `uv run pytest tests/mcp_servers -k "dedup"` (129 collected at the frozen HEAD, 130 at revalidation HEAD `2e05acd4e`), `uv run pytest tests/shared -k "dedup"` (171), then `uv run pytest tests/mcp_servers tests/shared` (execution-time totals re-derived from the batch's recorded counts: 002 removes 12 collected in `tests/mcp_servers`, 010 and 012 add 1 each), then static gates `uv run ruff check scripts`, `uv run mypy scripts`, `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py`.

## Documentation Impact
None. `rg -n "24576" docs` is empty at HEAD (verified); `rules/tool-gates.md:21` and `rules/toolchain-extras.md:9` already carry the correct value and are the citation targets, not edit targets. `rules/` is not `docs/`, so no docs gates apply. Run `uv run python tools/run_validation_gates.py` before finishing because four `scripts/` files are edited (the Issue's own instruction).

## Assumptions
- The Issue's three Needs-confirmation items proceeded with the recommended option, recorded for override: (1) gate numbers in docstrings vs checker references: proceed with checker references and no bare numbers — the Issue explicitly recommends "the number-free form for new text", the repo already carries that pattern (`rag_pipeline_health_probe.py:10-11`, verified), and `mdq_models_audit.py` keeps its evidence (date + measurement) without the number. (2) printing the limit in `check_module_size.py` output: no change needed — verified the tool already prints it ("ALL OK - every scripts/ module is at most 32768 B."), so the comparison value exists today; a tool-output change would be a tools-domain change out of this Plan's scope. (3) commit scope for the `tools/` occurrences: proceed with the Issue's scope — `scripts/`-only commit; the `tools/` fix is a separate tools-domain change with its own `TOOL_DESCRIPTIONS.md` drift-gate run (Issue Out-of-Scope bullet 1).
- Internal contradiction in the Issue, resolved in favor of Required Changes bullet 1 / Acceptance bullet 1: Implementation Intent bullet 3's example wording keeps "the then-current 24576 B size gate", which a literal `rg -n "24576" scripts` AC would reject. The Plan's `mdq_models_audit.py` wording keeps every element the Constraints require (date, 12071 B, resolvable plan/gate-row reference) while satisfying the no-match grep; recorded as UNK-01.
- Step 8b overlap judgment: `scripts/mcp_servers/dedup_gate.py` is also targeted by Frozen Plan `mcpsrvrev004` (`:23` typing import, `:30` alias deletion) — strictly below this Plan's `:6-7` docstring sentence; no design contradiction (004 changes code, 013 changes prose), separate commits per the Issue's Dependencies bullet. `scripts/shared/mcp_dedup_rows.py` appears in Frozen Plan `mcpsrvrev002` only as a Reference-files "must not repurpose" row (stored-result cap / `truncated` sentinel), never as a target; this Plan touches only module docstring wording there — no contradiction. `mdq_models_audit.py` is a forward exclusion for `mcpsrvrev014` (not yet frozen; reviews its doc_id rule copies): 013 lands first (memo1 order), per the Issue's "land the prose fix first". The post-freeze scan result is recorded in Design. Later judgment (2026-12-17, after `mcpsrvrev014` froze): `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md` targets only the five mdq index modules and two mdq test modules — its verified final scope does not include `mdq_models_audit.py` (its Issue's Dependencies bullet records the same), so this Plan's forward exclusion closes with zero overlap; 013 still lands first (memo1 order), separate commits, and 014's post-freeze scan reported no overlap with any Frozen Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | The Issue contradicts itself on `mdq_models_audit.py`: Implementation Intent bullet 3's example keeps a qualified "24576 B", Required Changes/AC demand `rg -n "24576" scripts` empty | No maintainer statement which wins | Proceed number-free (date + 12071 B kept, checker cited) — the only wording that satisfies both the Constraints and the grep ACs; an owner who wants the qualified number kept back can relax AC-1 to "qualified matches only" | False |
| UNK-02 | Whether `check_module_size.py` should print the limit so docstring claims can be compared (Issue Question 2) | No maintainer statement on tool-output changes | Verified moot for this Plan: the checker already prints "at most 32768 B" in its ALL OK line; any change beyond that is a tools-domain decision | False |
| UNK-03 | Whether the `tools/` docstrings and `TOOL_DESCRIPTIONS.md:271-272` rows should be fixed in the same commit (Issue Question 3) | No maintainer statement on commit scope | Proceed with the Issue's scope (scripts-only commit; tools fix is a separate change with its drift gate), per Assumptions (3) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/dedup_gate.py` | Modify | tool-computed | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_rows.py` | Modify | tool-computed | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_claim.py` | Modify | tool-computed | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_models_audit.py` | Modify | tool-computed | 1 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A** (small task): four docstring sentence rewrites, no code change, no test change, four files fully disjoint from every other live change except the verified disjoint `dedup_gate.py` cohabitation with 004.

Key design decisions:
1. **Cite the checker, print no new number** (Issue Reason for Change bullet 2): writing "32768 B" into four docstrings reproduces the exact drift being fixed; every replacement names `tools/check_module_size.py` (whose ALL OK line already prints the live limit — UNK-02 verified moot).
2. **`dedup_gate.py` states intent, not headroom**: the sentence's job is to explain why the names live in the split module; the Issue bans writing any number there while `dispatch.py` is 28750 B.
3. **History evidence stays, the obsolete number goes**: `mdq_models_audit.py` keeps its date and 12071 B measurement (the Constraint's "evidence for why the split happened") but phrases the historical limit as "then enforced by `tools/check_module_size.py`" — the resolution of the Issue's internal contradiction (UNK-01) that satisfies the literal `rg` AC.
4. **Number-free wording matches an existing house pattern**: `rag_pipeline_health_probe.py:10-11` already says "stays under the module-size gate" with no number (verified) — the new sentences follow it rather than inventing a fifth style.

Historical analysis: the four sentences all date from split events under the 24576-era gate (`mcpai001` REQ-008 split for `dedup_gate.py`; the `mcp_dedup`/`mcp_dedup_ledger` splits; the 2026-11-29 `mdq_models` split). Commit `8488752c6` (verified message and stat) raised the gate and updated every rules/baseline artifact the governance flow knew about — prose inside `scripts/` docstrings is invisible to the gate set (`check_module_size.py` measures bytes), which is exactly the drift channel this Issue records; adding a docstring-number checker is explicitly out of scope (a new gate is a governance decision).

Validation quality analysis: `check_docstrings.py` guards summary/separator form for the edited modules (none is baselined — verified, zero rows), `check_module_size.py` guards the byte effect of the longer citations (all four files have >15 KB headroom; expected growth per file is roughly 16-35 B), and the two `-k dedup` runs (129 + 171) plus `ruff`/`mypy` confirm zero behavioral coupling to docstring text. Mutation risk: none — the only "code" touched is inside string literals that no test reads (verified sweep: the single `tests/` 24576 match pins a `tools/` file's size, not docstring text).

Operational dependency inspection: `deploy/deploy.sh` rsyncs `scripts/`; the change is docstring-only, so no service behavior differs; normal restart applies. No config key, DB, manifest, or contract change; no user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: four docstring rewrites (one commit)**
   - Target rows: `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/mcp_servers/mdq/mdq_models_audit.py`.
   - [ ] Apply the four exact rewrites listed in Scope (lines re-derived by token — the four "24576" sentences are token-unique in `scripts/` — from the execution-time file state; `dedup_gate.py` is read only in its `:1-11` docstring region, already in its post-004 state (`ToolArgs` deleted)). Run `rg -n "24576" scripts -g '!__pycache__'` (empty), `rg -n "check_module_size" <four files>` (citation per file), `rg -n "2026-11-29" scripts/mcp_servers/mdq/mdq_models_audit.py` (kept), `uv run python tools/check_docstrings.py` (no new failure), `uv run python tools/check_module_size.py` (ALL OK), `uv run ruff check scripts`, `uv run mypy scripts`. (REQ-001 to REQ-005)
2. **Phase 2: regression runs and report**
   - [ ] Run `uv run pytest tests/mcp_servers -k "dedup" -q` (130 at the revalidation HEAD), `uv run pytest tests/shared -k "dedup" -q` (171), `uv run pytest tests/mcp_servers tests/shared`, `git diff --stat` (exactly four files, docstring regions only; `tools/ docs/ tests/` diffs empty), then `uv run python tools/run_validation_gates.py`; report counts and the UNK-01/UNK-02/UNK-03 dispositions. (REQ-006)

### Release units
**Unit**: four docstring rewrites | **Phases**: 1 | **Reason**: one documentation-value correction spanning the four sentences that share one obsolete number; keeping them atomic makes `rg -n "24576" scripts` empty in the same commit it becomes empty. Its own commit, separate from 004's `dedup_gate.py` import commit per the Issue's Dependencies bullet.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Number removal | Static | `rg -n "24576" scripts -g '!__pycache__'`; `rg -n "24576" tools` | Empty in `scripts/`; the five `tools/` occurrences unchanged (AC-1) |
| Checker citations | Static | `rg -n "check_module_size" <four target files>` | At least one citation per file (AC-2) |
| History evidence kept | Static | `rg -n "2026-11-29\|12071 B" scripts/mcp_servers/mdq/mdq_models_audit.py` | Both kept (REQ-003) |
| Docstring form | Static | `uv run python tools/check_docstrings.py` | No new failure; none of the four files baselined (AC-3) |
| Size effect | Static | `uv run python tools/check_module_size.py` | ALL OK; all four files far under 32768 B (AC-3) |
| Typing/lint | Static | `uv run ruff check scripts`; `uv run mypy scripts` | Clean (AC-4) |
| Dedup regressions | Unit | `uv run pytest tests/mcp_servers -k "dedup" -q`; `uv run pytest tests/shared -k "dedup" -q` | 130 and 171 pass unchanged at the revalidation HEAD (AC-4) |
| Package suites | Unit | `uv run pytest tests/mcp_servers tests/shared` | Green (REQ-006) |
| Diff scope | Static | `git diff --stat`; `git diff --stat tools/ docs/ tests/` | Exactly four target files; `tools/ docs/ tests/` empty (AC-3) |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a later Plan touching `dedup_gate.py` (`mcpsrvrev004`) shifts docstring line anchors between freeze and execution. **Mitigation**: the four "24576" sentences are token-unique strings in `scripts/`; every anchor is re-derived by token from the execution-time file state, and 004's edits (`:23`, `:30`) never fall inside the docstring.
- **Risk**: a reader treats the new phrasing "the size gate then enforced by `tools/check_module_size.py`" as claiming the current gate enforced the historical split. **Mitigation**: the sentence keeps the 2026-11-29 date adjacent to the claim, exactly the pattern the Issue calls "the model the other three should follow"; AC-2 pins the date's presence.
- **Risk**: longer replacement text pushes a file toward the limit. **Mitigation**: the four files sit at 5018-17478 B with the largest at 46% of the limit; expected growth is tens of bytes, verified against `check_module_size.py` headroom before freeze (`fill_affected_areas` size notes).
- **Risk**: the Issue's internal contradiction (UNK-01) leads an implementer to keep "then-current 24576 B" and fail AC-1. **Mitigation**: the Plan's Scope and Implementation Intent give the exact number-free wording to use; the Issue's example is recorded as overridden, not silently dropped.
- **Residual**: UNK-02/UNK-03 proceed with verified-moot (checker already prints the limit) and Issue-recommended (scripts-only commit) dispositions; the `tools/` docstring occurrences stay stale by decision, recorded here so the next reviewer does not re-derive them.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Four docstring rewrites | Completed | — | 20261217-220643 | REQ-001 to REQ-005 |
| 2 | Regression runs and report | Completed | — | — | REQ-006 regression runs 2026-12-17: rg sweep clean; targeted gates green (mcp dedup 130, shared dedup 171); full suite 20024 passed 10 skipped |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-213211_01_scripts_mcp_servers_dedup_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-213211_02_scripts_shared_mcp_dedup_rows.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-213211_03_scripts_shared_mcp_dedup_claim.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-213211_04_scripts_mcp_servers_mdq_mdq_models_audit.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174013_mcpsrvrev013_correct-size-gate-docstrings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-085003
- **Evidence revision**: 2e05acd4e6826cf8b0d2c4425efd17a07b0ff648
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/mcp_servers/mdq/mdq_models_audit.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 2, Constraints bullet 1 | `scripts/mcp_servers/dedup_gate.py` | 1 | AC-2 | Docstring-form row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 2 | `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py` | 1 | AC-2 | Checker-citations row | Explicit in issue |
| REQ-003 | Issue Implementation Intent bullet 3, Constraints bullet 2 | `scripts/mcp_servers/mdq/mdq_models_audit.py` | 1 | AC-2 | History-evidence row | Explicit in issue (wording deviates per UNK-01) |
| REQ-004 | Issue Required Changes bullets 1, 3 | all four targets | 1 | AC-1 | Number-removal row | Explicit in issue |
| REQ-005 | Issue Constraints bullets 3, 4; Acceptance bullet 3 | all four targets | 1, 2 | AC-3 | Docstring-form + Size-effect + Diff-scope rows | Explicit in issue (baselines re-verified: zero rows for the four files) |
| REQ-006 | Issue Testing Expectations | regression runs | 2 | AC-4 | Dedup-regressions row | Explicit in issue (sweep claim corrected: one `tests/` match exists, out of scope) |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-213211 -->

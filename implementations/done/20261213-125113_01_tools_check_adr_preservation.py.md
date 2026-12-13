## Goal

- Give `tools/check_adr_preservation.py` the justified expectation mode: repeatable
  `--expect-change <prefix>` paired with `--reason`, downgrading a matching
  `Related ADRs` or `Implementation References` item finding to a printed `EXPECTED`
  finding, while every other finding keeps its current severity and the exit-code
  contract stays unchanged (REQ-001 expectation matching, REQ-002 required reason,
  REQ-003 unused expectation fails, REQ-004 protected classes stay protected,
  REQ-005 default behavior unchanged).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan's `### Release units` is
`N/A: no release unit`)

## Assumptions

- The Plan's UNK-01 recommended option is adopted: test-citation findings are not
  eligible; the gate comment at `tools/_validation_gate_defs.py:568-570` names that
  behavior as the reason the check is not auto-selected.
- The Plan's UNK-02 recommended option is adopted: the generic non-ADR rule set
  (`compare_generic`, `--dir docs/24_eventbus`) keeps its current severities.
- The Plan's UNK-03 recommended option is adopted: `--reason` pairs with
  `--expect-change` by order, following the `--name`/`--range` precedent at
  `tools/split_module_nodes.py:412-413`.
- The 20261213 adversarial pass re-confirmed every cited location against the current
  file: the item ERROR loops at 301-307, the `_ERROR_SECTIONS` loop at 316-318, the
  normative-keyword WARNINGs at 326-332, the `(compared set)` pseudo-file block at
  444-454, `main()` body at 412-460, `compare` at 264 and `_compare_text` at 270, the
  file size 18573 B, and the scoped coverage 78% (235 statements, 51 missed, 412-460
  uncovered).
- `tools/TOOL_DESCRIPTIONS.md` is targeted by three Frozen Plans at once; the current
  overlap candidates are `citetool001` and `toolinv001` (the Plan's original candidates
  are archived). The row sets are pairwise-disjoint, so this is a compatible overlap,
  not a conflict (corrected Plan `Assumptions`).

## Design decisions

- `main()` partitions the findings: `EXPECTED` findings are printed by `main()` with
  their reason and a `N expected change(s)` line, and only ERROR and WARNING findings
  go to `tools/_docs_consistency_lib.report_and_exit`, which 18 modules import and
  which stays unmodified (Plan Design, Severity class).
- A module-level frozen dataclass `Expectation` (new) `(item_prefix: str, reason: str)`
  and a helper `parse_expectations` (new) that calls `parser.error` on a count mismatch
  or a blank value: keeping the pairing in a helper makes AC-4 testable without a Git
  repository.
- `compare(name, old, new)` keeps its positional signature and gains a keyword-only
  `expectations: Sequence[Expectation] = ()`; the eligibility and matching logic goes
  into a new small helper `_item_findings` (new) that `_compare_text` calls, so the
  file's maximum complexity does not grow past `_compare_text` D (22) (radon, measured
  20261213).
- Downgrade rule: a finding is eligible only if it came from the `Related ADRs` /
  `Implementation References` loop (301-307); the prefix is compared against the same
  `_norm`-normalized, citation-canonicalized item text the comparison already uses;
  both sides of a changed item must match the same expectation, otherwise the unmatched
  side keeps its ERROR (fail closed, REQ-001).
- An unconsumed expectation is appended as an ERROR on the pseudo-file `(expectations)`
  (new), following the `(compared set)` precedent at 444-454, so a stale expectation
  fails the run instead of lingering (REQ-003).

## Alternatives considered

- Adding a third bucket to `tools/_docs_consistency_lib.report_and_exit`: rejected, a
  blast radius of 18 importing modules for a behavior no other tool needs.
- Embedding the reason in one flag value (`--expect-change <prefix>=<reason>`):
  rejected; the paired-order form follows the repository precedent
  (`tools/split_module_nodes.py`) and the argparse usage error (AC-4) makes a wrong
  pairing loud rather than silent (UNK-03).
- Widening eligibility to test citations or the generic rule set: deferred per the
  Plan's UNK-01/UNK-02 recommended options; widening later is an additive change to
  the eligible-class whitelist.

## Implementation
### Target file
`tools/check_adr_preservation.py`

### Procedure
1. Add the `Expectation` (new) frozen dataclass, the `EXPECTED` severity constant, and
   `parse_expectations` (new) near the module's existing values (REQ-001, REQ-002).
2. Route the two item loops at 301-307 through `_item_findings` (new): prefix-matched
   findings become `EXPECTED`, the unmatched side of a changed item stays ERROR, and no
   other finding class is touched (REQ-001, REQ-004).
3. In `main()` (411-460): add repeatable `--expect-change` and `--reason` arguments,
   call `parse_expectations()` and pass the result through `compare()`; after the
   comparison loop print the `EXPECTED` findings with their reason and the
   `N expected change(s)` line, append one ERROR per unconsumed expectation on
   `(expectations)`, and pass only the ERROR and WARNING findings to `report_and_exit`
   (REQ-002, REQ-003, REQ-005).

### Method
- Eligibility lives where the findings are produced, not where they are printed: only
  findings created by the item loop can be downgraded. Invariant ids or text, test
  citations, `_ERROR_SECTIONS` and `_WARNING_SECTIONS` text, normative-keyword counts,
  citation attributions, `compare_generic` findings, and the `(compared set)` token
  WARNING never match an expectation (REQ-004).
- Expectations are consumed across all compared files: one consumption anywhere marks
  the expectation used.

### Details
- `parse_expectations` (new) calls `parser.error` (exit 2 with the usage message) when
  `len(--expect-change) != len(--reason)`, a prefix is blank, or a reason is blank;
  there is never a silent default reason (REQ-002).
- An unmatched expectation reports an ERROR naming the prefix, e.g.
  `unused expectation: <prefix>` on file `(expectations)`, so the run exits 1
  (REQ-003, AC-2).
- Keep the no-options path byte-for-byte identical: same finding texts, same report
  format, same exit codes (REQ-005).
- Size headroom: the file is 18573 B against the 32768 B `tools/` gate of
  `rules/tool-gates.md:22` with no entry in `tools/check_module_size_tools_baseline.txt`;
  the expected growth stays far below the gate.

## Compatibility considerations

- `compare()`'s positional signature is preserved; its import sites
  (`tests/tools/test_check_adr_preservation.py` lines 5, 180, 206) and the 31 existing
  tests keep working unchanged (REQ-005).
- The `rules/tool-gates.md` row 55 Run cell stays byte-identical so
  `tools/_validation_gate_drift.py` and the pinned invariant in
  `tests/tools/test_run_validation_gates.py` (lines 118-127, empty `patterns`) stay
  green.
- Exit-code contract unchanged: 1 for any ERROR, 2 for argparse usage errors, 0 with a
  clean or fully-`EXPECTED` run.

## Security considerations

- The mode cannot silently wave away content loss: a reason is mandatory (AC-4), every
  `EXPECTED` finding is printed with its reason and counted, an unmatched expectation
  is an ERROR (AC-2), only the two item-finding classes are eligible (AC-5), and both
  sides of a changed item must match (REQ-001).
- `## Approval` stays unexemptable, as `docs/00_governance/governance_01_documentation-policy.md:386`
  requires; options are operator-supplied CLI values and `bandit` stays clean.

## Rollback considerations

- N/A: revert the commit — one commit, no stored data or configuration touched.

## Validation plan

- `uv run ruff format tools/check_adr_preservation.py`; `uv run ruff check
  tools/check_adr_preservation.py --fix` then a clean confirm; `uv run mypy
  tools/check_adr_preservation.py`; `uv run bandit tools/check_adr_preservation.py` —
  exit 0 each (the `routing.md` "Adding a new tool" sequence).
- `radon cc tools/check_adr_preservation.py -s -n C`: no function above `_compare_text`
  D (22).
- AC-7 live smoke in a temporary linked worktree: `git worktree add
  /tmp/opencode/adrpres-smoke 8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb`, then inside it
  `uv run python tools/check_adr_preservation.py --base HEAD^` must report exactly the
  three item ERRORs (ADR-018 `Implementation References` item; ADR-001 and ADR-012
  `Related ADRs` items) and the ADR-012 `## Data Ownership and Persistence` WARNING,
  exit 1; the same run with three `--expect-change` / `--reason` pairs must report those
  three as `EXPECTED`, keep the WARNING, and exit 0; then `git worktree remove
  /tmp/opencode/adrpres-smoke`. Expected before-state recorded at
  `plans/done/20261211-090640_adrstat001_audit-writer-status-drift.md:122`.
- Scoped coverage: `uv run pytest tests/tools/test_check_adr_preservation.py -q
  --cov=tools.check_adr_preservation --cov-report=term` — the new `main()` and helper
  lines are covered; the measured baseline is 78% (235 statements, 51 missed).
- The full suite, diff-cover, and gate runs are executed once at the end of the Plan
  batch (see the Plan's Validation plan rows 7-8).

## Completion criteria

- An `--expect-change`-named reworded `Related ADRs` or `Implementation References`
  item reports `[EXPECTED]` with its reason and exits 0, while an additional unnamed
  item change in the same run still produces its ERROR and exit 1 (AC-1).
- A prefix that matches nothing produces an ERROR naming the prefix and exit 1 (AC-2);
  a pairing or blank-value error exits 2 (AC-4).
- A changed invariant text, `## Approval` line, `## Known Deviations` line, test
  citation, or `## Decision` section keeps its severity even when a prefix names it
  (AC-5).
- With no options, findings, report, and exit codes are byte-for-byte what they are
  today and the 31 existing tests pass unchanged (AC-1/REQ-005 characterization).
- The worktree smoke run matches the recorded before/after states (AC-7); radon max
  stays D (22); ruff, mypy, and bandit exit 0; the file stays under the 32768 B gate.

## Out of Scope

- Which ADR sections and findings are protected is unchanged; no downgrade is allowed
  for `## Approval`, `## Known Deviations`, invariant, decision, normative-keyword,
  citation-attribution, test-citation, or generic (`--dir`) findings.
- `tools/_docs_consistency_lib.py` is not modified; the tests belong to
  `implementations/20261213-125113_02_tests_tools_test_check_adr_preservation.py.md`
  and the two documentation rows to documents 03 and 04 of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261213-161959 | 20261213-163228 | Files: tools/check_adr_preservation.py. Design addition recorded at owner approval (20261213-165700): _matching_expectation prefers an expectation that is not yet used and falls back to a consumed one, because ADR-001 and ADR-012 have identical Related ADRs item text and AC-7 three pairs would otherwise leave one expectation unused and exit 1. Landed: module-level frozen Expectation, EXPECTED severity constant, parse_expectations (parser.error, exit 2 on unequal counts or a blank value), _matching_expectation, _item_findings, unused_expectation_issues on the (expectations) pseudo-file, keyword-only compare(..., expectations=, consumed=) with the positional signature kept, EXPECTED reporting pass in main() with the expected-change count, module docstring EXPECTED section. |
| 2 | Add or update tests per Validation plan | N/A | 20261213-165822 | 20261213-165822 | N/A: no test change in this procedure scope; the tests are procedure 02 and pass there (48 tests). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-163228 | 20261213-165616 | ruff format/check, mypy, bandit exit 0; radon max C (20) _compare_text and C (14) main, below the recorded D (22) bound. AC-7 live smoke in worktree at 8394ad7d79afb9f55fd38e5f5ca89dc94c242bbb with --base HEAD^: before exactly three item ERRORs (ADR-018 Implementation References; ADR-001 and ADR-012 Related ADRs) plus the ADR-012 Data Ownership and Persistence WARNING, exit 1 (/tmp/opencode/ac7_before.txt); after three --expect-change/--reason pairs report those three as EXPECTED, keep the WARNING, exit 0 (/tmp/opencode/ac7_after.txt); worktree removed. Full suite and diff-cover run once at batch end (see procedure 02). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261213-165822 | 20261213-165822 | N/A: the documentation rows are procedures 03 (rules/tool-gates.md) and 04 (tools/TOOL_DESCRIPTIONS.md); no docs/00_index.md task-scope row applies to this procedure. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001 (expected-item downgrade), REQ-002 (required paired reason), REQ-003 (unused expectation fails), REQ-004 (protected classes), REQ-005 (default unchanged)
- **Source issue**: `issues/20261211-104230_adrpres001_adr-preservation-mode.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-004519_adrpres001_adr-preservation-mode.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-125113
- **Related target files**: `tools/check_adr_preservation.py`

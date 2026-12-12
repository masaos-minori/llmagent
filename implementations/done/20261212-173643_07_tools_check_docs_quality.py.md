## Goal

Replace the inline whole-line history-word exemption and the `/session ` pairing exemption in
`tools/check_docs_quality.py` with the shared predicate from `tools/_docs_consistency_lib.py`,
shrinking the file below its 34267-byte baseline ceiling (REQ-004, REQ-005).

## Scope
**Release unit**: exemption-gaps

Modifies only `tools/check_docs_quality.py`. Row 5 supplies `is_stale_mention_exempt()` (new);
row 6 pins the behavior.

## Assumptions
- The module already imports sibling `tools/` libraries (Plan Design: `tools/_docs_consistency_lib.py`
  is imported by `tools/check_docs_quality.py`), so the new import adds no new layer.
- The file is exactly 34267 bytes, equal to its baseline row (`tools/check_module_size_tools_baseline.txt`
  line 5, re-verified 20261212); the baseline stays frozen and never edited (REQ-005).
- The four rules that keep the default exemption are identified by `exempt_historical_context`
  being absent; the six rules that set it false keep their never-exempt path untouched (read from
  `config/doc_quality_rules.json`, Reference File).

## Design decisions
- Delete the local `_HISTORICAL_MARKERS` definition (lines 59-61) and the `is_historical` whole-line
  word test plus the `"/session " in stripped` pairing branch (the exemption block at lines
  750-770, including the pair comment at 765-768); call `is_stale_mention_exempt(doc.lines, line_no,
  match.start(), doc.rel_path)` when `exempt` is true, keeping the rule's severity and message
  emission byte-identical.
- Net size: the deleted inline block and local marker set exceed the added import and call, so the
  file strictly shrinks; `wc -c` is recorded before and after (REQ-005).

## Alternatives considered
- Keeping the local marker set and importing only the predicate: rejected — the duplicate constant
  is exactly the byte budget REQ-005 needs back, and `rules/coding.md` forbids duplicated shared
  constants across tools.
- Raising the baseline row to admit the new call: rejected — REQ-005 freezes the baseline file.

## Implementation
### Target file
`tools/check_docs_quality.py`

### Procedure
1. Import `is_stale_mention_exempt()` (new, from row 5) from `tools._docs_consistency_lib`
   and delete the local `_HISTORICAL_MARKERS` block (lines 59-61).
2. In the custom-rule checker closure (lines 750-770), replace the whole-line marker test and the
   `/session ` pairing branch with the predicate call; `exempt_historical_context: false` rules keep
   calling no exemption at all.
3. Record `wc -c tools/check_docs_quality.py` before and after; the result must be strictly below
   34267 bytes with the baseline row unchanged.

### Method
- Keep the `make_checker` structure and rule loading untouched: only the exemption predicate call
  inside the per-line loop changes.
- Do not run `ruff format` on this file after the edit: its byte ceiling is the baseline value and
  formatting churn could re-grow it; `ruff check` must pass on the final text.

### Details
- The predicate call needs the regex match start offset; the checker already obtains a match object
  per line, so pass `match.start()`.
- If the live corpus line `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:74` (the
  only corpus line matched by the four rules; marker `legacy` precedes `/db` in the same sentence,
  verified 20261212) became a finding, stop and report the finding rather than reword the corpus
  (Plan Risk mitigation).

### Live corpus deviation (measured at execution, 20261212)
- `check_docs_quality.py` exits 1 with one new finding:
  `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:75` — the active-prose
  sentence "This is the behavior the offload produces (REQ-006)" carries a `REQ-\d{3}` traceability
  tag that the old whole-line exemption masked through the `/session ` pairing branch (the line
  lists `/session` subcommands). Reporting it is the intended REQ-004 behavior; the Plan Step 3
  measurement predates that corpus text.
- Disposition: follow-up per REQ-007 ("each new finding is listed as a follow-up, not fixed
  here"). The predicate is not widened and agent_07_03:74 stays exempt under the shared
  predicate. Follow-up resolved in the row-8 unit: the corpus line was reworded to drop the
  `(REQ-006)` tag ("This is the behavior the offload produces; ..."), the minimal fix the
  Current-Specification-Only Policy itself requires; `check_docs_quality.py` exits 0 again.

## Compatibility considerations
- Rule severities, messages, and the JSON/text output paths are unchanged; `tools/TOOL_DESCRIPTIONS.md`
  stays unchanged (Plan Reference Files).
- `config/doc_quality_rules.json` is untouched; the six opted-out rules are behavior-identical by
  construction.

## Security considerations
- N/A: text rule evaluation only.

## Rollback considerations
- Revert this file's commit together with rows 5 and 6 (release unit exemption-gaps).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_docs_quality.py -q` | row 6 fixtures pass |
| 2 | `wc -c tools/check_docs_quality.py` | strictly below 34267 bytes |
| 3 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no regression |
| 4 | `uv run python tools/check_docs_quality.py` | exit 0 on the live corpus |
| 5 | `uv run ruff check tools/check_docs_quality.py` and `uv run mypy tools/check_docs_quality.py` and `uv run bandit -q tools/check_docs_quality.py` | no findings |
| 6 | mutation check: restore the whole-line exemption and confirm the reported fixtures fail | expected failure |

## Completion criteria
- The file contains no whole-line word exemption and no `/session ` pairing branch; the only
  exemption for default-exempt rules is the shared predicate (AC-4).
- `wc -c` is strictly below 34267 and the size gate reports no regression (AC-5).
- The live corpus still exits 0 (AC-7).

## Out of Scope
- The predicate implementation (row 5) and its fixtures (row 6).
- `config/doc_quality_rules.json` and `tools/check_module_size_tools_baseline.txt` (read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap inline exemptions for the shared predicate call | Completed | 20261212-185634 | 20261212-185634 | REQ-004, AC-4 |
| 2 | Shrink the file below 34267 bytes with the baseline unchanged | Completed | 20261212-185634 | 20261212-185634 | REQ-005, AC-5 |
| 3 | Verify with row 6 fixtures and run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-185634 | 20261212-185634 | live corpus reports one new finding at agent_07_07 (slash-commands-session-mcp) line 75; follow-up per REQ-007, corpus not reworded |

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
- **Requirement ID**: `REQ-004` (narrowed exemption for default-exempt rules), `REQ-005` (file may
  only shrink; baseline frozen)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tools/check_docs_quality.py`

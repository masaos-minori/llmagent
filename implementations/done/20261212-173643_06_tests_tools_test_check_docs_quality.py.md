## Goal

Add failing fixtures to `tests/tools/test_check_docs_quality.py` that pin the narrowed exemption
behavior of the default-exempt custom rules (REQ-004): an incidental history word or `/session `
on a prose line is reported; a rename-mapping table row, a same-sentence earlier marker, and an
approved ADR record position stay exempt.

## Scope
**Release unit**: exemption-gaps

Modifies only `tests/tools/test_check_docs_quality.py`. Row 5 provides the shared predicate and
row 7 wires it into the rule checker; both must land for these fixtures to pass.

## Assumptions
- The module already drives rules through `cdq._CUSTOM_RULES[rule_name](_DOCS_DIR, [doc])` after
  loading a monkeypatched rules file (lines 461-465 and 618-626, checked 20261212); the new
  fixtures reuse that harness with a rule that leaves `exempt_historical_context` unset, matching
  the four live default-exempt rules without depending on their names.
- `_make_doc_file` accepts a path, so the ADR-record fixture can pose as `docs/10_adr/adr_99_test.md`.
- Plan UNK-01/UNK-02 (recommended options approved 20261212): predicate shape is table row or
  same-sentence earlier marker; the ADR record section check is pinned here.

## Design decisions
- Five exemption fixtures plus one negative fixture:
  - stale pattern on a prose line with an incidental marker word after the match (for example a
    trailing `(removed in 2024)`) — reported;
  - stale pattern on a prose line whose only `/session ` text is unrelated prose — reported;
  - a Markdown table row mapping a stale name to a replacement — exempt;
  - a prose line shaped like `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`
    line 74 (marker before the match in the same sentence) — exempt;
  - a stale line inside a `## Known Deviations` section of an ADR-shaped document — exempt
    (UNK-02 pin), and the same line outside that section — reported.
- Each reported case asserts the finding's severity and message come from the rule unchanged
  (REQ-004: no severity changes).

## Alternatives considered
- Assert against the four live rules from `config/doc_quality_rules.json`: rejected — the config is
  read-only reference material (Plan Reference Files) and rule patterns change independently of
  this Plan; the monkeypatched harness isolates the exemption behavior.

## Implementation
### Target file
`tests/tools/test_check_docs_quality.py`

### Procedure
1. Add a default-exempt rule fixture (pattern matching a synthetic stale token) and the five cases
   above, asserting reported vs exempt as listed.
2. Add one case with `exempt_historical_context: false` asserting the marker line is still
   reported, pinning that opted-out rules keep their never-exempt behavior.
3. Confirm the two reported prose fixtures fail before Plan Phase 7 lands and pass after (REQ-007).

### Method
- Drive rules through the module's existing `cdq.load_custom_rules` monkeypatch harness and
  `_make_doc_file`; no new harness.
- Name tests after the exemption class and AC-4 (for example `test_incidental_marker_reported_ac4` (new)).

### Details
- The "marker after the match" fixture must keep the marker inside the same sentence as the stale
  match, so only the earlier-position rule can exempt it — this is what distinguishes the new
  predicate from today's whole-line exemption.
- The ADR fixture places `## Known Deviations` above the stale line and `## Approval` after a valid
  row to prove section spans end at the next `## ` heading.

## Compatibility considerations
- Additive tests; existing similarity/rule fixtures in the module stay unchanged and green.
- New reported-case fixtures fail until rows 5 and 7 land; the exemption-gaps unit lands them in
  one change set.

## Security considerations
- N/A: synthetic rule configurations.

## Rollback considerations
- Revert this file's commit together with rows 5 and 7.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_docs_quality.py -q` before rows 5 and 7 land | only the new reported cases fail, naming AC-4 |
| 2 | `uv run pytest tests/tools/test_check_docs_quality.py -q` after rows 5 and 7 land | all cases green |
| 3 | `uv run ruff check tests/tools/test_check_docs_quality.py` and `uv run mypy tests/tools/test_check_docs_quality.py` | clean |
| 4 | mutation check: restore the inline whole-line exemption in row 7 and confirm the reported fixtures fail | expected failure |

## Completion criteria
- The five exemption cases and the opted-out-rule case exist and pass after rows 5 and 7 land
  (AC-4, AC-7).
- Rule severities asserted unchanged.

## Out of Scope
- The checker implementation (row 7) and the predicate itself (row 5).
- Editing `config/doc_quality_rules.json` (Reference File, never edited).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the reported-case fixtures and confirm they fail | Completed | 20261212-185634 | 20261212-185634 | REQ-004, AC-4 |
| 2 | Add the exempt-case fixtures (table row, marker-before, ADR record) | Completed | 20261212-185634 | 20261212-185634 | REQ-004, AC-4 |
| 3 | Run the validation sequence (`rules/toolchain.md`) after rows 5 and 7 land | Completed | 20261212-185634 | 20261212-185634 |  |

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
- **Requirement ID**: `REQ-004` (narrowed exemption for default-exempt rules), `REQ-007` (fixture
  fails before its fix)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tests/tools/test_check_docs_quality.py`

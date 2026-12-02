## Goal
- Rewrite the two obsolete Completion Checklist lines of ADR-002 so they state the approved `Partial` state of INV-04 instead of "not verified" (`REQ-001` — replace the unverified statements; `REQ-002` — keep the transport gap visible).

## Scope
**Release unit**: N/A: not part of a release unit

- Only the Completion Checklist lines 350 and 351 of the target file change, plus non-normative editorial fixes inside that same checklist section.
- Verified against current source (the target file): lines 350 and 351 read "(INV-04 is not verified)" and `rg -F` reports exactly these two occurrences; the INV-04 Verification row at line 232 is Blocking / `Partial`; the latest Current Decision Approval bullet at line 308 (2026-11-29, `adrr013` trail) records Blocking and `Partial`.
- The ADR Index lists ADR-002 INV-04 under `CI (pull request), Partial` at line 258; it is a reference file, not modified here.

## Assumptions
- The replacement wording introduces no normative keyword (MUST / MUST NOT / SHOULD / SHOULD NOT), so `tools/check_adr_preservation.py` normative-keyword-count check is unaffected. Falsifiable by running the tool at implementation time.
- Lines 350 and 351 are the only "INV-04 is not verified" occurrences in the file (`rg -F`, re-checked at this pass).
- Step 2 start conditions: no blocking Unknown, no open dependency (dependency order: `ready`), no Plan-level target overlap (`check_plan_target_overlaps.py`: no findings).

## Design decisions
- Keep the checklist items unchecked (`- [ ]`) because the remaining Agent-side MCP transport gap is still open (`REQ-002`).
- The checklist points to the Verification section for the gap detail; it MUST NOT restate the Verification table or add a test-file citation, since `tools/check_adr_preservation.py` ERRORs on a changed or added test citation.

## Alternatives considered
- N/A: wording-only change at the status-summary level; no alternative was needed.

## Implementation
### Target file
`docs/10_adr/adr_02_01_002_platform-config-isolation.md`

### Procedure
1. Replace line 350 with the `Partial` status wording for the invariant/verification pairing, naming the covered boundary, empty-token startup, and control-path closure evidence, and pointing to the Verification section for the open transport gap.
2. Replace line 351 with the `Partial` wording stating that automated evidence exists for the covered paths while the remaining Agent-side MCP transports are not yet covered.
3. Apply editorial fixes (spelling, capitalization, punctuation, grammar) only inside the Completion Checklist section and only where meaning does not change (`REQ-003`).

### Method
- Targeted two-line edit; no other section of the file is touched.
- Use the Plan's Implementation Intent wording as the source of the replacement text, shortened to one clause per line, with no normative keyword and no test path.

### Details
- Line 350 becomes: `- [ ] Each Invariant has a corresponding Verification (INV-04 is Partial; see the Verification section for the covered configuration-key boundary, empty-token startup failure, and control-path closure, and for the remaining Agent-side MCP transport gap)`
- Line 351 becomes: `- [ ] Automatable verification does not rely only on Manual Review (INV-04 is Partial: automated evidence covers the three boundary tests named in the Verification section; the remaining Agent-side MCP transport paths that could carry server-owned settings are not covered)`
- Keep the `- [ ]` box form and the existing line order within the checklist.

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the two checklist lines read "(INV-04 is not
  verified)", rg -F finds exactly those two occurrences and no other, the INV-04 Verification row is
  Blocking / Partial with the three boundary tests named in that row, the latest Current Decision Approval
  bullet records Blocking and Partial, and the ADR Index lists ADR-002 INV-04 under
  CI (pull request), Partial. Every cited position is the pre-change position recorded at procedure
  generation; the two checklist lines themselves are replaced by this cycle, so those positions do not
  resolve after the change and archived procedures are not checked by tools/detect_stale_references.py.
- Step 3 found no editorial defect in the Completion Checklist section at this pass, so no editorial change
  was applied; the step is a permission limited to that section, not a required edit. The two replacement
  lines themselves are the whole diff.
- Assumption tested by running the tool: check_adr_preservation.py reports no ERROR and no WARNING on this
  change, so the checklist line is outside the categories it ERRORs on and the replacement adds no normative
  keyword. check_docs_structure.py passes on the changed file; check_docs_quality.py,
  check_docs_content_policy.py, check_docs_japanese.py, check_adr_structure.py,
  check_adr_invariant_matrix.py, check_adr_reference.py, check_adr_authority.py,
  generate_adr_authority.py --check, check_known_deviation_sync.py,
  check_needs_confirmation_inventory.py, check_workitem_structure.py --archived-status, and
  run_validation_gates.py (fast) pass. Coverage gate: N/A — documentation-only cycle, no test step.

## Compatibility considerations
- No code, test, configuration, or ADR index change; the ADR Index is updated by a separate plan, not here (`REQ-003`).

## Security considerations
- N/A: documentation wording change with no security behavior impact.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Text search | `rg -F "INV-04 is not verified" docs/10_adr/adr_02_01_002_platform-config-isolation.md` | No occurrence remains (`T-001`, `AC-001`) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Documentation gate | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | ADR gates | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_invariant_matrix.py` | Pass; `check_adr_preservation.py` reports no ERROR/WARNING naming a decision-item change (`AC-003`, `AC-004`) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Path-keyed gates | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Completion criteria
- No "INV-04 is not verified" statement remains in the Completion Checklist (`AC-001`).
- The remaining Agent-side MCP transport gap is still stated (`AC-002`).
- Checklist, Verification row, Approval Record, and ADR Index use compatible status language; the Blocking gate is unchanged (`AC-003`, `AC-004`).
- The diff contains no normative change and the Markdown stays valid (`AC-005`).

## Out of Scope
- Adding tests for the remaining Agent-side MCP transports; changing INV-04 to `Confirmed` or changing the gate; the `config/tool_catalog.toml` configuration-isolation question; `docs/10_adr/adr_01_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-074302 | 20261202-074302 | the two Completion Checklist items were replaced with the Partial wording; boxes left unchecked, no normative keyword, no test path; no editorial defect found in that section so nothing else changed |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (docs-only row; no test step) | Completed | 20261202-074302 | 20261202-074302 | rg finds no remaining occurrence; docs quality, structure, content policy, japanese, ADR structure/preservation/invariant-matrix/reference/authority, known-deviation sync, needs-confirmation inventory, workitem structure, and the fast gate set pass; coverage gate N/A (docs-only cycle) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at procedure generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | Doc Change | Pending | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (replace the unverified checklist statements), `REQ-002` (keep the transport gap visible), `REQ-003` (preserve decision, invariant, gate, and structure)
- **Source issue**: issues/20261201-174055_adrdocs001_adr-002-inv04-checklist.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-193140_adrdocs001_adr-002-inv04-checklist.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-205856
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`

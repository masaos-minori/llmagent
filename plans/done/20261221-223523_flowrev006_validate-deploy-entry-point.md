## Goal
- Correct the ADR-019 inventory disposition of `agent/workflow/validate.py`: annotate its Dead-code flags row with its live `python -m` deploy entry-point usage and extend the ADR rationale to cover run-as-module launch paths invisible to graph evidence, so a future dead-code pass cannot propose removing a step the deploy gate depends on.

## Priority
Low

## Scope
- **In-Scope**: docs-only edits to `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`: a Note column annotation on the `agent/workflow/validate.py` row in the Dead-code flags table; one rationale sentence covering `python -m <module>` launch paths discovered via deploy scripts and docs; one Implementation References re-verification note in the ADR's existing convention.
- **Out-of-Scope**: re-deciding ADR-019 rule mechanics; editing the numbered Decision list text (annotation goes on the inventory/evidence side per the Issue's stop rule); other fan-in 0 rows; any source-code change (the `validate.py` docstring already records the entry-point role — see Reference Files).
- **Dependencies**: N/A: none. The Issue's only dependency is the ADR being corrected, which is this Plan's target.

## Background
ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) records zero-importer leaves as dead-code review cases: Decision 3 names `agent/workflow/validate.py` among three dead-code flags, and the "Dead-code flags (0 production importers...)" table carries the row `| agent/workflow/validate.py | 0 |` (line 330). `tools/scan_import_graph.py` sees only import edges (fan-in 0, 1785 B), while `deploy/deploy.sh` invokes `python -m agent.workflow.validate` twice as required workflow-artifact validation (lines 27 and 36), and `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` line 50 and `docs/90_deployment/deployment_01_deployment.md` line 103 document the same command. The ADR's entry-point exemption rationale (Decision 4, Rationale "`__main__.py` files (2) are launch paths") is reasoned only for `__main__.py`-named files; a `python -m` launch on a regular module is the same substance and is unrecorded. Decision 5 already fixes the reading: "the table is read as graph evidence rather than a grep result."

## Problem
Graph evidence cannot see run-as-module launch usage; left as-is, the row invites a future dead-code deletion of a deploy-gate step.

## Reason for Change
The correction belongs on the ADR row at this review touch rather than being discovered destructively by a later dead-code pass.

## Implementation Intent
Docs-only: add a `Note` column to the Dead-code flags table with the entry-point annotation on the `validate.py` row (citing `deploy/deploy.sh` and the observability doc), extend the "Zero-importer leaves are reported for dead-code review" rationale bullet with one sentence covering `python -m <module>` launch paths, and append an Implementation References re-verification note in the ADR's existing dated-note convention. Accepted status, keywords, and scan-revision language stay intact; the Decision list text is not rewritten.

## Requirements
- `REQ-001`: The Dead-code flags table row for `agent/workflow/validate.py` carries an annotation naming its live `python -m agent.workflow.validate` deploy usage with `deploy/deploy.sh` as the citing evidence, so the row no longer reads as a dead-code case.
- `REQ-002`: The Rationale gains exactly one sentence: graph evidence cannot see run-as-module launch paths, and a module launched via `python -m <module>` by deploy scripts or documented in operations docs is an entry-point use regardless of `__main__.py` naming; the fan-in reading stays the primary rule.
- `REQ-003`: An Implementation References note records the re-verification (2026-12-21, current HEAD, `deploy/deploy.sh` line references) in the ADR's existing note convention, leaving the original scan-revision wording untouched.
- `REQ-004`: ADR integrity gates pass: `check_docs_structure.py` on the file, `check_adr_preservation.py` with no ERROR (Decision-text WARNING only if and only if a Decision edit were needed — the design edits none), and `run_validation_gates.py`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: Note-column annotation on the Dead-code flags row, one rationale sentence, one Implementation References re-verification note | The row's disposition is wrong against verified live launch usage the graph scan cannot see | REQ-001; REQ-002; REQ-003 | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` Dead-code flags table row line 330, Decision 3 dead-code flag sentence lines 81-84, entry-point rationale lines 53-56 and 101-103, "graph evidence rather than a grep result" line 88, Implementation References convention line 222+; live usage at `deploy/deploy.sh` lines 27/36 (checked in Step 2) | N/A: docs-only, gate-verified | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/deploy.sh` | the two mandatory `python -m agent.workflow.validate` invocations (lines 27/36) the annotation cites | REQ-001 |
| `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` | line 50 documents the same command (operations doc citation) | REQ-001 |
| `docs/90_deployment/deployment_01_deployment.md` | line 103 records the deploy-time validation step | REQ-001 |
| `scripts/agent/workflow/validate.py` | its module docstring already states "Standalone CLI to validate a workflow-definition JSON file at deploy time" plus the `python -m` Usage line — the Issue's optional docstring edit is therefore unnecessary (Design D2) | REQ-001 |
| `rules/tool-gates.md` | maps the ADR edit to its gate rows (rows 19, 56-58) | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): the Dead-code flags table's `agent/workflow/validate.py` row names the deploy entry-point usage with a `deploy/deploy.sh` citation; reading the table alone no longer presents it as a plain dead-code case.
- `AC-2` (REQ-002): the Rationale contains the run-as-module launch-path sentence and still states fan-in as the graph rule.
- `AC-3` (REQ-003): the Implementation References section contains the dated re-verification note; the existing scan-revision sentences are byte-identical.
- `AC-4` (REQ-004): `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` and `uv run python tools/check_adr_preservation.py` report no ERROR; `uv run python tools/run_validation_gates.py` passes.

## Tests
- N/A (docs-only per the Issue's Testing Expectations): no pytest run; validation is the gate row set below.

## Documentation Impact
This is the documentation change itself (ADR-019 row annotation, one rationale sentence, one references note). `check_docs_structure.py` (any `docs/*.md` edit) and `check_adr_preservation.py` (ADR rewording) apply per `rules/tool-gates.md`. The Issue's AC command `check_docs_consistency.py` has no `adr` domain (verified from its `--help`); the equivalent ADR-row validation is the `check_adr_preservation.py` / `check_adr_reference.py` gate set, which this Plan substitutes and records as a deviation.

## Assumptions
- The Issue's stop rule ("if the edit would change a decision statement rather than annotate evidence, stop and report") is honored by design: the edit touches the inventory table, one Rationale sentence, and Implementation References — the numbered Decision list is not rewritten. Decision 3's historical flag wording stays as the scan-time record; the annotation governs current disposition.
- `check_adr_preservation.py` may WARNING on the added Rationale sentence (changed normative text is a WARNING class, not ERROR); if flagged, run it with `--expect-change`/`--reason` naming the Implementation References item, per the tool row in `rules/tool-gates.md`.

- Adversarial check (Step 3a, this pass): the citations hold at this pass (`deploy/deploy.sh:27,36`, ADR table row `:330`, Decision 3 `:83`, the `__main__.py` rationale bullet `:101-103`); the only other docs naming `agent/workflow/validate.py` as a flag are the generated reference page and the ADR itself, so the annotation needs no second docs edit. REQ-003's note carries the date and HEAD of the implementation pass (not the Plan-writing date 2026-12-21): the implementer records `git rev-parse --short HEAD` and the current date when writing it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: the Issue states none | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
Consumer check (Path A docs-only): no code symbol changes, so no `scan_change_consumers.py` seed applies; the change's consumers are ADR readers and the ADR gates (`check_adr_preservation.py` HEAD comparison, `check_adr_reference.py` front-matter hook per `rules/tool-gates.md` rows 56-57). Predictable fallout check: ADR file length must stay within `check_docs_structure.py` size limits (the additions are one table column plus two short sentences); front matter `Keywords` already contains entry-point terms (verified lines 10/25), so no keyword change. Pinned counts: the ADR's own counts (15 `__init__.py`, 2 `__main__.py`, 31 leaves, 1785 B) are untouched by an annotation; the Dead-code flags row count stays 3. No tool inventory or generated-block change (`agent_14_reference-api-subpackages-generated.md` already carries a `validate.py` row for `validate_path`, unaffected). Validation quality baseline (Step 5): docs-only change, so diff-cover does not apply (no `scripts/` lines); suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7), unchanged.

Decision D1 (where to annotate): inventory-side (table Note column + Rationale sentence + Implementation References note) rather than rewriting Decision 3/4 text. Ground: the Issue's AI Implementation Instruction stop rule and Constraint "keep the accepted status and scan-revision language intact"; Decision 3 remains a faithful record of the scan-time classification.
Decision D2 (optional docstring edit): skip. The `scripts/agent/workflow/validate.py` module docstring already states the deploy-time CLI role and the `python -m` usage (verified Step 2), so an edit would add nothing and would turn a docs-only Plan into a `scripts/` change with diff-coverage obligations.

## Implementation steps
1. **Phase 1: Annotate the row**
   - [ ] Add the `Note` column to the Dead-code flags table and annotate the `agent/workflow/validate.py` row with the `deploy/deploy.sh` entry-point citation (`REQ-001`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).
2. **Phase 2: Extend rationale and references**
   - [ ] Add the one run-as-module launch-path sentence to the Rationale bullet (`REQ-002`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).
   - [ ] Append the dated Implementation References re-verification note (`REQ-003`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).
3. **Phase 3: Verification**
   - [ ] Run `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `uv run python tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py` (`REQ-004`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Static gate) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Docs structure gate | `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Pass (size, keywords, links) |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | ADR preservation gate | `uv run python tools/check_adr_preservation.py` (`--expect-change` only if a normative WARNING fires, per Assumptions) | No ERROR |
| Whole Plan | Validation gates | `uv run python tools/run_validation_gates.py` | All mapped gates Pass |

## Risks
- **Risk**: `check_adr_preservation.py` flags the added Rationale sentence as changed normative text → **Mitigation**: the edit adds, never rewrites, normative sentences; if a WARNING fires, report it with `--expect-change`/`--reason` naming the Implementation References note; an ERROR (invariant/attribution removal) cannot occur because those sections are untouched.
- **Risk**: the table gains a `Note` column and drifts from gate expectations on table shape → **Mitigation**: `check_docs_structure.py` checks file-level constraints (size/H1/keywords/links), not table columns; gate run in Phase 3 confirms.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Annotate the row (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) | Completed | — | 20261222-215816 |  |
| 2 | Phase 2: Extend rationale and references (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) | Completed | — | 20261222-215816 |  |
| 3 | Phase 3: Verification | Completed | — | 20261222-215816 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-174818_1_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-020102_flowrev006_validate-deploy-entry-point.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-223523
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes; row verified at ADR line 330, deploy invocations at `deploy/deploy.sh:27/36` | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Issue Required Changes (rationale sentence) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-003 | Issue Constraints ("implementation-reference note, per the ADR's own convention", verified at ADR line 222+) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-004 | Issue Acceptance Criteria (docs gates) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 3 | AC-4 | `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence (gate mapping via `rules/tool-gates.md`) |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-174818 -->

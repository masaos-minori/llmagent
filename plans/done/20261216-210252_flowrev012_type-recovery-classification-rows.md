## Goal
- Declare a `TypedDict` row type and a `Literal` classification type in `scripts/agent/workflow/state_store.py`, annotate `_classify_running_attempts()` and its local list with them, and let mypy check the key names and classification values used by the startup recovery path, with no change to the produced rows.

## Priority
Medium

## Scope
- **In-Scope**: A module-local `AttemptClassification` Literal (`stale`, `live`, `unparseable`); a module-local TypedDict for the classification row with `elapsed_sec` marked `NotRequired`; annotating `entry`, the `classified` list and the return type of `_classify_running_attempts()`; the `typing` import; a mutation check that a key typo and a bad classification value are reported by mypy.
- **Out-of-Scope**: Surfacing the recovery counts (flowrev010); a dataclass or attrs rewrite of the row; the `tool_call_state_ops._row_to_state()` typing (flowrev013); recovery behavior, lease semantics, the compare-and-swap UPDATE and the SQL; declaring the vocabulary in `scripts/agent/workflow/models.py`; any `docs/` edit; any test edit.
- **Dependencies**: The Issue prefers to land before flowrev010 (wire-recovery-report-reader, no Plan yet, named by id only), whose summary-log change reads the classified rows outside the stale loop; this is a preference, not a hard dependency. flowrev018 (replace-connection-escape-hatch, no Plan yet) edits the upper section of `state_store.py` and should land after this one ("after 012"). The Plans for flowrev001, flowrev002 and flowrev005 also edit `state_store.py` in other regions; the overlap is compatible and needs no ordering (see Assumptions).

## Background
- `scripts/agent/workflow/state_store.py:397` declares `def _classify_running_attempts(db: SQLiteHelper) -> list[dict]:` and line 414 declares `classified: list[dict] = []`. The row is built in three pieces: the six-key `entry` literal (lines 421-428), `entry["elapsed_sec"] = ...` at line 437 (only on the path where `started_at` parsed), and `classified.append({**entry, "classification": ...})` at lines 435 (`unparseable`), 447 (`unparseable`) and 454 (`stale` or `live`). Every `unparseable` row caused by `started_at` has no `elapsed_sec`; one caused by `lease_expires_at` does have it (corrected understanding: the Issue implies the key is missing from every unparseable row, but line 447 appends after line 437 ran).
- Consumers inside `StateStore.recover_stale_attempts()` index the rows by bare string keys: `r["classification"]` at lines 284, 285, 286; `item["attempt_id"]` (290), `item["started_at"]` (294), `item["elapsed_sec"]` (295), `item["owner_id"]` (305), `item["lease_expires_at"]` (306), `item["task_id"]` (311, 317), `item["stage_id"]` (317). That is eleven indexing sites over eight distinct keys (corrected from the Issue's "eight indexing sites"). The sole `elapsed_sec` consumer (line 295) sits inside `for item in stale:` (line 289), where the key is guaranteed by the classifier.
- `SQLiteHelper.fetchall()` returns `list[Any]` (`scripts/db/helper.py:593-600`), so every value read from a row is `Any` and mypy cannot validate the entry values; the type checks only the key set and the classification Literal.
- Schema evidence for nullability: the `attempts` DDL (`scripts/db/schema_sql.py:218-219`) declares `owner_id TEXT NOT NULL CHECK (length(owner_id) > 0)` and `lease_expires_at TEXT NOT NULL`; the classifier nevertheless branches on `lease_expires_at is not None` (line 438, with the `else` branch at lines 450-453 returning `live`), and the takeover UPDATE uses `owner_id IS ?` and `lease_expires_at IS ?`. No test seeds a NULL lease (`tests/agent/workflow/test_stale_recovery_lease.py` `_seed_attempt` defaults `lease_expires_at=None` but its callers pass leases and the DDL would reject NULL), so the `None` branch is defensive code since adrrev005.
- `_classify_running_attempts` has no caller outside `state_store.py:283` and no direct test (`rg "_classify_running_attempts" tests` is empty); `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` names it, so the name must survive.
- TypedDict with `NotRequired` is the established repository pattern: `scripts/agent/workflow/workflow_loader.py:15,23-46` (`TypedDict`, `total=False`), `scripts/rag/ingestion/pipeline_utils.py` (`NotRequired`).

## Problem
`list[dict]` states none of three contracts: which keys are always present, which key (`elapsed_sec`) appears only after `started_at` parsed, and which classification values exist. mypy therefore checks nothing about the eleven indexing sites on the startup recovery path, so a key typo or a rename of `lease_expires_at` surfaces only at runtime, in the code path whose job is repairing other processes' abandoned rows. The `elapsed_sec` coupling is carried entirely by reading the loop.

## Reason for Change
The coupling is latent today, but flowrev010 moves the recovery summary log outside `if stale:` and may read the classified rows there. Typing the row first makes key and classification-value mistakes in that change a mypy error instead of a test-run discovery.

## Implementation Intent
Add a `Literal` alias and a TypedDict pair directly in `state_store.py` (no `models.py` change, because the classification is process-internal and not a persisted vocabulary), annotate the entry, the local list and the return, and keep the build pattern (`entry` plus `{**entry, "classification": ...}`) and every produced key and value as they are.

## Requirements
- `REQ-001`: `scripts/agent/workflow/state_store.py` declares `AttemptClassification = Literal["stale", "live", "unparseable"]` and a row TypedDict `ClassifiedAttempt` (keys `attempt_id`, `task_id`, `stage_id`, `started_at`, `owner_id` as `str`, `lease_expires_at` as nullable `str`, `classification` as `AttemptClassification`, and `elapsed_sec` as `NotRequired[float]`), built on a base TypedDict for the six entry keys plus the optional `elapsed_sec` so that `entry` can be annotated; no new key beyond these is added.
- `REQ-002`: `_classify_running_attempts()` returns `list[ClassifiedAttempt]`, the local list is annotated `list[ClassifiedAttempt]` and `entry` carries the base TypedDict annotation; the dict construction, SQL, log messages and classification decisions are unchanged, the function name is unchanged, and `rg "list\[dict\]" scripts/agent/workflow` no longer matches it.
- `REQ-003`: `uv run mypy scripts/agent/workflow` passes with no new `type: ignore` or `cast`, and the static coverage is proven by mutation: a scratch typo `item["elapsed"]` and a scratch bad classification literal are each reported by mypy (then reverted).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Add `from typing import Literal, NotRequired, TypedDict` to the stdlib import group; add module-level `AttemptClassification`, a base TypedDict for the entry (six keys plus `elapsed_sec` as `NotRequired[float]`) and `ClassifiedAttempt` extending it with `classification`; annotate `entry: <base TypedDict>` at line 421, `classified: list[ClassifiedAttempt]` at line 414 and the return at line 397; leave the SQL (lines 410-413), the three `append` calls, the log calls and the consumers in `recover_stale_attempts()` (lines 283-317) textually untouched | `list[dict]` hides the key contract of eleven indexing sites; a spread of an untyped `dict[str, Any]` entry into a TypedDict is rejected by mypy (`[typeddict-item]`), so `entry` itself needs the TypedDict annotation | REQ-001, REQ-002, REQ-003, AC-1, AC-2, AC-3, AC-4, AC-5 | Def at line 397 and local list at line 414; entry literal at lines 421-428; `elapsed_sec` assignment at line 437; appends at lines 435, 447, 454; `is not None` branch at line 438 and `else` at 450-453; consumers at lines 284-286, 290, 294-295, 305-306, 311, 317; imports at lines 8-12 hold no `typing` import; `from __future__ import annotations` at line 7; `fetchall()` returns `list[Any]` (`scripts/db/helper.py:593-600`); DDL `owner_id TEXT NOT NULL CHECK (length(owner_id) > 0)` and `lease_expires_at TEXT NOT NULL` at `scripts/db/schema_sql.py:218-219`; scratch copy outside the repo (Python 3.13, `uv run mypy`): the base-TypedDict plus subclass design passes, an unannotated `entry` fails with `Unsupported type "dict[str, Any]" for ** expansion in TypedDict`, `item["elapsed"]` fails with `TypedDict "ClassifiedAttempt" has no key "elapsed"`, a bad Literal value fails with `Incompatible types ... TypedDict item "classification"`, and `NotRequired` imports from `typing` on 3.13; `uv run mypy scripts/agent/workflow` currently passes (11 source files); file is 19095 B against the 32768 B gate; radon `_classify_running_attempts` B (6) and `recover_stale_attempts` C (14), vulture and bandit report nothing for the file (checked in Step 3) | `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | `attempts` DDL (lines 208-220): `owner_id` and `lease_expires_at` are `NOT NULL`, the basis of the nullability choice | `REQ-001` |
| `scripts/db/helper.py` | `fetchall()` is `list[Any]` (lines 593-600), so entry values are untyped and only keys are checked | `REQ-001`, `REQ-002` |
| `scripts/agent/workflow/workflow_loader.py` | Repository precedent for TypedDict, `total=False` and cast-free typing (lines 15-46) | `REQ-001` |
| `rules/coding.md` | Suppression governance and the CI mypy invocation | `REQ-003` |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Names `_classify_running_attempts()` at line 172; the name must survive, no edit needed | `REQ-002` |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg "list\[dict\]" scripts/agent/workflow` returns no match for `_classify_running_attempts()`, and its return annotation names the TypedDict `ClassifiedAttempt`.
- `AC-2` (REQ-003): `uv run mypy scripts/agent/workflow` passes with no new `type: ignore` or `cast` (`rg "type: ignore" scripts/agent/workflow` unchanged), and `uv run ruff check scripts/agent/workflow` passes.
- `AC-3` (REQ-003): a scratch typo `item["elapsed"]` at the line-295 consumer is reported by mypy as a missing TypedDict key, and a scratch `"bogus"` classification literal in one of the `append` calls is reported as an incompatible TypedDict item; both scratch edits are reverted.
- `AC-4` (REQ-001, REQ-002): the produced rows are unchanged: the key set of every appended dict, the values, the log messages and the SQL are identical; `git diff` of the file shows only the import, the type declarations and the three annotations.
- `AC-5` (REQ-002): `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_stale_recovery_lease.py` pass unmodified, and the function name is unchanged.

## Tests
- No test file is added or edited (the change is a type declaration; behavior is pinned by existing tests). REQ-002: run `uv run pytest tests/agent/workflow/test_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_state_store.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- REQ-003: `uv run mypy scripts/agent/workflow`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` and `uv run ruff check scripts/agent/workflow`.
- REQ-003 mutation checks (scratch, reverted): change `item["elapsed_sec"]` to `item["elapsed"]` and expect a mypy `typeddict-item` error; change one `"unparseable"` append value to `"bogus"` and expect an `Incompatible types` error.
- Correction to the Issue's third acceptance criterion: removing the `entry["elapsed_sec"] = ...` assignment is NOT reported by mypy, because mypy does not check the presence of a `NotRequired` key on indexing (verified in the scratch copy: the mutated module passes). The `elapsed_sec` coupling therefore becomes declared (`NotRequired` in the type, visible to every reader and to flowrev010) but not statically enforced; this Plan does not claim the dropped-assignment mutation is caught and does not substitute it.

## Documentation Impact
N/A: no narrative change; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` describes behavior and names the unchanged function. The vocabulary stays in `state_store.py`, so the `models.py` comment on status frozensets does not change either (REQ-001, REQ-002).

## Assumptions
- Declaration site: the Literal and the TypedDicts are declared locally in `state_store.py`, not in `models.py`, because the classification is process-internal and not a column vocabulary (the Issue's stated alternative). Falsifiable: if the owner wants them beside `TASK_STATUSES`, a `models.py` row and a comment edit are added and the import in `state_store.py` changes.
- Nullability: `owner_id` is typed `str` (DDL `NOT NULL` plus `CHECK (length(owner_id) > 0)`; the classifier has no `owner_id` branch) and `lease_expires_at` is typed `str` or `None` (the classifier's `is not None` branch at line 438 and `else` at 450-453, and the takeover UPDATE's `IS ?` comparisons, all defend against a NULL lease). Falsifiable: a decision that the fingerprint gate makes the NULL branch unreachable would change the lease type to plain `str` and remove the dead branch in a separate Issue; the choice here does not change runtime behavior either way.
- Type shape: a base TypedDict holds the six entry keys plus `elapsed_sec` as `NotRequired[float]`, and `ClassifiedAttempt` extends it with `classification`. This is needed because `entry` is mutated with `elapsed_sec` and later spread into the classified dict; verified in the scratch copy that an unannotated `entry` makes mypy reject the spread. Falsifiable: if a flatter design is preferred (for example one TypedDict plus building each row in a single expression), the same mypy run decides it; no `ignore` or `cast` is allowed.
- The Issue's line number for the `lease_expires_at is None` handling (439) and for the `unparseable` append (453) were slightly off; this Plan uses the source lines 438, 450-453, 447 and 454. The Issue's "eight indexing sites" are eleven sites over eight keys.
- `from __future__ import annotations` is present in `state_store.py` (line 7); TypedDict class bodies and the return annotation work with it, and `NotRequired` is imported from `typing` (Python 3.13, verified in the scratch copy).
- Overlap judgment (decided before the freeze check from the plan target tables): the Plans for flowrev001 (inlines `record_artifact()`, adds `import uuid`, edits the `from agent.workflow import (...)` block), flowrev002 (edits the same block and `begin_stage_if_new()`) and flowrev005 (edits `purge_finished_workflow_events()` and the `shared.json_utils` import) touch other regions of `state_store.py` than this Plan (a new `typing` import line, new module-level declarations, and lines 397-455). Compatible: no textual or semantic conflict, so no `Depends on` is added; land them one at a time and re-read line numbers before editing. This Plan's line numbers drift after any of them lands.
- Post-freeze overlap finding (`cross-plan-target-overlap` on `state_store.py`, four Frozen Plans: flowrev001, flowrev002, flowrev005 and this one): judged compatible. The other three edit the import block entries for `artifact_ops` and `idempotency_ops`, `record_artifact()`, `begin_stage_if_new()` and `purge_finished_workflow_events()`, and none changes `_classify_running_attempts()`, `recover_stale_attempts()` or adds a `typing` import. No `Depends on` is added; land them one at a time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None: the Issue's two open questions (nullability, declaration site) are defaulted from repository evidence, see Assumptions | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Modify | Low: module-private helper with one in-module caller; annotations and type declarations only, no runtime behavior change | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (1 target file, no public or runtime interface change, no schema change). Consumer scan (`tools/scan_change_consumers.py --seed _classify_running_attempts`): direct candidates are `state_store.py:283` and `:397` and the doc line `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:172` (not affected: the name is unchanged and the text describes behavior); the ADR and `StateStore` import hits are unrelated test citations (not affected: no signature or behavior change).
- Predictable fallout check: module size 19095 B plus about 0.7 KB stays under the 32768 B gate (not affected); no skill or instruction file gains text, no list or inventory changes, no tool is added or removed, no pinned count or generated block references the function (not affected).
- Shape: `AttemptClassification` is a `Literal` alias; the base TypedDict (six keys and `elapsed_sec` as `NotRequired[float]`) types `entry`; `ClassifiedAttempt` extends it with `classification`. `{**entry, "classification": "stale" if stale else "live"}` type-checks because the conditional expression is a `Literal` pair (verified in the scratch copy).
- Honest limits: values from `fetchall()` are `Any`, so mypy validates key names, the classification Literal and the consumers' keys, not value types; and mypy does not verify that a `NotRequired` key is present on indexing, so the `elapsed_sec` coupling is declared, not enforced.
- If mypy rejects the design in the repository, stop and report instead of adding a suppression (Issue constraint).

## Implementation steps
1. **Phase 1: Declare the types and annotate the classifier**
   - [ ] Add the `typing` import, the `AttemptClassification` alias, the base TypedDict and `ClassifiedAttempt`; annotate `entry`, `classified` and the return type; touch no SQL, log call, append call or consumer (REQ-001, REQ-002; `scripts/agent/workflow/state_store.py`)
   - [ ] Run the three targeted tests, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`; run `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow` (REQ-002, REQ-003; `scripts/agent/workflow/state_store.py`)
2. **Phase 2: Mutation proof and final verification**
   - [ ] Apply the two scratch mutations (key typo `item["elapsed"]`, bad Literal value), confirm mypy reports each, revert them and confirm `git diff` shows only the intended declarations and annotations (REQ-003; `scripts/agent/workflow/state_store.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the diff-cover baseline sequence of `rules/toolchain.md` section 7 with `--fail-under=90` (the changed lines are declarations and annotations executed on import, covered by the existing tests); hand off to `skills/deploy/SKILL.md` for the `scripts/` change, whose prerequisite is that the change is committed and pushed first, and whose execution is the user's decision (REQ-001, REQ-002, REQ-003; `scripts/agent/workflow/state_store.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Unit: existing recovery, lease and state-store tests | `uv run pytest tests/agent/workflow/test_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_state_store.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass unmodified |
| `scripts/agent/workflow/state_store.py` | Static: type check and lint | `uv run mypy scripts/agent/workflow`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`, `uv run ruff check scripts/agent/workflow`, `rg "type: ignore" scripts/agent/workflow` | No issues; no new suppression |
| `scripts/agent/workflow/state_store.py` | Mutation: key typo and bad classification literal | Temporarily edit `item["elapsed_sec"]` to `item["elapsed"]` and one append value to `"bogus"`, run `uv run mypy scripts/agent/workflow`, then revert | Each mutation reported as `typeddict-item`; clean after revert |
| `scripts/agent/workflow/state_store.py` | Annotation check | `rg "list\[dict\]" scripts/agent/workflow` | No match for `_classify_running_attempts()` |
| `scripts/agent/workflow/state_store.py` | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At or above 90 percent |

## Risks
- **Risk**: mypy rejects the TypedDict spread or the `NotRequired` assignment in the repository's configuration despite the scratch pass (likelihood low) → **Mitigation**: the scratch run used the repository's mypy and Python 3.13; if it fails, stop and report, do not add `ignore` or `cast`.
- **Risk**: The `elapsed_sec` coupling is believed to be statically enforced when it is only declared (likelihood medium, because the Issue claims it) → **Mitigation**: this Plan records the mypy limitation in Tests and Design, and the mutation check covers only what mypy does catch.
- **Risk**: `lease_expires_at` typed nullable hides that the NULL branch is dead code under the `NOT NULL` DDL (likelihood low) → **Mitigation**: the choice follows the classifier and is recorded as a falsifiable assumption; removing the branch is a separate behavior-affecting Issue.
- **Risk**: Concurrent edits from the flowrev001, flowrev002 and flowrev005 Plans collide in `state_store.py` imports or line numbers (likelihood medium) → **Mitigation**: the regions are disjoint (the new `typing` import line versus their other import lines); land one Plan at a time and re-read the file before editing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Declare the Literal and TypedDicts, annotate the classifier, run tests and type checks | Completed | 20261218-183415 | 20261218-183415 | Executed by procedure 192629_01; mypy green with no suppression. |
| 2 | Run the two mypy mutation checks and revert them | Completed | 20261218-183415 | 20261218-183415 | Both mutation checks reported and reverted; git diff shows only the declarations and annotations. |
| 3 | Final verification, diff-cover and deploy hand-off | In Progress | 20261218-183415 | — | Verification complete (mypy, targeted suites, full suite, diff-cover 100%); deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192629_01_scripts_agent_workflow_state_store.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135112_flowrev012_type-recovery-classification-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-210252
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/state_store.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes (TypedDict, Literal, nullability); `state_store.py:421-428` | `scripts/agent/workflow/state_store.py` | Phase 1 | AC-1, AC-4 | Targeted tests, mypy run | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (annotate return and local list); `state_store.py:397,414` | `scripts/agent/workflow/state_store.py` | Phase 1, Phase 3 | AC-1, AC-4, AC-5 | Workflow and agent pytest runs, `rg "list\[dict\]"` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (no new suppression) and Acceptance Criteria (mutation checks, corrected) | `scripts/agent/workflow/state_store.py` | Phase 1, Phase 2 | AC-2, AC-3 | mypy runs and the two scratch mutations | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192629 -->

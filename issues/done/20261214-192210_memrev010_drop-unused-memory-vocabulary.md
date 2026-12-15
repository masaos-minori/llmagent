# Three published memory vocabulary names have no consumer in code, and one of them disagrees with the strings the code actually uses

## Priority
Low

## Summary
`RetrievalMode` (`memory/enums.py:12`), `ExtractionDecision` (`memory/enums.py:47`), and `SourceType` (`memory/types.py:13`) are declared, listed in the API manifest, printed in the generated reference table, and re-exported by the package, but no production or in-package code reads them. `RetrievalMode` is worse than unused: the retriever and the facade record retrieval state as bare strings (`"fts_only"`, `"hybrid"`, `"unknown"`, `"degraded"`, `"disabled"`) that are not its members, so the published enum describes a vocabulary the code abandoned. Delete the three names, or state what each is reserved for and make the code use it.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

`RetrievalMode` (`scripts/agent/memory/enums.py:12-17`, members `FTS = "fts"`, `KNN = "knn"`, `HYBRID = "hybrid"`):
- Whole-repository occurrences: the definition itself, `registry/manifests/memory_api.yaml:19-20`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md:44`, and the pointer docstring `scripts/agent/shared/enums.py:4` ("- ExtractionDecision, RetrievalMode -> agent.memory.enums"). No test references it.
- The strings the retrieval code actually records: `scripts/agent/memory/retriever.py:276` `self.last_retrieval_mode: str = "unknown"`, set to `"fts_only"` at `:298`, `:304`, `:320`, `:326` and to `"hybrid"` at `:330`. Neither `"unknown"` nor `"fts_only"` is a `RetrievalMode` member, and the attribute is typed `str`, not the enum.
- A second parallel vocabulary sits in the facade: `scripts/agent/memory/services.py:48-60` `get_activation_mode()` returns the bare strings `"disabled"`, `"fts-only"`, `"degraded"`, `"hybrid"`, which is the set the docs present as the four memory modes (`docs/23_agent/agent_11_01_memory-overview-and-modes.md:75-88`, `docs/23_agent/agent_08_03_configuration-tools-memory.md:56-63`).
- Net effect: three vocabularies describe retrieval state - the unused enum, the retriever's strings, and the facade's strings - and only the latter two are real.

`ExtractionDecision` (`scripts/agent/memory/enums.py:47-53`, members `ACCEPT`, `REJECT_TOO_SHORT`, `REJECT_NO_KEYWORDS`, `REJECT_DEDUP`):
- Whole-repository occurrences: the definition, `memory_api.yaml:39-40`, `agent_11_04...:48`, and `shared/enums.py:4`. No test references it.
- The decisions it names are made without it: `scripts/agent/memory/extract.py:15` documents "Skip conversations shorter than MIN_TURNS", `:41` sets `MIN_TURNS = 2`, and `:122` exposes `min_turns` on `ExtractionPolicy`; `extract_memories` returns `list[EpisodicEvent]` (`extract.py:276-300`) and reports nothing about why an entry was skipped. The dedup rejection lives in `scripts/agent/memory/ingestion.py:157-171` as a `return` after the exact-hash check, with no decision value.

`SourceType` (`scripts/agent/memory/types.py:13-24`, members `CONVERSATION`, `DECISION`, `RULE`, `FAILURE`):
- Whole-repository occurrences: the definition and its docstring (`:13-17`), the package re-export `scripts/agent/memory/__init__.py:15` (module summary comment "Runtime types (SourceType, EmbeddingResult)"), `:38` (import), `:45` (`__all__`), `memory_api.yaml:227-228`, `agent_11_04...generated.md` (its generated row), and `tests/agent/memory/test_memory_types.py:4,13,15-20` (`TestSourceType`, which asserts only that `SourceType.CONVERSATION == "conversation"`). No production or in-package code imports it.
- It is the retired dual-model taxonomy. The live taxonomy is `EventType` (`enums.py:20-28`: `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, `decision_history`), which `docs/23_agent/agent_11_01_memory-overview-and-modes.md:59` declares as the event type set that "this document owns the taxonomy (ADR-008 Decision Detail #24)". `SourceType`'s `RULE` and `DECISION` have no counterpart in `EventType`, and its `FAILURE` collides with `EventType.FAILURE`'s string value `"failure"`.
- The same retired strings survive as dictionary keys in `DEDUP_THRESHOLDS` (`enums.py:70-76`: `RULE`, `DECISION`, `FAILURE`, `CONVERSATION`), where only `CONVERSATION` is read (`ingestion.py:178`). `memrev003` owns that table.
- `SourceType` is not in the retired-name guard list: `tests/tools/test_removed_memory_surface_scan.py:48-62` `RETIRED_MEMORY_SYMBOLS` names `JsonlMemoryStore`, `MemoryImportResult`, `MemoryEntry`, `MemoryQuery`, `MemoryHit`, `MemoryType`, `UnknownMemoryTypeError`, `MemoryConsistencyError` and others, but not `SourceType`, `RetrievalMode`, or `ExtractionDecision`. So these three were never declared retired; they are simply unconsumed.

Names this review confirms live, and therefore not candidates for removal:
- `EmbeddingErrorKind` and `EmbeddingResult` (`types.py:27-40`) are imported by `scripts/agent/memory/embedding_client.py:18` and eight test modules.
- `EventType`, `ResolutionState`, `RelationType`, `DedupPolicy` (`enums.py:20-44`, `:63-67`) are imported by `models.py:11`, `write_ops.py:16`, `ingestion.py:22`, `mapper.py:18`, `scoring.py:8`, `extract.py:28`.
- `MemorySnippet` is used by `injection.py` and `services.py` (`services.py:17,71-89`), and `MemorySnippet` framing is exercised by `tests/agent/memory/test_injection.py` and `test_snippet_filter.py`.
- `DedupAction` (`enums.py:56-60`) has no reader either, but its fate is bound to the threshold decision, so `memrev003` owns it rather than this issue.

Surface cost of keeping them: three manifest entries with signatures, three generated reference rows, three names inside `memory/__init__.py:__all__` (which `memrev001` notes makes the whole package import eagerly), one pointer docstring in `scripts/agent/shared/enums.py:4` that advertises two names nothing uses, and one test class (`TestSourceType`) whose only assertion is that a `StrEnum` member equals its own string.

## Problem
- Three published names invite readers to build on them: the generated API table lists them as part of the memory contract, and `shared/enums.py:4` points at two of them as canonical sources.
- `RetrievalMode` actively misleads: anyone choosing a retrieval mode from the enum writes `"fts"`, while the code's value is `"fts_only"`, and `last_retrieval_mode` would then carry a value no other memory code produces or compares.
- The unused enum and the two live string vocabularies mean the memory mode cannot be reasoned about from one place, which is the same confusion `memrev005` reports from the diagnostics side.
- `SourceType` preserves retired taxonomy inside a live module, and its string values collide with `EventType`, which is how a future dedup or retention change could accidentally compare two different taxonomies.

## Reason for Change
- Inventory truth: the manifest and the generated reference are the contract surface, and a name with no consumer is inventory noise that every future memory review must re-classify.
- Correctness prevention: removing `RetrievalMode` eliminates the third competing mode vocabulary; keeping it means three overlapping mode sets stay in the package.
- Consistency with ADR-008: `agent_11_01:59` already declares `EventType` the taxonomy owner, so `SourceType` is a leftover of the retired dual model.

## Implementation Intent
Preferred option - delete the three names:
- Delete `RetrievalMode` (`enums.py:12-17`), `ExtractionDecision` (`enums.py:47-53`), and `SourceType` (`types.py:13-24`), plus the `__init__.py` import and `__all__` entries for `SourceType` (`:38`, `:45`) and the module-summary comment at `:15`, and the `TestSourceType` class in `tests/agent/memory/test_memory_types.py:15-20`.
- Remove the three manifest entries (`memory_api.yaml:19-20`, `:39-40`, `:227-228`) and regenerate `docs/23_agent/agent_11_04_memory-module-reference-generated.md`.
- Update `scripts/agent/shared/enums.py:3-5` so the pointer docstring no longer names deleted canonical sources (`mcprev010` edits the same docstring; sequence the two).
- If the mode strings should become typed, introduce one mode type that matches the values the code produces (`"fts_only"`, `"hybrid"`, plus whatever `get_activation_mode()` returns) rather than restoring `RetrievalMode` as it stands. Do that in a separate decision after `memrev001` and `memrev005` land.

Alternative - reserve them explicitly:
- Keep each name and state its reservation in the docstring and in `docs/23_agent/agent_11_03_memory-module-reference.md`, and for `RetrievalMode` either change `retriever.py:276-330` to use the enum or change the enum's members to the values actually produced. A reservation with a member list that the code contradicts is worse than deletion.

Reviewer's lean: delete `SourceType` (retired taxonomy, live collision risk), delete `ExtractionDecision` (no decision values exist to type), and decide `RetrievalMode` together with `memrev001`/`memrev005`, since the mode vocabulary only becomes meaningful once something computes and displays a mode.

Update 2026-12-15: `memrev001` is decided as Option A (wire) and `memrev005` follows it (connect the counters and the mode display), so a computed and displayed mode will exist. The `RetrievalMode` decision is therefore a design step to land with `memrev005` (one typed mode value covering the retriever's strings and `get_activation_mode()`), no longer a deletion-only default. `SourceType` and `ExtractionDecision` stay delete candidates: wiring adds no consumer for either (`extract_memories` reports no skip reasons).

## Target Files or Areas
- `scripts/agent/memory/enums.py` (`:12-17`, `:47-53`)
- `scripts/agent/memory/types.py` (`:13-24`)
- `scripts/agent/memory/__init__.py` (`:15`, `:38`, `:45`)
- `scripts/agent/shared/enums.py` (`:3-5`)
- `registry/manifests/memory_api.yaml` (`:19-20`, `:39-40`, `:227-228`)
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (generated), `docs/23_agent/agent_11_03_memory-module-reference.md` (if it describes the vocabulary)
- `tests/agent/memory/test_memory_types.py` (`:4`, `:13`, `:15-20`)
- Related live vocabulary that must not be touched: `enums.py:20-44`, `:56-67`, `:70-76`, `types.py:27-40`

## Required Changes
- Land the decision per name in one commit that removes the definition, the re-export, the manifest entry, the test that exercises only the deleted name, and the pointer docstring wording, then regenerates the reference table.
- After deletion, `rg -n "RetrievalMode|ExtractionDecision|SourceType" scripts tests registry docs` returns no match except an explicitly historical line (see the historical-line exemption below).
- For `RetrievalMode`: also resolve the duplicate-mode-vocabulary question in the same decision, and record whether `last_retrieval_mode` (`retriever.py:276`) and `get_activation_mode()` (`services.py:48`) stay bare strings or become one typed value.
- If `SourceType` is deleted, state in the commit whether `DEDUP_THRESHOLDS`'s retired-string keys (`enums.py:70-76`) are handled by `memrev003` in a separate commit; this issue does not change that table.

## Constraints
- Do not add these three names to `tests/tools/test_removed_memory_surface_scan.py`'s retired lists without the owner's decision: that guard treats a name as banned everywhere in `scripts`, `config`, `deploy`, and `tools` (`:83-87`, `:134`, `:150`), which is a stronger claim than "currently unconsumed". The scan also has a historical-line exemption (`is_historical_line` at `:150`) that docs edits must respect if the deletion is recorded in `docs/`.
- Do not delete `EmbeddingErrorKind`, `EmbeddingResult`, `MemorySnippet`, `EventType`, `ResolutionState`, `RelationType`, `DedupPolicy`, or `DedupAction` in this issue: the first six are live (Background), and `DedupAction` belongs to `memrev003`.
- Do not change `EventType`'s member values, the `episodic_events` schema, or the retention policy mapping (`config/agent.toml:145`), which are keyed by `EventType` strings.
- Do not touch `last_retrieval_mode`'s current values in a deletion-only commit: `tests/agent/memory/test_memory_retriever.py` asserts the retrieval-mode strings, and the log lines (`retriever.py:297,303,325`) are diagnostics text a separate commit may change.
- `docs/` stays English; `agent_11_04` changes only through regeneration.

## Acceptance Criteria
- `rg -n "RetrievalMode|ExtractionDecision|SourceType" scripts` returns no match after deletion, and `rg -n "RetrievalMode|ExtractionDecision" scripts/agent/shared/enums.py` returns no match.
- The manifest lists no entry whose name has no consumer: re-run the consumer scan (`rg -n "<name>" scripts`) for each remaining `memory_api.yaml` entry and record the result in the procedure.
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` no longer prints rows for the deleted names, and it is byte-identical to a fresh `uv run python tools/generate_reference_table.py --manifests` run.
- `uv run pytest tests/agent/memory -q tests/tools/test_removed_memory_surface_scan.py -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_docstrings.py` stay green.

## Testing Expectations
- Delete `TestSourceType` together with the name; leaving a test that imports a deleted symbol is a build break, and leaving an empty test module is a lint failure.
- Before deletion, run the whole memory suite and confirm no test fails for a reason connected to these three names: today only `test_memory_types.py` touches `SourceType`, and no test touches the two enums, so a failure would mean a hidden consumer the scan missed.
- After a `RetrievalMode` typing decision (not this issue's deletion), add a test asserting every value `last_retrieval_mode` can hold is a member of the chosen mode type, so the three-vocabulary problem cannot return.

## Documentation Impact
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md`: three rows disappear after regeneration.
- `docs/23_agent/agent_11_03_memory-module-reference.md`: verify with `rg -n "RetrievalMode|ExtractionDecision|SourceType"` before editing; the current page does not name them, so the expected change is none.
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md:75-88` and `agent_08_03_configuration-tools-memory.md:56-63` describe the four mode labels as strings the facade produces; if the mode-vocabulary decision changes those strings, those pages change with it. If only the unused enum is deleted, they stay as they are.
- Applies under the `docs/00_index.md` task-scope mapping for the memory module-reference pages.

## Out of Scope
- `DedupAction` and the `DEDUP_THRESHOLDS` key set (`memrev003`).
- The module merge that moves these files (`memrev009`): this issue decides which names survive the merge.
- The `/stats` mode display and the four-label diagnostics surface (`memrev005`).
- The wiring decision (`memrev001`).
- Retiring the JSONL memory surface and its already-guarded names, tracked under SHARED-003 and `amem008`.

## Dependencies
- Should land before `memrev009`'s Merge 2: merging `enums.py`, `exceptions.py`, and `types.py` into one vocabulary module is cheaper when two of the merged files' names are already deleted, and it prevents the merged file from carrying deleted vocabulary into a new manifest layout.
- `mcprev010` edits `scripts/agent/shared/enums.py`, whose pointer docstring (`:4`) this issue must also update; sequence the two so the docstring is rewritten once.
- `memrev003` owns `DedupAction` and `DEDUP_THRESHOLDS`; this issue must not delete or re-key them.
- `memrev001` (decided Option A, 2026-12-15) and `memrev005` (follows it) make a typed mode value needed; the `RetrievalMode` half of this decision is sequenced with `memrev005`, not deleted ahead of it. The `SourceType`/`ExtractionDecision` half has no such dependency.

## Unresolved Questions
- Whether the three names are deliberately reserved for planned work (mode reporting, extraction decision logging, multi-source memory) or are leftovers of the retired dual-model layer: `不明`. No ADR, docs line, manifest comment, or done issue records a reservation.
- Whether `RetrievalMode` should be repaired to match the code's strings (`"fts_only"`, `"hybrid"`, `"unknown"`) or deleted in favour of one mode type designed alongside `memrev005`: `不明`.
- Whether deleting `SourceType` requires adding it to `RETIRED_MEMORY_SYMBOLS` so a future contributor cannot reintroduce it: `不明`, and the reviewer deliberately left this out of the proposed change (Constraints).
- Whether `docs/` should record that these names existed (and how the `is_historical_line` exemption at `tests/tools/test_removed_memory_surface_scan.py:150` treats such a note): `不明`.

## AI Implementation Instruction
Scan each name before touching it: `rg -n "<name>" scripts tests docs registry tools` and record every hit in the procedure, because a hidden consumer is the only way this cleanup breaks. Delete `SourceType` and `ExtractionDecision` first (both have no live consumer and no competing live vocabulary), then handle `RetrievalMode` last and do not repair its member list while deleting the enum - either repair it in a separate decision that also types `last_retrieval_mode`, or delete it. Regenerate `agent_11_04` after the manifest edits and confirm the generated file matches a fresh generator run rather than trusting a hand-edit. Do not add these names to the retired-name guard list unless the owner explicitly asks for that stronger claim.

## Traceability
- Finding: published vocabulary without consumers, plus a mode enum that disagrees with the strings the code produces.
- Evidence: `scripts/agent/memory/enums.py:12-17,47-53`; `scripts/agent/memory/types.py:13-24`; `scripts/agent/memory/__init__.py:15,38,45`; `scripts/agent/memory/retriever.py:276,297-330`; `scripts/agent/memory/services.py:48-60`; `scripts/agent/memory/extract.py:15,41,122`; `scripts/agent/memory/ingestion.py:157-171`; `scripts/agent/shared/enums.py:3-5`; `registry/manifests/memory_api.yaml:19-20,39-40,227-228`; `docs/23_agent/agent_11_04_memory-module-reference-generated.md:44,48`; `tests/agent/memory/test_memory_types.py:4,13,15-20`; `tests/tools/test_removed_memory_surface_scan.py:48-62,83-87,134,150`.
- Docs claims involved: `docs/23_agent/agent_11_01_memory-overview-and-modes.md:59,75-88`; `agent_08_03_configuration-tools-memory.md:56-63`.
- Related done work: `amem008_legacy-memory-removal`, `amem003` (canonical taxonomy), `memc002`, ADR-008 Decision Detail #24, SHARED-003.
- Related open issues: `memrev001`, `memrev003`, `memrev005`, `memrev009`, `mcprev010`.

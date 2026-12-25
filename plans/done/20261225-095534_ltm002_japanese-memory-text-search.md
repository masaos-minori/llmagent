## Goal
- A Japanese word inside a stored sentence is found by memory full-text search, without changing the session database schema or losing any stored row.

## Priority
High

## Scope
- **In-Scope**: segmentation of Japanese text for the memory FTS index and query; a rebuild command for the existing index; tests; documentation.
- **Out-of-Scope**: embedding model and vector search; the FTS tokenizer declaration and any DDL; RAG FTS; ranking weights and relevance thresholds (ltm007).
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD, so no ordering applies. The Issue's ADR-009 reference is a design input, not an ordering dependency. Compatible with ltm001 (same retriever module, different class); implement ltm001 first because it is a narrower defect fix.

## Background
Filed from a review at `fb87250b3`. Re-verified at HEAD: both FTS tables still use `unicode61`, and `build_fts_query` splits only with `\w+`.

Reproduced on an in-memory FTS5 table (SQLite 3.53.4): a sentence containing the word for timeout returns 0 rows for that word with `unicode61`. `trigram` finds it, but returns 0 rows for the two-character words for "connection" and "cause".

## Problem
An unsegmented Japanese run is one token, so only an exact whole-run match succeeds. In FTS-only mode Japanese memories are effectively unreachable.

## Reason for Change
The operator works in Japanese, so most stored content is affected.

## Implementation Intent
Follow the separation decided for RAG full-text search (ADR-009): index Sudachi-segmented text and keep the canonical text unchanged. `episodic_events_fts` stores its own copy of the text, so writing segmented text into it needs no DDL change.

## Requirements
- `REQ-001`: the text written to `episodic_events_fts` (`content`, `summary`) MUST be segmented: each Japanese run is replaced by Sudachi normalized forms of split mode C, followed by the split mode A parts that differ. All other characters stay unchanged. `episodic_events` MUST keep the original text.
- `REQ-002`: the query MUST apply the same segmentation and keep only content words (nouns, verbs, adjectives, adjectival nouns), without a small stop list of light words. Non-Japanese tokens stay as today.
- `REQ-003`: a two-character Japanese term MUST be found when Sudachi yields it as a word in mode C or A, and returns nothing otherwise. A query with no content word returns no lexical hit.
- `REQ-004`: a segmentation failure MUST NOT block a write or a retrieval: the raw text is used and a warning is logged. Input longer than the Sudachi limit is segmented in pieces.
- `REQ-005`: `/session memory-rebuild-fts` MUST rebuild the memory FTS index from `episodic_events` in one write transaction, report success only after the FTS row count equals the event count, and change no other table.
- `REQ-006`: the documentation MUST record the tokenization decision, the two-character behaviour, and the rebuild step.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/fts_text.py` | Create the module that builds the index text and the query terms with a lazily loaded Sudachi tokenizer. | Index and query must share one segmentation rule. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2`, `AC-4` | No memory module segments text; `scripts/rag/repository.py` `_SudachiTokenizer` belongs to the RAG layer; `.importlinter` allows `agent` to use `shared.runtime_paths` (checked in Step 3) | `tests/agent/memory/test_fts_text.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify `build_fts_query`: take the tokens from the new query-term function. | `\w+` returns a whole Japanese run as one term. | `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `scripts/agent/memory/retriever.py` `build_fts_query`, `re.findall(r"\w+", text)` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_fts_text.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Modify the FTS insert to store segmented text, and add `rebuild_fts_index` with its result type. | This module is the only writer of the memory FTS rows. | `REQ-001`, `REQ-005` / `AC-1`, `AC-5` | `scripts/agent/memory/write_ops.py` `_EPISODIC_FTS_INSERT_SQL`, `_insert_event` (checked in Step 2) | `tests/agent/memory/test_fts_text.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the `_cmd_session` route table: add `memory-rebuild-fts` as a `rebuild` job on the session store. | Existing rows need a rebuild path. | `REQ-005` / `AC-5` | `scripts/agent/commands/cmd_session.py` `routes`, `"rag-rebuild-fts"` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify the `/session` subcommand list: add `memory-rebuild-fts`. | The dispatcher and help list read it. | `REQ-005` / `AC-5` | `scripts/agent/commands/command_defs_list.py` `SubcommandSpec("rag-rebuild-fts", ...)` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/memory/test_fts_text.py` | Create regression tests for segmentation, save-then-search, fallback and rebuild on a temporary database. | No test stores Japanese memories. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` / `AC-1`, `AC-2`, `AC-4`, `AC-5` | `tests/agent/memory/` has no such module (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: add dispatch and result cases for `memory-rebuild-fts`. | The new route needs a pin. | `REQ-005` / `AC-5` | `tests/agent/commands/test_agent_cmd_session.py` section `/session rag-rebuild-fts` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the FTS5 section: segmented index and query, two-character behaviour, rebuild. | It describes the FTS index without segmentation. | `REQ-006` / `AC-6` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` `### FTS5 (Full-Text Search)` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the Session DB subcommand table and the off-loop list: add the command. | They enumerate the subcommands. | `REQ-006` / `AC-6` | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` row `/session rag-rebuild-fts` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | Modify the statement that memory has no user-facing rebuild operation. | The new command makes the statement false. | `REQ-006` / `AC-6` | `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` "no user-facing add, list, search, pin, delete, prune, or rebuild operation" (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | FTS declaration; unchanged. | `REQ-001` |
| `scripts/shared/schema_fingerprint.py` | An FTS5 definition change refuses existing databases, which rules out `trigram`. | `REQ-001` |
| `scripts/rag/repository.py` | Existing Sudachi query pattern to follow; unchanged. | `REQ-002` |
| `scripts/shared/runtime_paths.py` | `resolve_sudachi_dict_path`. | `REQ-001` |
| `scripts/agent/commands/maintenance_job_runner.py` | Reads `interrupted` and `verified` from a job result. | `REQ-005` |
| `scripts/db/episodic_retention.py` | Deletes FTS rows by `event_id`; unaffected. | `REQ-001` |
| `scripts/db/session_consistency.py` | Counts FTS rows; unaffected. | `REQ-005` |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | The separation principle followed. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): a Japanese word inside a saved sentence is returned by an FTS-only search; the stored `content` is byte-identical to the input.
- `AC-2` (`REQ-003`): the two-character words for "connection" and "cause" are found; a fragment that Sudachi does not yield as a word returns nothing.
- `AC-3` (`REQ-002`): the existing English query tests pass unchanged.
- `AC-4` (`REQ-004`): with a tokenizer that raises, the event is saved and searchable by its raw tokens; a 60000-character Japanese text is indexed.
- `AC-5` (`REQ-005`): after a rebuild of rows indexed unsegmented, `AC-1` holds, `episodic_events` is unchanged, and a second run yields the same result.
- `AC-6` (`REQ-006`): the three pages describe the behaviour and the documentation gates pass.

## Tests
- `tests/agent/memory/test_fts_text.py` (`REQ-001`..`REQ-005`): mixed Japanese and English text; half-width katakana; a compound part; particles only; tokenizer failure; over-limit input; rebuild twice; cancelled rebuild leaves the old index.
- `tests/agent/commands/test_agent_cmd_session.py` (`REQ-005`): dispatch, job result, refusal of an extra argument.

## Documentation Impact
Three pages under `docs/23_agent/` (`REQ-006`). No ADR: the change touches derived data only and is reversible by a rebuild.

## Assumptions
- Decision D-1 (tokenization): Sudachi segmentation, not `trigram`. Reasons: `trigram` changes the FTS5 definition, so every existing `session.sqlite` is refused and recreated (ADR-020 DD-09), which destroys sessions and memory; it also misses the two-character words that are common in Japanese. Segmentation needs no DDL change.
- Decision D-2 (rebuild trigger): an explicit operator command, not a startup rebuild. A startup rebuild needs a marker the schema does not have, and costs time on every start. The command changes derived data only.
- Decision D-3 (before the rebuild): rows saved earlier stay searchable only by English tokens and exact whole runs. This is a temporary state that the deploy hand-off removes.
- Sudachi load time was 24 ms and segmentation of 1160 characters 1.5 ms on this host.

- Overlap judgments (compatible, separate sections or entries): ltm001 (retriever module and memory search page), cmdrm001 (subcommand list and command page: it removes other commands), sess006 (command page: purge row), sess002 and taudit002 (command test module).- Adversarial verification (2026-12-25): no counter-evidence; `sudachipy` is already a project dependency.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the compiled agent binary loads the external Sudachi dictionary. | No build was run. | The deploy hand-off runs one Japanese search on the deployed agent; `REQ-004` keeps retrieval working if it fails. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/fts_text.py` | Create | Medium: index and query of memory search | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: injection retrieval | 11 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | Medium: every memory write | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low: one new route | 18 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low: one new subcommand | 12 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_fts_text.py` | Create | Low: test only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: test only | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low: documentation | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | Modify | Low: documentation | 4 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: more than 3 files and a new public subcommand.

- Module `agent/memory/fts_text.py`: `index_text(text) -> str` and `query_terms(text) -> list[str]`. A Japanese run is matched by one character class (hiragana, katakana, half-width katakana, CJK ideographs, iteration and closing marks). Only those runs go to Sudachi, because `normalized_form` rewrites English words ("server" becomes katakana).
- Stop list for queries: the normalized forms of "do", "be", "exist", "become", "good", "thing" (both spellings of "thing").
- A run is cut into pieces of at most 4000 characters before tokenization (the Sudachi limit is 49149 bytes).
- `build_fts_query` keeps its column scoping and quoting; only the token source changes.
- `rebuild_fts_index(db_config, stop)` runs `BEGIN IMMEDIATE`, deletes all FTS rows, reinserts every event in batches, commits, then counts. An interrupted run rolls back.
- ltm004 changes the text of `summary` for new events only; the rebuild reads whatever is stored.

Verification (throwaway script under the session scratchpad): the two-character words, a compound part, "DB" plus a Japanese word, and a conjugated verb matched; particle-only input yielded no term; a fragment that is not a word matched nothing.

Persisted-schema checklist: no DDL or fingerprint change (item 2 does not apply); FTS rows are derived data (item 7: old rows are rebuilt, nothing is deleted from the canonical table).

Predictable fallout: all target modules are far below the 32768-byte gate. No tool or inventory count changes.

## Implementation steps
1. **Phase 1: Segmentation and index**
   - [ ] Create `scripts/agent/memory/fts_text.py` (`REQ-001`..`REQ-004`).
   - [ ] Update `scripts/agent/memory/retriever.py` (`REQ-002`, `REQ-003`) and `scripts/agent/memory/write_ops.py` (`REQ-001`, `REQ-005`).
2. **Phase 2: Command**
   - [ ] Add the route to `scripts/agent/commands/cmd_session.py` and `scripts/agent/commands/command_defs_list.py` (`REQ-005`).
3. **Phase 3: Tests**
   - [ ] Create `tests/agent/memory/test_fts_text.py` and update `tests/agent/commands/test_agent_cmd_session.py`; confirm the Japanese search case fails before Phase 1.
4. **Phase 4: Documentation**
   - [ ] Update `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` and `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` (`REQ-006`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision. After deploy, run `/session memory-rebuild-fts` once and one Japanese search.

### Release units
**Unit**: segmentation | **Phases**: 1, 2, 3 | **Reason**: the index change without the rebuild command and tests leaves existing rows unmatched and unverified.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/test_fts_text.py` | Integration (temporary database) | `uv run pytest tests/agent/memory` | pass | Failure reproduced by script; 360 passed before the change |
| `tests/agent/commands/test_agent_cmd_session.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_defs.py` | pass | Not run: no source change at plan time |
| `scripts/agent/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | `lint-imports`: 10 contracts kept |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: the rebuild holds the session write lock while it segments every event. → **Mitigation**: it is an operator command run when idle; about 1.5 ms per 1000 characters; retention bounds the row count.
- **Risk**: more query terms add lexical noise in Japanese. → **Mitigation**: content-word filter and stop list; ltm007 adds a relevance cutoff.
- **Risk**: a Sudachi dictionary update changes normalized forms. → **Mitigation**: the rebuild command re-derives the index.
- **Risk**: a missing dictionary silently degrades search. → **Mitigation**: a warning is logged on each failure; the post-deploy search check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Segmentation and index | In Progress | — | — |  |
| 2 | Command | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123336_01_scripts_agent_memory_fts_text.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123336_02_scripts_agent_memory_retriever.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123336_03_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123336_04_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123336_05_scripts_agent_commands_command_defs_list.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123336_06_tests_agent_memory_test_fts_text.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123336_07_tests_agent_commands_test_agent_cmd_session.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123336_08_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123336_09_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123336_10_docs_23_agent_agent_07_10_cli-and-commands-slash-commands-memory-other.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211814_ltm002_japanese-memory-text-search.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-095534
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `scripts/agent/memory/fts_text.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`, `tests/agent/memory/test_fts_text.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/memory/fts_text.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/memory/fts_text.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_fts_text.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `scripts/agent/memory/fts_text.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-004 | Step 3 evidence: Sudachi input limit | `scripts/agent/memory/fts_text.py` | 1 | AC-1, AC-2, AC-4 | `tests/agent/memory/test_fts_text.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_fts_text.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-001 | Implementation Intent | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-5 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/memory/write_ops.py` | 1 | AC-1, AC-5 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/commands/cmd_session.py` | 2 | AC-5 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-005 | Required Changes | `scripts/agent/commands/command_defs_list.py` | 2 | AC-5 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-001 | Implementation Intent | `tests/agent/memory/test_fts_text.py` | 3 | AC-1, AC-2, AC-4, AC-5 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/memory/test_fts_text.py` | 3 | AC-1, AC-2, AC-4, AC-5 | `tests/agent/memory/test_fts_text.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_fts_text.py` | 3 | AC-1, AC-2, AC-4, AC-5 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-004 | Step 3 evidence: Sudachi input limit | `tests/agent/memory/test_fts_text.py` | 3 | AC-1, AC-2, AC-4, AC-5 | `tests/agent/memory/test_fts_text.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes | `tests/agent/memory/test_fts_text.py` | 3 | AC-1, AC-2, AC-4, AC-5 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-005 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-5 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123336 -->

## Goal
- Make the crawler's own prose say what the code does, and remove the two validation paths that cannot be reached or are not called, keeping one entry-shape rule with one owner.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/crawler.py`: the three stale claims in the module docstring (accepted `--lang` values, the artifact filename, the payload field list) and the same stale filename in the argparse description.
  - `scripts/rag/ingestion/crawler_utils.py`: delete the two unreachable post-coercion `isinstance` guards in `parse_target_urls`; merge the entry-shape check of `parse_target_urls` and `parse_targets_file` into one private helper that takes an origin label; delete `host_is_public` (Option B, taken on verified grounds).
  - New `tests/rag/ingestion/test_crawler_cli_claims.py`: the CLI and the hint whitelist agree, the entry-shape rejection fires before the scheme and lang rejections, and each entry message names its origin.
  - `docs/21_rag/rag_01_system_overview.md`: the two artifact-name rows gain the `-hash8` segment that the writer produces (the claim crawlrev007 handed here).
  - `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: the stale `ingester.toml` claim about which file `parse_target_urls` parses (verified at the evidence revision); the entry-shape description is read back against the merged helper.
- **Out-of-Scope**: the accepted-language constants and the CLI `choices` derivation (crawlrev002); the `rag_db_path` startup guard's behavior and the empty `(see)` citation (crawlrev006, which already resolves the citation by removing it — this Plan does not re-edit that docstring); the artifact filename itself and the payload write path (crawlrev007); the `file://` predicate sites (ingestrev004); `resolve_and_classify` and `pinned_url`; `_ip_is_public`; `chunk_splitter.py`'s `min_chunk` validation; `ruff` rule selection.
- **Dependencies**: pairs with crawlrev002 on the `--lang` claim and with crawlrev007 on the artifact name; pairs with crawlrev006 on the `(see)` citation, which crawlrev006's Frozen plan already resolves, so this Plan reads it back instead of editing it. The new agreement test is green before and after crawlrev002, so the ordering is convenience, not dependency. No dependency on config files, `scripts/db/`, or `scripts/mcp_servers/`.

## Background
`scripts/rag/ingestion/crawler.py` is the CLI entry point. Its module docstring makes three factual claims; all three are stale at the evidence revision, and its argparse description repeats one of them:
- the docstring names `--lang` as `{en,ja}` while `main()`'s parser accepts `en`, `ja`, `auto`;
- the docstring writes the artifact name without the `-hash8` segment and the argparse description writes it without `-hash8`, while `CrawlPersister.make_crawl_filepath` produces `yyyymmddhhmmss-{slug}-{hash8}.json`;
- the docstring lists eight payload fields while `pipeline_utils.CrawlJsonPayload` is a strict TypedDict of twelve, the four unlisted ones being `schema_version`, `artifact_type`, `created_by`, `generation_id`.

Step 2 corrections to the Issue's wording:
- `test_crawl_persister_lang.py` pins filename *uniqueness* (`test_long_prefix_urls_produce_distinct_paths`), not the name pattern as text. The constraint that the filename must not change is still correct; the stated pin is weaker than described.
- `test_crawler_config_validation.py` does not assert an entry-shape message; its assertion near the cited line is the missing-required-keys message. No test asserts any entry-shape message today, so the merge's wording change is unpinned today — which is why this Plan writes the pins first.
- `ruff --select B015,B018,F841` reports nothing on `crawler_utils.py`, so the Issue's suggested proof for the dead guards does not work. The working proof is the recorded experiment: passing `[123, "en"]` through `parse_target_urls` raises `Invalid URL in target_urls: '123'`, i.e. the message names the URL, never the type, because `str()` coercion makes the following `isinstance(..., str)` always true.
- `TestHostIsPublicPolicy` has eight test methods (nine assertions), not nine tests, and the class is named `TestHostIsPublicPolicy`. Of those eight, `test_hop_without_host_refused_without_dns` asserts `HttpFetcher._hop_policy` through the live address policy, not `host_is_public`, so it stays when the function is deleted. Seven tests are deleted.
- `uv run mypy scripts` is green at 508 source files, not 516; the file count does not change in this Plan.
- The `tests/` baseline at the evidence revision: `tests/rag` 1112 collected, `tests/rag/ingestion` 530 collected, `test_crawler_redirects.py` 25 passed. Step 3a re-measure at `5e8a0d425`: the baseline counts above were restated (the redirects file grew from 23 to 25 tests when crawlrev001 landed, so the deletion delta reads 25 to 18); the claims, the guards, `host_is_public`, the docs rows and the fixture docstring were re-read against the current sources and still hold.
- `check_docs_consistency.py --domain rag` and `check_canonical_source_conflicts.py` are green today, so neither tool currently sees the artifact-name mismatch; the alignment is a manual correction, and the gates are re-run after it.
- `host_is_public`'s only consumers are its tests (`tools/scan_change_consumers.py --seed host_is_public`: one definition candidate in `scripts/`, eleven test candidates including the `tests/conftest.py` fixture docstring). Git history answers the Issue's first Unknown: commit `e90bf8968` (ragrem008, "apply the network policy to the crawler fetch path") replaced its only production call with `resolve_and_classify`, so it is superseded residue, not a supported API. `_ip_is_public` is used by `resolve_and_classify` and stays.
- Git history also answers the second Unknown: the `(see)` citation read `(see crawl003)` and lost its plan identifier in commit `f36c64236` ("strip provenance and plan-identifier comments"). It pointed at a plan identifier, not at a document.
- The scheme asymmetry the Issue lists as unresolved is recorded as intended in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: the two entry parsers differ in accepted schemes by input source. That document is also where the entry-parser prose lives, so it is a target row here rather than a read-back-only row, and its `ingester.toml` claim is stale (the crawler reads `config/crawler.toml`).
- `check_docstrings.py` is green at the evidence revision with `scripts/rag/ingestion/crawler.py` absent from `tools/check_docstrings_baseline.txt`. The file passes only because its prose contains the em-dash the checker treats as the separator; the rewrite must stay in separator form, otherwise the baseline gains a row for a file that is clean today.
- `pyproject.toml`'s coverage `omit` list includes `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/crawler_utils.py`, so `diff-cover` can measure only the test-file row in this Plan.

## Problem
- The file's own contract text is the first thing a reader sees, and three of its claims are wrong, one of them in text users execute (`--help`).
- Two different names for one artifact are in circulation: the docstring's form, the argparse description's form, the writer's form, and two documentation pages that carry the two incomplete forms.
- The entry-shape rules exist twice with two message families, so an operator sees different wording for the same malformed entry depending on whether it came from `config/crawler.toml` or a `--targets-file`, and a shape fix must be made in both places.
- Two guards in `parse_target_urls` can never fire: they test the type of a value that `str()` produced one line earlier. They read like a type-validation layer, and the message they carry promises type rejection the code does not perform.
- `host_is_public` is 30 lines of async DNS logic with eight tests and no production caller; its own docstring states that the fetch path does not call it. Its resolver-and-fail-closed body is a second copy of what `resolve_and_classify` does.
- The entry-shape messages are asserted by no test, so the merge has no current safety net.

## Reason for Change
- crawlrev007's `Documentation Impact` explicitly hands the artifact-name prose to this Plan, so the claim and the write path keep one owner each.
- crawlrev002 owns the hint-domain definition; the `{en,ja}` text is that finding's documentation face and must be corrected in step with it.
- The stale-contract class is what this review filed for other allocations; the crawler's version is worse because two of the three claims are executable text.
- Deleting `host_is_public` is the only way to give the address judgment one owner; the file is otherwise a maintained copy of a superseded implementation.

## Implementation Intent
Order: pins first, prose second, deletions third, merges last.
1. Write `tests/rag/ingestion/test_crawler_cli_claims.py` against the current code — the CLI help must agree with the hint whitelist, the entry-shape rejection must fire before the scheme and lang rejections, and each entry message must name its origin. Run green; record the `[123, "en"]` experiment as the dead-guard proof.
2. Fix the three docstring claims and the argparse description, keeping the docstring in separator form, and run the suite: nothing in the suite asserts docstring text, so the suite must not move.
3. Delete the two unreachable guards, re-run `tests/rag/ingestion/test_crawler_config_validation.py`.
4. Merge the entry-shape check into one private helper with an origin label; the accepted-scheme sets and the lang messages stay per path.
5. Delete `host_is_public` with its seven tests in its own commit, update the `tests/conftest.py` fixture docstring, and record the test-count delta (`test_crawler_redirects.py` 25 to 18).
6. Align the two documentation pages plus the one stale claim in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`, then run the docs gates and the gate set.

Recommendations taken: drop the payload field list and cite `pipeline_utils.CrawlJsonPayload` as the authority (a docstring that duplicates a `TypedDict` is a second copy of a contract); do not make type rejection "real", because adding it would change which rejection fires first for a non-string entry, which the Issue's own constraint forbids; take Option B for `host_is_public`.

## Requirements
- `REQ-001`: `scripts/rag/ingestion/crawler.py`'s module docstring states the accepted `--lang` values as the parser accepts them, states one artifact name that includes the `-hash8` segment, and replaces the eight-field list with a reference to `pipeline_utils.CrawlJsonPayload` as the payload authority. The rewritten docstring keeps an em-dash separator so `check_docstrings.py` stays green without a new baseline row.
- `REQ-002`: the argparse description uses the same artifact name as the docstring. The CLI surface is unchanged: `--url`, `--targets-file`, `--lang`, the same defaults (`default="en"`, `nargs="+"`), and the same mutual-exclusion error.
- `REQ-003`: the entry-shape rule has one owner in `scripts/rag/ingestion/crawler_utils.py`: one private helper that takes the entry and an origin label (`target_urls` for the config path, `targets-file entry [{i}]` for the file path) and is called by both entry parsers. The rejection order does not change (shape, then scheme, then lang), and the messages still name the entry's origin. The accepted-scheme sets stay per path, so `file://` remains accepted only on the `--targets-file` path.
- `REQ-004`: the two post-coercion `isinstance` guards in `parse_target_urls` are deleted with the message that promised type rejection. Type coercion by `str()` stays the actual policy, and no new type check is added.
- `REQ-005`: `host_is_public` is deleted. Its seven tests that call it are deleted; `test_hop_without_host_refused_without_dns` stays because it asserts `HttpFetcher._hop_policy` through the live address policy; the import line in `tests/rag/ingestion/test_crawler_redirects.py` is trimmed; the `stub_dns` fixture docstring in `tests/conftest.py` names only `resolve_and_classify`. `_ip_is_public` is not touched.
- `REQ-006`: `tests/rag/ingestion/test_crawler_cli_claims.py` pins the CLI/hint agreement, the entry-shape-first rejection order, and the origin naming in both message families; it is written before any of the changes and runs green across them.
- `REQ-007`: `docs/21_rag/rag_01_system_overview.md`'s two artifact-name rows carry the `-hash8` segment; `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`'s entry-parser paragraph names `crawler.toml` rather than `ingester.toml`. The two docs that describe CLI values and error handling are read back and confirmed, not edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler.py` | Modify | Module docstring claims corrected (lang set, artifact name, payload field list replaced by a reference) and the argparse description aligned | REQ-001, REQ-002; AC-1, AC-2, AC-3 | Three claims verified against `main()`'s parser and `CrawlJsonPayload` (twelve keys, four unlisted); the file is absent from `tools/check_docstrings_baseline.txt` today and passes the separator rule through its prose em-dash, so the rewrite must keep a separator; coverage-omitted in `pyproject.toml` | `tests/rag/ingestion/test_crawler_cli_claims.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | One entry-shape helper with an origin label replaces the two shape checks; the two unreachable post-coercion guards are deleted; `host_is_public` is deleted | REQ-003, REQ-004, REQ-005; AC-4, AC-5, AC-6 | Both shape checks verified reachable; the two guards after `str()` are verified unreachable by the recorded experiment (`Invalid URL in target_urls: '123'`); `ruff --select B015,B018,F841` reports nothing on this module, so the Issue's suggested proof is not available; `host_is_public` consumer scan: one definition in `scripts/`, eleven test candidates; `_ip_is_public` is used by `resolve_and_classify`, so it stays; `asyncio` and `socket` remain used by `resolve_and_classify`, so no import becomes unused; `vulture --min-confidence 80` reports nothing here, which is why a public uncalled function survives the dead-code gate; crawlrev002 and crawlrev011 add different symbols in the same module | `tests/rag/ingestion/test_crawler_cli_claims.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |
| `tests/rag/ingestion/test_crawler_cli_claims.py` | New (create) | Pins for the CLI/hint agreement, the entry-shape rejection order, and origin naming, written before the changes | REQ-006; AC-4, AC-6, AC-7 | No test asserts help text or entry-shape messages today; `test_crawler_config_validation.py` asserts the missing-keys message, not an entry message (correction to the Issue); changed lines must meet the `rules/toolchain.md` §7 `diff-cover` threshold of 90% | itself | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Delete the seven tests that call `host_is_public` and trim its import; keep `test_hop_without_host_refused_without_dns` | REQ-005; AC-5, AC-8 | `TestHostIsPublicPolicy` has eight methods (nine assertions); one of them asserts `HttpFetcher._hop_policy`, not the deleted function; file baseline 25 passed at the evidence revision; this is the only characterization file this Plan edits, justified because the function's only consumers are these tests | this file, before and after the deletion, with the count delta recorded | Verified |
| `tests/conftest.py` | Modify | The `stub_dns` fixture docstring names `host_is_public` as a consumer; after the deletion it names only `resolve_and_classify` | REQ-005; AC-5 | Verified fixture docstring text; `stub_dns` is used by six test modules besides the fixture's own test | `tests/rag/ingestion/test_stub_dns_fixture.py` | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify | The two artifact-name rows gain the `-hash8` segment that the writer produces | REQ-007; AC-2, AC-9 | Verified: both rows omit `-hash8` while `make_crawl_filepath` produces it; crawlrev007 keeps the format and hands the prose here | `uv run python tools/check_docs_consistency.py --domain rag` | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | The entry-parser paragraph names the config file the crawler reads (`crawler.toml`), not `ingester.toml`; the paragraph is read back against the merged shape helper | REQ-003, REQ-007; AC-6, AC-9 | Verified stale claim; the same paragraph records the accepted-scheme asymmetry as intended, which is why REQ-003 keeps the scheme sets per path | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | `CrawlJsonPayload` is the payload authority the docstring must reference; twelve keys, all mandatory | REQ-001 |
| `scripts/rag/ingestion/crawl_persister.py` | `make_crawl_filepath` is the surviving name shape; read only to match the prose, no code change | REQ-002, REQ-007 |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Must stay green after the guard deletion; it asserts the missing-keys message, not an entry-shape message | REQ-004, AC-8 |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Asserts `unsupported URL scheme` and `unsupported lang` for the targets-file path; the merge must keep both messages and the rejection order | REQ-003, AC-6 |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Pins the address policy; must not be touched, and confirms `resolve_and_classify` is the only judgment that decides whether a request is made | REQ-005, Constraints |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Pins filename uniqueness; confirms the filename itself is unchanged here | REQ-002, Constraints |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Read-back only: already states `--lang auto` and the address policy; no row names `host_is_public` | REQ-001, AC-9 |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Read-back only: keeps the `target_urls` shape description; no quoted error text | REQ-003, AC-9 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Read-back only: has no `host_is_public` row, so Option B needs no removal | REQ-005, AC-9 |
| `pyproject.toml` | Coverage `omit` lists the two source rows, so `diff-cover` measures only the test row | Validation plan |
| `tools/check_docstrings_baseline.txt` | Read-back only: `scripts/rag/ingestion/crawler.py` has no row today, so the rewritten docstring must satisfy the separator rule rather than inherit a grandfathered row | REQ-001, AC-9 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "\{en,ja\}" scripts/rag/ingestion/crawler.py` returns no hit, and the docstring's accepted-language statement equals the parser's accepted set. The `--help` output and the docstring's claims are diffed in the review record.
- `AC-2` (REQ-001, REQ-002): one artifact name exists in the prose, in the docstring, in the argparse description, and in the two documentation rows, and it includes `-hash8`; `rg -c "schema_version|artifact_type|created_by|generation_id" scripts/rag/ingestion/crawler.py` reports zero (the field list is replaced by the reference). `test_long_prefix_urls_produce_distinct_paths` passes unmodified, proving the filename itself did not change.
- `AC-3` (REQ-002): `--help` still lists exactly `--url`, `--lang`, `--targets-file`, `--help` with `default: en` and `nargs="+"` behavior, and the mutual-exclusion test passes unmodified.
- `AC-4` (REQ-004): `rg -n "isinstance\(url_raw|isinstance\(lang_raw" scripts/rag/ingestion` returns no hit, and the recorded experiment output (`Invalid URL in target_urls: '123'`) is in the deletion commit message as the proof that the guards were unreachable.
- `AC-5` (REQ-005): `host_is_public` exists nowhere in `scripts/` or `tests/`; `_ip_is_public` still has its definition and its `resolve_and_classify` use; `uv run mypy scripts` is green at 508 source files; the test-count delta for `tests/rag/ingestion/test_crawler_redirects.py` (25 to 18) is recorded in the commit message.
- `AC-6` (REQ-003): one entry-shape validator exists in `scripts/rag/ingestion/crawler_utils.py`, both origin labels still appear in its messages, `file://` is still accepted only on the targets-file path, and the rejection order is shape, then scheme, then lang.
- `AC-7` (REQ-006): the three pins in `tests/rag/ingestion/test_crawler_cli_claims.py` run green before any change, and each fails under its recorded mutation check.
- `AC-8` (REQ-004, REQ-005, REQ-006): `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` and `tests/rag/ingestion/test_crawler_targets_file.py -q` are green after the guard deletion and after the merge; `uv run pytest tests/rag/ingestion -q` is green (530 minus the seven deleted tests plus the added tests); `uv run pytest tests/rag -q` passes the existing suite unmodified apart from the recorded deletion.
- `AC-9` (REQ-001, REQ-007): `uv run python tools/check_docstrings.py` is green with no row for `scripts/rag/ingestion/crawler.py`; `uv run python tools/fix_docstring_paths.py --dry-run` reports nothing; the docs gates run for the two changed docs files (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain rag`) and `check_canonical_source_conflicts.py` and `check_canonical_document_prose.py` are green; `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `PYTHONPATH=scripts uv run lint-imports` (10 kept contracts), `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/check_module_size.py` are green.

## Tests
- `REQ-006` (pins written first, run green against the current code, in `tests/rag/ingestion/test_crawler_cli_claims.py`):
  - The CLI and the hint whitelist agree: the `--lang` choices rendered by `--help` equal the hint domain, asserted through the set rather than the rendered order so it stays green whether `choices` is a literal or derived from `_VALID_HINT_LANGS` (crawlrev002's decision).
  - Entry shape is rejected before scheme and lang: an entry of length 3, a bare string entry, and a lang value outside the whitelist, asserted once per entry source (`target_urls` in config, `--targets-file`), with the message naming its origin.
  - `file://` is accepted on the targets-file path and rejected on the config path, which is the asymmetry `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` records as intended.
- Mutation checks (recorded as validation evidence, not left in the suite):
  - Move the shape check after the lang check — the order test must fail.
  - Remove the origin label from the merged shape message — the origin test must fail.
  - Change the parser's accepted set to `en`, `ja` — the agreement test must fail.
  - Restore a post-coercion `isinstance` guard and pass `[123, "en"]` — no test can fail, which is the recorded proof that the guard was dead.
- Coverage: `scripts/rag/ingestion/crawler.py` and `scripts/rag/ingestion/crawler_utils.py` are coverage-omitted, so `diff-cover --fail-under=90` is measured on the new test file's changed lines only; the omission is recorded rather than worked around.
- The suite must not move on the prose commit; a prose change that breaks a test would mean a test asserts docstring text, which was checked to be false at the evidence revision.

## Documentation Impact
- Edit: `docs/21_rag/rag_01_system_overview.md` — the two artifact-name rows gain `-hash8`, matching the writer that crawlrev007 keeps. `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` — the entry-parser paragraph names `crawler.toml` instead of `ingester.toml` (verified stale at the evidence revision).
- Read-back only: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (already lists `--lang auto`; confirm the CLI and address-policy wording still matches), `docs/21_rag/rag_05_01-configuration-reference.md` (keeps the `target_urls` shape description; no quoted error text to re-check), `docs/21_rag/rag_05_04-error-handling-reference.md` (has no `host_is_public` row, so Option B needs no removal; confirm nothing presents it as a live failure path).
- The entry-shape message wording is not quoted in any doc, so the wording change from the merge creates no doc edit; per `skills/DESIGN.md` Docs content policy, docs state the responsibility and the intended asymmetry, not the message text.

## Assumptions
- crawlrev007's decision stands: `make_crawl_filepath` keeps `yyyymmddhhmmss-{slug}-{hash8}.json`, so the prose aligns to the writer rather than the writer to the prose. If 007 later drops `-hash8`, these docs rows must be re-run.
- crawlrev006 resolves the empty `(see)` citation by removing the reference; this Plan does not re-edit that docstring, and the Issue's alternative (name the fallback it replaced) is treated as already resolved by 006's design plus the git-history answer recorded in Background. Recorded in the review record, not in the code.
- The new test file carries no taxonomy marker: `tests/rag` is not one of `tools/check_test_taxonomy.py`'s classified areas, so classification is optional; the module docstring cites this Plan.
- The shape merge is a wording change, not a behavior change: which rejection fires first, and which schemes and langs are accepted, do not change. No test pins exact entry-message wording today, so the pins written by this Plan assert origin and order rather than literal text.
- Testmon state is present (3.3 days old); the impact set is the consumer-scan candidate list plus the recorded baseline counts.
- Step 8b overlap judgments (`tools/finalize_plan.py --stage post-freeze`, 3 findings, judged here): `scripts/rag/ingestion/crawler.py` with crawlrev002, crawlrev003, crawlrev004, crawlrev006, crawlrev008, crawlrev011 — **compatible**: those plans change the CLI `choices` derivation, the constructor shape and call shapes, the depth-bound owner, the empty `(see)` citation, the robots-cache carrier, and the merged-module import lines; this Plan changes the module docstring's three claims and the argparse description, which is a different region of the same file. `scripts/rag/ingestion/crawler_utils.py` with crawlrev002, crawlrev010, crawlrev011 — **compatible**: the language-set definitions, the hop vocabulary, and `resolve_auto_lang` are separate symbols; this Plan adds one entry-shape helper, deletes two guards, and deletes one uncalled function, none of which those plans read. `tests/rag/ingestion/test_crawler_redirects.py` with crawlrev001 and crawlrev003 — **compatible in either order**, with one read-back each: crawlrev001 adds cases to the parametrized refusal table and the robots-hop region, not to `TestHostIsPublicPolicy`, so this Plan's deletions do not remove a case it writes; crawlrev003 changes the `HttpFetcher` construction inside `test_hop_without_host_refused_without_dns`, the one test in that class this Plan keeps, so if this Plan lands first the changed call site still exists, and if crawlrev003 lands first its changed call site is inside a test that survives. Compatibility does not remove the pairs recorded in `Dependencies`; `docs/21_rag/rag_01_system_overview.md` is shared with crawlrev007 only through a read-back row that crawlrev007 hands to this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is `host_is_public` a supported API for callers outside the crawl path, or superseded residue? | No document names it as an API; no MCP tool or operator script imports it | Resolved by git history and taken: commit `e90bf8968` replaced its only production call with `resolve_and_classify`, so it is residue. Recommendation taken, Option B: delete the function and its seven tests; keep `_ip_is_public` and the hop-policy test | False |
| UNK-02 | What did the empty `(see)` citation originally point to? | No current artifact records it | Resolved by git history: it read `(see crawl003)` and lost the plan identifier in commit `f36c64236`, which stripped provenance comments. Recommendation: do not restore a plan identifier; the citation is removed by crawlrev006, which already owns it, so this Plan only reads it back | False |
| UNK-03 | Should the two entry parsers accept the same URL schemes? | None in code; the question was unrecorded | Resolved: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` records the asymmetry as intended by input source. Recommendation taken: keep the asymmetry, so the merged helper takes the origin label and the scheme test stays per path | False |
| UNK-04 | Should the payload field list live in module docstrings at all? | `check_canonical_source_conflicts.py` reports nothing today, so no tool enforces a single owner | Recommendation recorded and taken: no — one docstring copy is enough only when it is the reference, not the list. The list is replaced by a reference to `CrawlJsonPayload`; the third copy in `docs/21_rag/` is left as is because the docs already cite `CrawlJsonPayload` as the authority instead of enumerating keys | False |
| UNK-05 | Should `parse_target_urls` reject non-string entries for real? | The Issue offers it as a conditional; no rule states which policy is intended | Recommendation recorded and taken: no. Making it real would change which error fires first for a non-string entry, which this issue's own constraint forbids, and the recorded experiment shows the current observable answer is the URL message. If type rejection is wanted it must be a separate behavior change with its own issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler.py` | Modify | Medium: CLI entry point imported by 8 test modules; its argparse description is user-executed text | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Medium: entry validators reached by both CLI paths; deletion changes the module public surface | 2 | High (86% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_cli_claims.py` | Create | Low: new test file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Low: seven test methods and one import line removed, no source contract change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/conftest.py` | Modify | Medium: stub_dns fixture is used by six test modules | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low: two prose rows | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low: one prose claim | 3 | High (100% single author) | not applicable (rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): `scripts/rag/ingestion/crawler.py` is Medium because it is the CLI entry point imported by 8 test modules and its argparse description is user-executed text; `scripts/rag/ingestion/crawler_utils.py` is Medium because the entry validators are reached by both CLI paths and the deletion changes the module's public surface; `tests/conftest.py` is Medium because `stub_dns` is used by six test modules; `tests/rag/ingestion/test_crawler_redirects.py` is Low (test-only deletion of seven tests plus one import line); the new test file and the two docs rows are Low. `scripts/`, `tests/`, and `docs/` are rsynced whole by `deploy/deploy.sh`; the deleted `host_is_public` is removed on the deployed side by the same rsync. Churn, Bus Factor, and `deploy.sh Impact` are the tool's mechanical columns, measured at the evidence revision.

## Design
- Path B: seven targets across source, tests, and docs, with one deletion of a public name, one shared-rule consolidation, and three cross-plan handoffs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: `scripts/rag/ingestion/crawler_utils.py` has no inbound cycle; deleting `host_is_public` removes no import edge in `scripts/` because no production module imports it (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed). The `tests/rag/ingestion/test_crawler_redirects.py` import line is the only edge removed, and it is a test seam.
- Consumer scan: `parse_target_urls` — definition, one production use in `crawler.py`, one docs paragraph; `parse_targets_file` — definition, one production use in `crawler.py`, the same docs paragraph; `_validate_target_url` — definition and one use inside `parse_targets_file`, plus three test import candidates that import other symbols; `host_is_public` — definition plus eleven test candidates (no production consumer). These are candidates, not proof of absence.
- Data ownership: the entry-shape rule moves to one private helper inside `crawler_utils.py`, which already owns the two entry parsers and the scheme predicate for the targets-file path. The accepted-scheme sets stay per path because the accepted sets genuinely differ by input source; the hint domain stays crawlrev002's owner. `resolve_and_classify` remains the only judgment that decides whether a request is made, which is what makes `host_is_public` redundant rather than complementary.
- Public contracts: `parse_target_urls` and `parse_targets_file` keep their signatures, return types, and raise types. `host_is_public` is removed from the module's public surface. The entry-shape messages become one template, so the config path's wording changes; the targets-file path's wording stays as written today. No CLI flag, default, or mutual-exclusion behavior changes.
- Error handling and lifecycle: the same three rejections fire in the same order; `RuntimeError` at the `rag_db_path` startup guard is unchanged; `tests/conftest.py`'s `stub_dns` fixture keeps patching `BaseEventLoop.getaddrinfo`, which is what `resolve_and_classify` resolves through after the deletion.
- Predictable fallout checks: `check_docstrings.py` must stay green without a new baseline row for `scripts/rag/ingestion/crawler.py` (the separator must survive the rewrite); `check_test_taxonomy.py` is unaffected because `tests/rag` is not a classified area; `check_module_size.py` is unaffected (no file crosses the 32768 B gate, `crawler_utils.py` shrinks); `vulture --min-confidence 80` reports nothing for `crawler_utils.py` today, so no gate flags the dead function — which is why the deletion needs a human decision; `ruff --select B015,B018,F841` reports nothing, so the dead guards are invisible to the current rule set; `bandit -c pyproject.toml` reports 0 findings for the module; `lint-imports` reports the same 10 kept contracts because they are package-level.
- Test baseline at the evidence revision: `tests/rag` 1112 collected, `tests/rag/ingestion` 530 collected, `test_crawler_redirects.py` 25 passed, `test_crawler_config_validation.py` 11 passed, `test_crawler_targets_file.py` 8 passed; mypy green at 508 source files.

## Implementation steps
1. **Phase 1: Pins**
   - [ ] Write `tests/rag/ingestion/test_crawler_cli_claims.py` (CLI/hint agreement, entry-shape-first order, origin naming, the scheme asymmetry) and run `uv run pytest tests/rag/ingestion/test_crawler_cli_claims.py -q` against the current code. Run the three mutation checks and record which test fails for each. Record the `[123, "en"]` experiment output as the dead-guard proof (REQ-006; AC-7).
2. **Phase 2: Prose**
   - [ ] In `scripts/rag/ingestion/crawler.py`, correct the three module-docstring claims and the argparse description, keeping the docstring in separator form, and run `uv run pytest tests/rag/ingestion -q`; the suite must not move (REQ-001, REQ-002; AC-1, AC-2, AC-3).
3. **Phase 3: Dead guards**
   - [ ] In `scripts/rag/ingestion/crawler_utils.py`, delete the two post-coercion `isinstance` guards and their message, put the recorded experiment output in the commit message, and run `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` (REQ-004; AC-4).
4. **Phase 4: Entry-shape merge**
   - [ ] In `scripts/rag/ingestion/crawler_utils.py`, introduce the private entry-shape helper with the origin label, call it from both entry parsers, keep the scheme and lang checks per path, and run the pins plus `tests/rag/ingestion/test_crawler_targets_file.py` (REQ-003; AC-6).
5. **Phase 5: `host_is_public`**
   - [ ] Delete `host_is_public` from `scripts/rag/ingestion/crawler_utils.py`, its seven tests and the import line in `tests/rag/ingestion/test_crawler_redirects.py`; update the `stub_dns` fixture docstring in `tests/conftest.py`; record the test-count delta (25 to 18) in the commit message; run `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` before and after (REQ-005; AC-5).
6. **Phase 6: Documentation alignment**
   - [ ] Add `-hash8` to the two `docs/21_rag/rag_01_system_overview.md` rows and correct `ingester.toml` in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`; read back the three read-back docs; run the docs gates (REQ-007; AC-9).
7. **Phase 7: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run bandit -c pyproject.toml -r scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_module_size.py`, and the full coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7), confirming the coverage omission of the two source rows is recorded (AC-8, AC-9).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` whole, so the deleted function disappears on the deployed side with the rsync (REQ-005).

### Release units
N/A: no release unit — every phase leaves the targeted suite green on its own, and the pins must pass before any change is made.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_crawler_cli_claims.py` | New pins, run before the changes | `uv run pytest tests/rag/ingestion/test_crawler_cli_claims.py -q` | Green against the current code; each mutation check fails one test |
| `scripts/rag/ingestion/crawler.py` | Prose read-back plus CLI behavior tests | `rg -n "\{en,ja\}" scripts/rag/ingestion/crawler.py`; `uv run python scripts/rag/ingestion/crawler.py --help` diffed against the docstring; `uv run pytest tests/rag/ingestion/test_crawler_targets_file.py -q` | No hit; help and docstring state the same language set and the same artifact name; CLI tests green unmodified |
| `scripts/rag/ingestion/crawler_utils.py` | Pins plus existing validation tests after the merge and the deletions | `rg -n "isinstance\(url_raw|isinstance\(lang_raw" scripts/rag/ingestion`; `rg -n "host_is_public" scripts tests`; `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` | No hit on the guards; no hit on `host_is_public`; one entry-shape helper; tests green |
| `tests/rag/ingestion/test_crawler_redirects.py` | Before/after count delta | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` before and after Phase 5 | 25 passed before, 16 passed after; the hop-policy test stays |
| `tests/conftest.py` | Fixture docstring read-back | `rg -n "host_is_public" tests/conftest.py` | No hit; the fixture names `resolve_and_classify` only |
| `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Docs gates after the edit | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain rag` | Green; the two rows carry `-hash8`; the config-file claim names `crawler.toml` |
| Whole change | Import contract | `PYTHONPATH=scripts uv run lint-imports` | 10 kept contracts, unchanged |
| Whole change | Docstring gate | `uv run python tools/check_docstrings.py`, `uv run python tools/fix_docstring_paths.py --dry-run` | Green, no new baseline row for `scripts/rag/ingestion/crawler.py` |
| Whole change | Diff-scoped coverage | `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Meets the threshold on the test row; the two source rows are coverage-omitted, so their changed lines are not measured |

## Risks
- **Risk**: the artifact-name prose is aligned to a writer that crawlrev007 could still change, so the docs rows and the CLI description would go stale again → **Mitigation**: crawlrev007 is Frozen and preserves the `-hash8` format; the alignment is recorded as an assumption, and `test_long_prefix_urls_produce_distinct_paths` is the mutation-tested pin that would fail if the suffix were removed.
- **Risk**: the entry-shape message wording changes for the config path while no test pins wording today, so an operator-facing message changes without a failing test → **Mitigation**: the pins written in Phase 1 assert origin naming and rejection order before and after the merge; the wording change is recorded in Requirements and in the commit message.
- **Risk**: `ruff` and `vulture` cannot see the dead guards or the uncalled function, so a future change could re-add them and the gates would not notice → **Mitigation**: the pins assert the observable behavior (which message fires), and the experiment output is recorded in the commit message as the evidence that the guards were unreachable.
- **Risk**: deleting `host_is_public` assumes no caller outside the repository, since nothing in the repo can prove absence → **Mitigation**: `tests/` is the enforced consumer set and no `scripts/` module imports the name; the deletion is a human decision recorded in UNK-01 with the git-history basis, not an automated dead-code removal.
- **Risk**: the prose commit changes text that no test asserts, so a mismatch between docstring and `--help` could return → **Mitigation**: the help-vs-whitelist agreement test is the only executable pin, and the artifact-name agreement is checked by the recorded `--help` diff.
- **Risk**: the coverage gate cannot measure the two source rows because `pyproject.toml` omits them → **Mitigation**: recorded, not worked around; the source changes are verified by the pins and by read-back greps.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pins | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 1f581765a. Pins green against the current code before any change (8 pins). Mutation checks: order pin fails when the shape check moves after the lang check; both origin pins fail when the origin label is removed from the shape message; the agreement pin fails when the accepted set becomes en, ja; no pin fails for the restored post-coercion guard, which is the recorded proof the guard was dead. AC-7 met. |
| 2 | Prose | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 30871d1c0. AC-1 met, no hit for the en,ja wording; the accepted-language statement lists en, ja, auto. AC-2 met: one artifact-name spelling with hash8 in the prose, the docstring, the argparse description and the two docs rows; the field-list symbols are absent from the source and the docstring now references CrawlJsonPayload; the long-prefix filename test passes unmodified. AC-3 met: help lists the same four arguments, default en, nargs plus, mutual-exclusion test unchanged. Suite did not move (565 passed). check_docstrings green with no baseline row for this file, fix_docstring_paths dry-run reports nothing. |
| 3 | Dead guards | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 85e960711. AC-4 met: no isinstance guards on the coerced values remain in the ingestion package, and the experiment output Invalid URL in target_urls '123' is in the commit message as the proof the guards were unreachable. Entry-parsing test modules 33 passed after the deletion. |
| 4 | Entry-shape merge | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 6bb7a30c6. AC-6 met: one entry-shape validator exists, both origin labels appear in its messages, file:// is still accepted only on the targets-file path, and the rejection order is shape, scheme, lang. Pins plus the targets-file tests green after the merge. |
| 5 | `host_is_public` | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 746bd4dab. AC-5 met: the deleted name appears nowhere in scripts or tests; _ip_is_public keeps its definition and its resolve_and_classify use; mypy green (501 source files, not the recorded 508 because the module count moved after earlier plans); the 25 to 18 delta is in the commit message. Seven tests deleted, import trimmed, fixture docstring names only resolve_and_classify. |
| 6 | Documentation alignment | Completed | 2026-12-18 | 2026-12-18 | Procedures generated 20261217-155222_01..07; implementation pending Commit 0a23469cf. AC-9 met for the docs gates. Read-back of the three docs completed: the crawler doc already lists auto, the configuration reference keeps the entry shape without quoted error text, the error-handling reference has no row for the deleted classifier. One pre-existing content-policy warning in an unrelated query-stage file predates this change. |
| 7 | Verification and deployment hand-off | In Progress | 2026-12-18 | — | Procedures generated 20261217-155222_01..07; implementation pending AC-8 and AC-9 verification met: full suite with coverage 20051 passed, 10 skipped in 346.60s; diff-cover --fail-under=90 exit 0, measuring no lines because both changed scripts files are on the coverage omit list, recorded as the plan expected. Ruff, bandit (0 findings for the changed module), lint-imports 10 kept contracts, check_test_taxonomy, check_module_size, canonical checks all green. The deploy hand-off is not run: deploying is the owner's decision, so this row stays open pending confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-155222_01_scripts_rag_ingestion_crawler.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-155222_02_scripts_rag_ingestion_crawler_utils.py.md | 3,4,5 | Procedure | Completed | — | — |
| implementations/20261217-155222_03_tests_rag_ingestion_test_crawler_cli_claims.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-155222_04_tests_rag_ingestion_test_crawler_redirects.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-155222_05_tests_conftest.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-155222_06_docs_21_rag_rag_01_system_overview.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261217-155222_07_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-163810
- **Evidence revision**: 5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1
- **Related target files**: `scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_crawler_cli_claims.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/conftest.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent, first bullet; confirmed at Step 2: parser accepts `auto`, writer appends `-hash8`, `CrawlJsonPayload` has twelve keys, `crawler.py` has no docstring baseline row today | `scripts/rag/ingestion/crawler.py` | 2 | AC-1, AC-2, AC-9 | help-vs-docstring diff, `check_docstrings.py`, `fix_docstring_paths.py --dry-run` | Confirmed by repository evidence |
| REQ-002 | Constraints, CLI surface stays; argparse description verified against the writer at the evidence revision | `scripts/rag/ingestion/crawler.py` | 2 | AC-2, AC-3 | `tests/rag/ingestion/test_crawler_targets_file.py` unmodified | Confirmed by repository evidence |
| REQ-003 | Implementation Intent, entry-validator merge; confirmed at Step 2: the scheme asymmetry is recorded as intended in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | `scripts/rag/ingestion/crawler_utils.py` | 4 | AC-6 | new pins for order and origin naming, existing targets-file tests | Confirmed by repository evidence |
| REQ-004 | Implementation Intent, unreachable guards; confirmed at Step 2 by the recorded experiment (`Invalid URL in target_urls: '123'`) and by `ruff --select B015,B018,F841` reporting nothing | `scripts/rag/ingestion/crawler_utils.py` | 3 | AC-4 | experiment output in the commit message, `tests/rag/ingestion/test_crawler_config_validation.py` green | Confirmed by repository evidence |
| REQ-005 | Implementation Intent, Option B; confirmed at Step 2: consumer scan shows no production caller, commit `e90bf8968` removed the caller, `_ip_is_public` stays, eight test methods with one testing the live hop policy | `scripts/rag/ingestion/crawler_utils.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/conftest.py` | 5 | AC-5 | read-back greps, before/after test count delta, mypy | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; confirmed at Step 2: no test asserts help text or entry-shape messages, coverage omits the two source rows | `tests/rag/ingestion/test_crawler_cli_claims.py` | 1 | AC-7, AC-8 | the three pins, three mutation checks, coverage run | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; confirmed at Step 2: two rows omit `-hash8`, no doc names `host_is_public`, `rag_02_07` names `ingester.toml` while the crawler reads `config/crawler.toml` | `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 6 | AC-9 | docs gates, read-back confirmations | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-155222 -->

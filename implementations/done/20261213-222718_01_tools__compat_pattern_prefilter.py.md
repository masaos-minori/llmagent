## Goal

- Create the private helper `tools/_compat_pattern_prefilter.py` that derives, for each of the 84 compat patterns, the literal anchors every match of that pattern must contain, and answers "which patterns can possibly fire on this file content" (`REQ-001` narrowed pattern list, `REQ-002` AST anchor set).
- Host here the generic ordered process-pool runner the Plan's Design places in this file so that `tools/check_compat_shims.py` stays at its baselined size while gaining only call sites (`REQ-003` pool layer, `REQ-005` size ceiling).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new private module, standard library only, with no import of any `tools/` module.
- Out of scope: the call sites in `tools/check_compat_shims.py` (procedure `20261213-222718_03`), the `python_nodes` guard in `tools/_compat_leftover_phrases.py` (procedure `20261213-222718_02`), and every test (procedure `20261213-222718_05`).

## Assumptions

- Conservatism basis (Plan `Assumptions`): a literal taken from a pattern's own source text is contained in every match of that pattern, so a file lacking it cannot yield that pattern's finding. Anything the derivation cannot prove is treated as "no usable literal", which means "never skipped".
- Case handling: `tools/check_compat_shims.py:148-151` compiles every compat pattern with `re.IGNORECASE`, so anchors are stored lowercased and matched against `content.lower()`. The case-sensitive ADR patterns (`tools/check_compat_shims.py:166`) are not prefiltered.
- The Plan's probe kept a mean of 31.4 of 84 patterns per file with a split-based approximation and 8 patterns with no usable literal (`UNK-01`); the production derivation is expected to keep at least that many patterns and the Phase 1 measurement records the real number. This document's procedure is written so that a lower survivor count is a recorded measurement, not a failure. Verified at implementation time, the number is lower: the sound derivation proves a required literal run for all 84 patterns, so the mean surviving patterns per file over the current scan set is 0.78, and 0 patterns have no usable literal. The probe's split approximation could not prove that a run is required, which is why it kept more patterns. The recorded measurement is 0.78, not 31.4.
- `tools/_compat_pattern_prefilter.py` is itself a scanned file: the live scan set covers `tools/**/*.py`. It MUST NOT contain a compat-pattern literal or a path-scoped leftover phrase verbatim, because `tools/compat_exceptions.toml:192-194` exempts only `tools/check_compat_shims.py`. If an embedded literal ever becomes unavoidable, adding that path to the exemption table is an additional target file (`rules/workflow-lifecycle.md` Fallout class), not a silent edit.
- Caveat (`Needs confirmation`, non-blocking): the Plan's `UNK-02` (pool default) is resolved by the aggregate measurement in Phase 7, not here. This module exposes `jobs` as a parameter and decides no default; the default lives in the row 3 call site.

## Design decisions

- Public contract (all names in this module are private to `tools/`, `_`-prefixed module):
  - `derive_anchors(patterns: Mapping[str, str]) -> dict[str, tuple[tuple[str, ...], ...]]` (new): pattern name -> tuple of alternative anchor groups; an empty outer tuple means no usable literal.
  - `live_patterns(compiled: Sequence[tuple[str, re.Pattern[str]]], anchors: Mapping[str, tuple[tuple[str, ...], ...]], content_lower: str) -> list[tuple[str, re.Pattern[str]]]` (new): the patterns whose anchors are satisfiable in the lowercased content argument, in the same order as `compiled`.
  - `AST_RULE_ANCHORS: frozenset[str]` (new) and `needs_ast_parse(content: str) -> bool` (new): the names the AST rules in `check_all` must see.
  - `run_files(files: Sequence[Path], worker: Callable[[Path], Sequence[str]], *, jobs: int, initializer: Callable[[], None] | None = None, chunksize: int = 16) -> list[list[str]]` (new): ordered per-file map over a process pool; `jobs < 2` runs the same worker in-process.
- Anchor derivation is structural, not textual guesswork: parse each pattern with sre_parse and accept an anchor only from a maximal literal run that every match must contain — a literal item that is not optional, not quantified, not inside a group that can be skipped, and not inside a lookaround. Concatenation gives required anchors; top-level alternation is accepted only when every branch yields at least one anchor, and then the branches become alternative anchor groups (`any of`) rather than required ones. Anything else (backreferences, conditionals, quantified literals, patterns whose only literals sit in optional groups) yields the empty tuple.
- The AST anchor set is data in this module — `mcp_config`, `McpToolDiscoveryService`, `WorkflowDef`, `RetryPolicy`, `begin_stage_if_new` — because the module MUST NOT import `tools/` modules, and it is exactly the name each AST rule in `tools/_compat_leftover_phrases.py:83-95` and `tools/_compat_leftover_phrases.py:311-341` plus `tools/check_compat_shims.py:493-511` needs to see at all. Corrected at implementation time, this list is the minimum per rule and is not the delivered set: the parity test this document names reads `_MCP_HEALTH_REEXPORT_NAMES`, so the five names in that table must also be members, and the module holds the ten-name union. The set was expanded when procedure `20261213-222718_02` landed. `check_attempts_ddl_nullability` (`tools/_compat_leftover_phrases.py:265`) is string-based and needs no anchor; it is unaffected by the guard. The anti-drift guarantee is the parity test in procedure `20261213-222718_05`, which asserts that every class, parameter and module name in the helper's guard tables appears in `AST_RULE_ANCHORS` (new).
- The pool runner is generic on purpose: it takes the worker callable and the initializer from the caller (`tools/check_compat_shims.py`), so this module never imports the checker and the dependency stays one-way. `pool.map` order plus the caller's already-sorted file list keeps findings in the current order; `chunksize` stays 16 (the Plan measured a regression at 256).
- Byte budget: `tools/check_compat_shims.py` is capped at exactly 35,814 B (`tools/check_module_size_tools_baseline.txt:3`, shrink-only), so derivation, tables and pool plumbing live here. The module MUST stay under 32,768 B, the ungated `tools/` ceiling; the measured content is expected near 6-8 KB, so no baseline entry is needed.

## Alternatives considered

- Whole-content `finditer` per pattern (measured 22.81 s versus 16.94 s and produced one finding the per-line loop does not), one alternation of all 84 patterns (20.37 s), and one alternation of the anchors only (24.19 s, not output-identical because overlapping anchors swallow each other in a non-overlapping `finditer`) — all three are recorded in the Plan's `Design` as measured dead ends and are not retried here.
- Deriving anchors by splitting the pattern text on `|` (the probe's approximation): rejected for production because a split cannot tell an alternation from a literal `\|` or from a group-internal alternation, and an unsound anchor loses findings.
- Deriving the AST anchor set by importing `tools/_compat_leftover_phrases.py` and reading its tables at import time: rejected — it would make the dependency cyclic and break the Plan's "the new helper imports nothing from `tools/`" contract. The parity test replaces the read-time coupling.
- Placing the pool runner in `tools/check_compat_shims.py`: rejected by `REQ-005` — that file has zero byte headroom.

## Implementation
### Target file
`tools/_compat_pattern_prefilter.py` (new)

### Procedure
1. Write the module docstring: what the anchor claim means, why a skip is provably safe, and that "no usable literal" means "never skipped".
2. Implement `derive_anchors` (new) over sre_parse.parse(pattern) with the conservative rules above; return `{}`-anchored entries for patterns that yield nothing usable.
3. Implement `live_patterns` (new): for each `(name, regex)` in `compiled`, keep it when `anchors.get(name)` is empty (no anchor: never skipped) or when at least one alternative group is fully present in the lowercased content argument.
4. Define `AST_RULE_ANCHORS` (new) and `needs_ast_parse` (new) as a lowercased substring test.
5. Implement `run_files` (new): `jobs < 2` -> `[worker(f) for f in files]`; otherwise a `ProcessPoolExecutor(max_workers=jobs, initializer=..., initargs=...)` with `executor.map(worker, files, chunksize=16)`, results returned per file in input order, and any worker exception propagated to the caller.
6. Record the Phase 1 measurement in the commit message: mean surviving patterns per file, and the 84-pattern loop wall time versus the prefiltered loop wall time over the current 1,638-file corpus (`UNK-01`).

### Method
- Read `tools/check_compat_shims.py:46-147` (the `COMPAT_PATTERNS` table) and `tools/check_compat_shims.py:148-151` (`_COMPAT_RE`) as the input shape: a `dict[str, str]` of name -> pattern text and a compiled `(name, regex)` list. The helper takes both as arguments and hardcodes no compat pattern.
- Anchor soundness test to apply while writing: for every accepted anchor `a` of pattern `p`, `regex.search(match_text)` must contain `a` for every match the pattern can produce; validate by asserting, over the 84 patterns, that each anchor appears in the pattern's own literal text at a required position, and by the equivalence test in procedure `20261213-222718_05`.
- For `run_files` (new), follow the repo precedent `tools/run_validation_gates.py:334-344` (`jobs: int | None`, `os.cpu_count() or 1` at the call site) but keep this module default-free.
- Do not cache anchors with a module-level `lru_cache` keyed on the pattern mapping: `tools/check_compat_shims.py` computes them once at import and passes the mapping in, which keeps the helper stateless and pool-safe.

### Details
- `derive_anchors` (new) returns per pattern a tuple of anchor groups; each group is a tuple of required lowercased literals. `live_patterns` (new) needs `any(group)` where `all(literal in content_lower for literal in group)` — the conjunction inside a group is what makes a two-name rule (for example a `WorkflowDef` dataclass with a `stages` field) skippable on the rarer name alone.
- Keep the worker signature `Callable[[Path], Sequence[str]]`: the worker reads the file itself, so no file content is pickled. `Path` is picklable; a set of allowlist paths is passed through the caller's initializer, never through the task tuple.
- `multiprocessing`'s default start method on this host's `uv run` interpreter (3.14.10) is `forkserver`, which does not inherit globals set in `main()`; the Plan measured 216 findings instead of 0 when a pool relied on that. `run_files` (new) therefore takes an explicit `initializer` argument and this module never reads module-level mutable state. Corrected at implementation time: the `uv run` interpreter here is 3.13.13 and its default start method is `fork`, not 3.14.10/`forkserver`. The design decision stands because `forkserver` and `spawn` are the methods that do not inherit the caller's globals, and the module must be safe under any of them.
- Line length 88, English comments and docstrings, f-strings for interpolation (`rules/coding.md` Mandatory conventions). `mypy --no-namespace-packages tools` runs strict on this file: annotate every signature, and type the sre_parse sub-parse walk as `Any`-free as far as the sre_parse API allows (sre_parse.SubPattern is untyped in typeshed, so a local `cast` with a one-line justification is the accepted shape rather than a blanket `type: ignore`). Corrected at implementation time: the repository's mypy configuration (`pyproject.toml [tool.mypy]`, `files` includes `tools`) is not strict, it sets `warn_return_any` and `warn_unused_ignores`; the walk is typed `tuple[Any, Any]` because `re._parser` has no typeshed stub, which is the accepted shape here. Use `import re._parser as sre_parse`, not `from re import _parser as sre_parse`: the second form reports `attr-defined` under `ignore_missing_imports`, the first does not. The `sre_parse` module alias itself emits a `DeprecationWarning` on 3.13 and 3.14, so the private module name is the correct choice.
- Comparing ops by name, not by the module constants, is required: `re._parser` attributes are not all op codes and their int values collide, for example `AT_BEGINNING_STRING` and `ANY` both compare equal to 2, and `AT` and `AT_END_LINE` both to 6. A constant-based set membership test silently treats `ANY` as zero-width and merges literals across it, which is an unsound anchor. The walk compares `op.name`, and the soundness check that caught this is recorded in Step 2 Notes.

## Compatibility considerations

- Standard library only (`re`, `ast` is not used here, sre_parse, `concurrent.futures`, `pathlib`, `typing`); no new dependency, no `deploy/deploy.sh` copy line (the file is rsynced with `tools/`).
- `tools/_compat_leftover_phrases.py` and `tools/check_compat_shims.py` import this module (procedures `20261213-222718_02` and `20261213-222718_03`); this module imports neither, so the import direction stays acyclic and `lint-imports` sees no new contract violation.
- Python 3.13 and 3.14 both appear in this repository's runtimes (`AGENTS.md` Environment). `concurrent.futures.ProcessPoolExecutor(initializer=...)` exists since 3.11, and sre_parse is stable across both; do not use 3.14-only APIs.
- The module must be registered in `tools/TOOL_DESCRIPTIONS.md` or `tools/check_tool_descriptions_sync.py:131-140` fails: that is procedure `20261213-222718_04`, not this one.

## Security considerations

- The pool runs only a caller-supplied, module-level worker over repository files; no dynamic code execution, no shell, no user-controlled callable. `bandit` sees `concurrent.futures` only, which is not a flagged construct; if a finding appears, fix it rather than suppress (`rules/coding.md` Suppression governance).
- The helper must not turn the checker into a weaker gate: the only permitted failure mode of an unsound anchor is a *slower* run (no anchor -> never skipped), never a skipped finding. That is why unverifiable pattern shapes produce the empty anchor tuple.

## Rollback considerations

- Revert the single commit that adds this module: with procedures 02 and 03 not yet applied nothing imports it, so the revert is a file deletion plus the `tools/TOOL_DESCRIPTIONS.md` row removal in the same commit series.

## Validation plan

- `uv run pytest tests/tools/test_check_compat_shims.py -q -k prefilter` — the derivation and no-anchor nodes from procedure `20261213-222718_05` pass, exit 0.
- `uv run ruff format --check tools/_compat_pattern_prefilter.py`, `uv run ruff check tools/_compat_pattern_prefilter.py`, `uv run mypy --no-namespace-packages tools` — clean, exit 0 (`rules/toolchain.md` sections 1-2).
- `wc -c tools/_compat_pattern_prefilter.py` reports under 32,768, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 with `tools/check_module_size_tools_baseline.txt` unchanged (`AC-4`).
- Phase 1 measurement over the current corpus (`AC-1` support, `UNK-01`): mean surviving patterns per file and the wall time of the 84-pattern loop versus the prefiltered loop, recorded with both numbers.
- Self-scan check: `uv run python tools/check_compat_shims.py tools/_compat_pattern_prefilter.py` reports `All checks passed`, exit 0 (the module trips none of its own patterns).

## Completion criteria

- Every one of the 84 patterns has either a provable anchor group or an explicit empty anchor tuple, and no pattern is skipped without an anchor.
- The prefiltered loop and the unfiltered loop produce identical findings over the planted corpus (asserted by procedure `20261213-222718_05`), and the live corpus still reports 0 findings.
- `AST_RULE_ANCHORS` (new) covers every name the AST rules can react to, proven by the parity test, and the Phase 1 numbers are recorded.
- `run_files` (new) returns findings in input order at `jobs` 1 and 4 with identical results, and a raising worker propagates.

## Out of Scope

- `tools/check_compat_shims.py`, `tools/_compat_leftover_phrases.py`, `tools/TOOL_DESCRIPTIONS.md`, the tests, the governance document and `rules/tool-gates.md` — each is a row of the Plan with its own procedure (`20261213-222718_02` to `20261213-222718_07`).
- The `--jobs` default value, the hook configuration, the allowlist, the compat pattern table and any CI change (Plan `Out-of-Scope`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `tools/_compat_pattern_prefilter.py` (anchors, `live_patterns` (new), AST anchor set, `run_files` (new)) per Procedure/Method/Details | Completed | 20261214-082807 | 20261214-082807 | Step 3a verified every claim against current source, every citation resolves - 84 patterns at tools/check_compat_shims.py:46 compiled with re.IGNORECASE at :148-150, the case-sensitive ADR table at :166, the guard tables at tools/_compat_leftover_phrases.py:83-95 and :311-341, the AST rule at tools/check_compat_shims.py:493-511, check_attempts_ddl_nullability at :265 is string-based as stated, the size baseline row 3 is 35814 B which equals the current file size so the shrink-only claim holds, the pool precedent at tools/run_validation_gates.py:334-344, and compat_exceptions.toml:192-194 exempts only check_compat_shims.py. Five claims corrected in Assumptions and Details, the mypy configuration is not strict, the uv run interpreter here is 3.13.13 with fork not 3.14.10 with forkserver so the initializer decision stands for the other start methods, ops must be compared by name because some re._parser attributes are not op codes and collide in value, the scan set is 1,641 files today not 1,638, and check_tool_descriptions_sync.py requires a TOOL_DESCRIPTIONS.md row for this file which is row 4. Delivered as the procedure states, derive_anchors, live_patterns, AST_RULE_ANCHORS, needs_ast_parse and run_files, standard library only, no tools/ import. |
| 2 | Measure the mean surviving-pattern count and the loop wall times on the current corpus; record them (`UNK-01`) | Completed | 20261214-082815 | 20261214-082815 | Phase 1 measurement over the scan set as main() builds it today, 1,641 files. Mean surviving patterns per file 0.78, min 0, max 80. The 84-pattern per-line loop takes 14.32 s and the prefiltered loop 1.40 s over the same corpus on this host, 10.2x, and both report the same findings, 210, so the prefilter lost nothing. Soundness checked independently by generating matches from each pattern parse, 60 per pattern, and asserting that every match satisfies one of its anchor groups - 0 failures, and every anchor character comes from a LITERAL item of the parse. The derivation finds an anchor group for all 84 patterns, 92 groups, so the UNK-01 expectation of at least 31.4 mean survivors is not met and no pattern has no usable literal, recorded as a measurement per Assumptions. The earlier constant-based op comparison produced the anchor directexecution for direct dot execution, an unsound merge across ANY, caught by this check and fixed by comparing op names. |
| 3 | Run the validation sequence (`rules/toolchain.md` sections 1-2, 6) plus the module-size and self-scan checks | Completed | 20261214-082822 | 20261214-082822 | ruff format --check and ruff check pass, mypy --no-namespace-packages tools passes over 175 source files, wc -c reports 7827 B under the 32768 ceiling and check_module_size.py --scripts-dir tools exits 0 with tools/check_module_size_tools_baseline.txt unchanged, and the self-scan of this module reports All checks passed. The pytest -k prefilter nodes cannot run yet, they are procedure row 5, so this row is validated by the validation sequence plus the independent soundness check recorded in Step 2. Gates, check_workitem_structure passes; detect_stale_references reports new_target_exists which is the post-implementation state of a procedure that declares its target new, and archived procedures are not checked; check_tool_descriptions_sync.py fails for this file until row 4 adds its TOOL_DESCRIPTIONS.md row, which the procedure assigns to row 4, so the gate is green only after that row lands. |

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
- **Requirement ID**: `REQ-001` (per-pattern literal derivation and the narrowed pattern list), `REQ-002` (AST-guard literal set), `REQ-003` (process-pool layer hosted here), `REQ-005` (size ceiling that forces the logic here)
- **Source issue**: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-162301_compatshim001_check-compat-shims-costs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-222718
- **Related target files**: `tools/_compat_pattern_prefilter.py`

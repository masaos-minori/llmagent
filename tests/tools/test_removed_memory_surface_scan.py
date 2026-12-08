"""tests/tools/test_removed_memory_surface_scan.py

Removed-name scan for the legacy Agent memory surface that ADR-008 INV-20 to INV-22 retire
(plan 20261204-210831_amem008_legacy-memory-removal.md, REQ-009). The inventory fence test
(`tests/tools/test_legacy_memory_surface_inventory.py`) asserted presence only and was deleted in
the same commit as the four layers it enumerated, so this scan is the only removed-name evidence
after the cutover and the Agent half of INV-22: it walks the fence test's scan roots and asserts
each retired name is absent.

The name set is symbols and configuration keys only. File paths and table names are not scan names
because retired names survive as historical records inside the scan roots: the build artifact under
`scripts/` lists the retired module paths, `tools/*_baseline.txt` lists the retired test paths, and
one tool keeps a historical exception list naming the deleted test files. The retired table names
survive in prose that describes the retained report shape. Single-word retired function names are
not scan names either, because they collide with retained code (`rebuild_fts` is the retained RAG
maintenance accessor, `unpin` appears in a command-argument pattern).
Historical records outside the scan roots (plans, issues, implementations) are not scanned. `docs/` is kept
out of `SCAN_ROOTS` because documentation legitimately names retired identifiers as historical record, so a bare
scan would fail; it is scanned separately by `find_retired_name_hits_in_docs`, which skips every line that
`tools/_docs_consistency_lib.py` `is_historical_line` accepts. The earlier statement that the `removedfiles`
check of `tools/check_docs_consistency.py` enforces retired identifiers in `docs/` was wrong: that check only
flags references to removed documentation file names, so this scan is the docs-side enforcement (ADR-008 INV-22).

The test reads repository text only and imports nothing from `scripts/`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools._docs_consistency_lib import is_historical_line

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = ("scripts", "config", "deploy", "tools")
TEXT_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh", ".sql", ".json", ".txt"}
CACHE_DIRS = {"__pycache__", ".mypy_cache", ".grimp_cache"}
HISTORICAL_DIRS = {"llmagent.egg-info"}
HISTORICAL_FILE_SUFFIX = "_baseline.txt"

RETIRED_CONFIG_KEYS: tuple[str, ...] = (
    "memory_jsonl_dir",
    "memory_retention_days",
    "memory_max_pinned",
)
RETIRED_MEMORY_SYMBOLS: tuple[str, ...] = (
    "JsonlMemoryStore",
    "import_from_jsonl",
    "resolve_memory_jsonl_dir",
    "JsonlRecord",
    "MemoryImportResult",
    "MemoryEntry",
    "MemoryQuery",
    "MemoryHit",
    "MemoryType",
    "UnknownMemoryTypeError",
    "JsonlFormatError",
    "MemoryConsistencyError",
    "row_to_entry",
    "context_boost",
    "count_pinned",
    "count_by_type",
    "count_by_source_type",
    "count_vec",
    "count_entries",
    "count_prunable",
)
RETIRED_COMMAND_SYMBOLS: tuple[str, ...] = (
    "MemoryAction",
    "MemoryOpResult",
    "MemoryDataOps",
    "MemoryRebuildOps",
    "MemoryStatus",
    "build_memory_status",
    "build_status_table",
)
RETIRED_VALIDATORS: tuple[str, ...] = (
    "validate_memory_retention_days",
    "validate_memory_max_pinned",
)
RETIRED_NAMES: tuple[str, ...] = (
    RETIRED_CONFIG_KEYS
    + RETIRED_MEMORY_SYMBOLS
    + RETIRED_COMMAND_SYMBOLS
    + RETIRED_VALIDATORS
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _is_historical(path: Path) -> bool:
    """True when the file is a historical record rather than a live reference."""

    return any(name in path.parts for name in HISTORICAL_DIRS) or path.name.endswith(
        HISTORICAL_FILE_SUFFIX
    )


def _text_files(root: Path) -> list[Path]:
    """Return every scanned text file under the scan roots of `root`.

    A cache directory holds generated copies of scanned source text, so a hit there duplicates a
    scanned file. The two historical-record groups inside the scan roots are excluded: the build
    artifact under `scripts/` records the retired module paths as what was shipped, and
    `tools/*_baseline.txt` records retired test paths as tracked debt, so a hit in either is a
    historical record rather than a reintroduced reference.
    """
    files: list[Path] = []
    for root_name in SCAN_ROOTS:
        base = root / root_name
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if any(cache in path.parts for cache in CACHE_DIRS):
                continue
            if _is_historical(path):
                continue
            files.append(path)
    return files


def find_retired_name_hits(repo_root: Path) -> list[str]:
    """Return every `rel:line` under the scan roots carrying a retired name."""

    hits: list[str] = []
    for path in _text_files(repo_root):
        text = _read(path)
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(text.splitlines(), start=1):
            if any(name in line for name in RETIRED_NAMES):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


def find_retired_name_hits_in_docs(repo_root: Path) -> list[str]:
    """Return every live `rel:line` under `docs/` carrying a retired name.

    A line that `is_historical_line` accepts names a retired identifier as historical
    record and is not a reintroduced reference.
    """

    hits: list[str] = []
    for path in sorted((repo_root / "docs").rglob("*.md")):
        rel = path.relative_to(repo_root)
        for line_no, line in enumerate(_read(path).splitlines(), start=1):
            if any(name in line for name in RETIRED_NAMES) and not is_historical_line(
                line
            ):
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    return sorted(hits)


@pytest.mark.repo_scan
def test_retired_names_are_absent_from_the_scan_roots() -> None:
    """No scanned file may carry a retired memory name after the cutover."""

    hits = find_retired_name_hits(REPO_ROOT)
    assert not hits, "retired memory names found in the scan roots:\n" + "\n".join(hits)


def test_scan_reports_a_reintroduced_retired_name(tmp_path: Path) -> None:
    """The scan fails when a retired name is reintroduced under a scan root."""

    scratch = tmp_path / "scripts" / "agent" / "memory"
    scratch.mkdir(parents=True)
    (scratch / "extra.py").write_text(
        "class JsonlMemoryStore:  # scratch fixture\n", encoding="utf-8"
    )
    hits = find_retired_name_hits(tmp_path)
    assert hits == [
        "scripts/agent/memory/extra.py:1: class JsonlMemoryStore:  # scratch fixture"
    ]


def test_historical_records_inside_the_scan_roots_are_excluded(tmp_path: Path) -> None:
    """A retired name in a historical record is not a scanned reference."""

    artifact = tmp_path / "scripts" / "llmagent.egg-info"
    artifact.mkdir(parents=True)
    (artifact / "SOURCES.txt").write_text(
        "scripts/agent/memory/config_path.py\n", encoding="utf-8"
    )
    baseline = tmp_path / "tools"
    baseline.mkdir(parents=True)
    (baseline / "test_taxonomy_baseline.txt").write_text(
        "tests/agent/memory/test_config_path.py\tscratch fixture\n", encoding="utf-8"
    )
    assert _text_files(tmp_path) == []
    assert find_retired_name_hits(tmp_path) == []

    live = tmp_path / "config"
    live.mkdir(parents=True)
    (live / "agent.toml").write_text("memory_jsonl_dir = 0.5\n", encoding="utf-8")
    assert find_retired_name_hits(tmp_path) == [
        "config/agent.toml:1: memory_jsonl_dir = 0.5"
    ]


def test_retired_names_are_the_symbols_and_keys_this_plan_removes() -> None:
    """The scan names stay symbol and configuration-key names, not paths or table names."""

    assert all("/" not in name for name in RETIRED_NAMES)
    assert all(" " not in name for name in RETIRED_NAMES)
    assert len(RETIRED_NAMES) == len(set(RETIRED_NAMES))


@pytest.mark.repo_scan
def test_retired_names_are_absent_from_live_docs_lines() -> None:
    """No live documentation line may carry a retired memory name (INV-22, docs side)."""

    hits = find_retired_name_hits_in_docs(REPO_ROOT)
    assert not hits, "retired memory names in live docs lines:\n" + "\n".join(hits)


def test_docs_scan_reports_a_live_line_and_exempts_a_historical_one(
    tmp_path: Path,
) -> None:
    """A live docs line is reported; a line marked as historical record is not."""

    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "page.md").write_text(
        "The `JsonlMemoryStore` stores entries.\n"
        "The `JsonlMemoryStore` was removed and is historical record.\n",
        encoding="utf-8",
    )
    assert find_retired_name_hits_in_docs(tmp_path) == [
        "docs/page.md:1: The `JsonlMemoryStore` stores entries."
    ]

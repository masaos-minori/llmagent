"""tests/tools/test_no_eventbus_jsonl_paths.py

Repository-scan guard for the EventBus JSONL removal (plan
20261128-183615_adrr005_eventbus-jsonl-removal, REQ-003). Fails if any file
under scripts/, deploy/, tools/ or config/ contains an EventBus events.jsonl
write or read path: this is the repository-scan evidence ADR-006 INV-18 and
the EventBus half of ADR-008 INV-22 rely on after the removal of the
append in scripts/eventbus/publish_route.py (Known Issue EVENTBUS-001).
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = ("scripts", "deploy", "tools", "config")
TEXT_SUFFIXES = {".py", ".toml", ".yaml", ".yml", ".sh", ".sql", ".json", ".txt"}

FORBIDDEN = "events.jsonl"


def _text_files() -> list[Path]:
    """Return every text file under the scan roots, excluding __pycache__."""
    files: list[Path] = []
    for root_name in SCAN_ROOTS:
        base = REPO_ROOT / root_name
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if "__pycache__" in path.parts:
                continue
            files.append(path)
    return files


@pytest.mark.repo_scan
def test_no_eventbus_jsonl_write_or_read_path() -> None:
    """No scanned file may reference an EventBus events.jsonl path."""
    hits: list[str] = []
    for path in _text_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        if FORBIDDEN not in text:
            continue
        rel = path.relative_to(REPO_ROOT)
        for line_no, line in enumerate(text.splitlines(), start=1):
            if FORBIDDEN in line:
                hits.append(f"{rel}:{line_no}: {line.strip()}")
    assert not hits, "events.jsonl paths reintroduced:\n" + "\n".join(hits)

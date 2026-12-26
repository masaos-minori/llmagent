"""tests/agent/repository_context/test_loader.py

Loader acceptance for the Repository Context package (REQ-002, REQ-005). Cases run in the
stage order Decision D3 fixes: configuration validation, path resolution, file type and
encoding, limits, secret detection, then the atomic swap. Every rejection case builds a
candidate that has one passing source and one failing source, so a partial activation would
show up as a returned snapshot instead of as an exception.

Fixtures are written under pytest's per-test temporary root, so no case writes into the
repository or the production state paths. Rows 7 and 8 contribute the immutability,
authority, and public-API boundary cases at the end of the module.
"""

from __future__ import annotations

import ast
import dataclasses
import logging
import os
import stat
from pathlib import Path
from typing import Any

import pytest
from agent.config_dataclasses import (
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
)
from agent.repository_context import (
    RepositoryContextError,
    RepositoryContextSnapshot,
    build_candidate,
    swap,
)
from agent.services.config_validators import (
    REPOSITORY_CONTEXT_AUTHORITIES,
    validate_repository_context_sources,
)

pytestmark = pytest.mark.contract

_PACKAGE_ROOT = Path(__file__).resolve().parents[3] / "scripts"
_PACKAGE = "agent.repository_context"


def _entry(path: str, **overrides: Any) -> RepositoryContextSourceConfig:
    """Return one configured source entry with the model defaults."""
    return dataclasses.replace(RepositoryContextSourceConfig(path=path), **overrides)


def _config(
    *entries: RepositoryContextSourceConfig,
    max_files: int = 0,
    max_total_chars: int = 0,
) -> RepositoryContextConfig:
    """Return the configuration a candidate build reads, with the limits applied."""
    return RepositoryContextConfig(
        repository_context_enabled=True,
        repository_context_sources=list(entries),
        repository_context_max_files=max_files,
        repository_context_max_total_chars=max_total_chars,
    )


def _write(root: Path, relative: str, text: str) -> Path:
    """Write one fixture source under the isolation root and return its path."""
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _rejected_entry_key(message: str, index: int) -> bool:
    """Return True when a failure message names the configured key for one entry."""
    return f"repository_context_sources.entry[{index}]" in message


# ── stage 1: configuration validation ─────────────────────────────────────────


class TestStage1ConfigurationValidation:
    """A malformed entry shape rejects the candidate before any file is read."""

    def test_empty_path_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        config = _config(
            _entry("docs/ok.md"),
            _entry(""),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_negative_max_chars_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/other.md", max_chars=-1),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)
        assert not (tmp_path / "docs/other.md").exists()


# ── stage 2: path resolution ──────────────────────────────────────────────────


class TestStage2PathResolution:
    """Absolute paths and root escape reject the candidate; nothing is read."""

    def test_absolute_path_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        config = _config(
            _entry("docs/ok.md"),
            _entry(str(tmp_path / "outside.md")),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_root_escape_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        outside = tmp_path.parent / "outside-escape.md"
        outside.write_text("content", encoding="utf-8")
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        config = _config(
            _entry("docs/ok.md"),
            _entry("../outside-escape.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_root_external_symlink_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        outside = tmp_path.parent / "outside-target.md"
        outside.write_text("content", encoding="utf-8")
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        link = tmp_path / "docs" / "link.md"
        link.symlink_to(outside)
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/link.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)


# ── stage 3: file type and encoding ───────────────────────────────────────────


class TestStage3FileTypeAndEncoding:
    """Unsupported type, special file, symlink, and decode error reject the candidate."""

    def test_unsupported_file_type_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        _write(tmp_path, "docs/other.csv", "a,b,c")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/other.csv"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_special_file_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        fifo = tmp_path / "docs" / "pipe.md"
        os.mkfifo(fifo)
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/pipe.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert stat.S_ISFIFO(os.lstat(fifo).st_mode)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_symlink_inside_the_root_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        # Fail-closed: confinement is not enough, a symlink is rejected on its own.
        target = _write(tmp_path, "docs/target.md", "paragraph one")
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        link = tmp_path / "docs" / "link.md"
        link.symlink_to(target)
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/link.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_utf8_decode_error_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nbody")
        bad = tmp_path / "docs" / "bad.md"
        bad.write_bytes(b"\xff\xfe invalid utf-8")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/bad.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)


# ── stage 4: limits ───────────────────────────────────────────────────────────


class TestStage4Limits:
    """Limits are checked after every read, so only the whole candidate can show them."""

    def test_per_entry_max_chars_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "# Heading\n\nshort")
        _write(tmp_path, "docs/other.md", "# Heading\n\n" + "x" * 40)
        config = _config(
            _entry("docs/ok.md", max_chars=20),
            _entry("docs/other.md", max_chars=10),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_aggregate_limit_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        _write(tmp_path, "docs/other.md", "paragraph two")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/other.md"),
            max_total_chars=10,
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert "repository_context_max_total_chars" in str(exc_info.value)

    def test_max_files_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        for name in ("one.md", "two.md", "three.md"):
            _write(tmp_path, f"docs/{name}", "paragraph")
        config = _config(
            _entry("docs/one.md"),
            _entry("docs/two.md"),
            _entry("docs/three.md"),
            max_files=2,
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert "repository_context_max_files" in str(exc_info.value)

    def test_a_zero_limit_does_not_reject_the_candidate(self, tmp_path: Path) -> None:
        # 0 means not configured, the same reading the other limit validators give.
        _write(tmp_path, "docs/ok.md", "paragraph one")
        _write(tmp_path, "docs/other.md", "paragraph two")
        snapshot = build_candidate(_config(_entry("docs/ok.md")), tmp_path)
        assert snapshot.source_count == 1
        assert snapshot.aggregate_size > 0


# ── stage 5: secret detection ─────────────────────────────────────────────────


class TestStage5SecretDetection:
    """Any secret hit rejects the candidate, and no value reaches a diagnostic line."""

    def test_secret_hit_rejects_the_whole_candidate(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        _write(tmp_path, "docs/other.md", "token=SECRETVALUE")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/other.md"),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        message = str(exc_info.value)
        assert _rejected_entry_key(message, 1)
        assert "SECRETVALUE" not in message

    def test_no_secret_value_reaches_the_log(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        _write(tmp_path, "docs/other.md", "token=SECRETVALUE")
        # The optional source is the log line; the secret entry is the rejection, so the
        # case covers both paths in one candidate.
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/missing.md"),
            _entry("docs/other.md"),
        )
        with caplog.at_level(logging.WARNING):
            with pytest.raises(RepositoryContextError):
                build_candidate(config, tmp_path)
        assert any(
            "repository_context_sources.entry[1]" in record.getMessage()
            for record in caplog.records
        )
        assert "SECRETVALUE" not in caplog.text
        assert "docs/other.md" not in caplog.text


# ── stage 6: required and optional sources ────────────────────────────────────


class TestStage6RequiredAndOptionalSources:
    """A missing required source is fatal; a missing optional source is skipped with a warning."""

    def test_missing_required_source_rejects_the_whole_candidate(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        config = _config(
            _entry("docs/ok.md"),
            _entry("docs/missing.md", required=True),
        )
        with pytest.raises(RepositoryContextError) as exc_info:
            build_candidate(config, tmp_path)
        assert _rejected_entry_key(str(exc_info.value), 1)

    def test_missing_optional_source_warns_and_skips(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        config = _config(_entry("docs/ok.md"), _entry("docs/missing.md"))
        with caplog.at_level(logging.WARNING):
            snapshot = build_candidate(config, tmp_path)
        assert snapshot.source_count == 1
        assert any(
            "repository_context_sources.entry[1]" in record.getMessage()
            for record in caplog.records
        )
        assert "docs/missing.md" not in caplog.text


# ── stage 7: atomic swap and snapshot stability ───────────────────────────────


class TestStage7AtomicSwap:
    """The swap is the only point at which a new reference becomes active (Decision D3)."""

    def test_swap_returns_the_candidate_as_the_active_reference(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        candidate = build_candidate(_config(_entry("docs/ok.md")), tmp_path)
        assert swap(None, candidate) is candidate

    def test_a_failed_candidate_leaves_the_live_snapshot_untouched(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        live = swap(None, build_candidate(_config(_entry("docs/ok.md")), tmp_path))
        _write(tmp_path, "docs/other.csv", "a,b,c")
        failed_config = _config(
            _entry("docs/ok.md"),
            _entry("docs/other.csv"),
        )
        with pytest.raises(RepositoryContextError):
            build_candidate(failed_config, tmp_path)
        assert live.source_count == 1
        assert swap(live, live) is live

    def test_an_in_progress_turn_keeps_the_snapshot_it_holds(
        self, tmp_path: Path
    ) -> None:
        # A turn holds a reference; the swap must not change what that reference reads.
        _write(tmp_path, "docs/ok.md", "paragraph one")
        held = build_candidate(_config(_entry("docs/ok.md")), tmp_path)
        live = swap(None, held)
        _write(tmp_path, "docs/new.md", "paragraph two")
        refreshed = build_candidate(
            _config(_entry("docs/ok.md"), _entry("docs/new.md")), tmp_path
        )
        swap(live, refreshed)
        assert held.source_count == 1
        assert live.source_count == 1
        assert held != refreshed


# ── row 7: immutability and authority constraint ──────────────────────────────


class TestRow7SnapshotConstraints:
    """The snapshot types are frozen and the authority set belongs to its validator."""

    def test_entries_are_frozen_after_the_swap(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        snapshot = build_candidate(_config(_entry("docs/ok.md")), tmp_path)
        with pytest.raises(dataclasses.FrozenInstanceError):
            snapshot.source_count = 2  # type: ignore[misc]  # — the assignment to a frozen field is the behavior under test
        with pytest.raises(dataclasses.FrozenInstanceError):
            snapshot.sections[0].content = "changed"  # type: ignore[misc]  # — the assignment to a frozen field is the behavior under test

    def test_the_turn_counters_are_recorded_on_a_copy(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        snapshot = build_candidate(_config(_entry("docs/ok.md")), tmp_path)
        turn = dataclasses.replace(snapshot, candidate_count=1, selected_count=1)
        assert turn.sections == snapshot.sections
        assert turn.candidate_count == 1
        assert snapshot.candidate_count == 0

    def test_authority_outside_the_approved_set_is_rejected_by_its_validator(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        config = _config(_entry("docs/ok.md", authority="assumed"))
        with pytest.raises(
            ValueError, match=r"repository_context_sources\.entry\[0\]\.authority"
        ):
            validate_repository_context_sources(config)
        assert config.repository_context_sources[0].authority not in (
            REPOSITORY_CONTEXT_AUTHORITIES
        )

    def test_the_validated_authority_is_carried_onto_the_snapshot(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        _write(tmp_path, "docs/two.txt", "paragraph two")
        config = _config(
            _entry("docs/ok.md", authority="canonical"),
            _entry("docs/two.txt", authority="observed"),
        )
        validate_repository_context_sources(config)
        snapshot = build_candidate(config, tmp_path)
        assert {entry.authority for entry in snapshot.sources} == {
            "canonical",
            "observed",
        }
        assert {section.authority for section in snapshot.sections} == {
            "canonical",
            "observed",
        }


# ── row 8: public-API import boundary ─────────────────────────────────────────


class TestRow8ImportBoundary:
    """Consumers reach the package through its public API, and the package keeps no upward import."""

    def _imported_modules(self, path: Path) -> list[str]:
        """Return the module names one source file imports."""
        modules: list[str] = []
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
            elif isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
        return modules

    @pytest.mark.repo_scan
    def test_no_consumer_imports_a_package_module_directly(self) -> None:
        offenders: list[str] = []
        package_dir = _PACKAGE_ROOT / "agent" / "repository_context"
        for path in sorted(_PACKAGE_ROOT.rglob("*.py")):
            if path.parent == package_dir:
                continue
            for module in self._imported_modules(path):
                if module.startswith(f"{_PACKAGE}."):
                    offenders.append(str(path.relative_to(_PACKAGE_ROOT)))
        assert offenders == []

    @pytest.mark.repo_scan
    def test_the_package_does_not_import_the_commands_or_services_layer(self) -> None:
        package_dir = _PACKAGE_ROOT / "agent" / "repository_context"
        offenders: list[str] = []
        for path in sorted(package_dir.glob("*.py")):
            for module in self._imported_modules(path):
                if module.startswith(("agent.commands", "agent.services")):
                    offenders.append(str(path.relative_to(_PACKAGE_ROOT)))
        assert offenders == []

    def test_the_public_api_exposes_the_entry_points(self) -> None:
        import agent.repository_context as package

        for name in ("build_candidate", "swap", "rank_sections", "select", "frame"):
            assert getattr(package, name) is not None, name
        assert isinstance(
            RepositoryContextSnapshot(),
            package.RepositoryContextSnapshot,
        )


# ── ADR-008 INV-20: Repository Context is not persisted ───────────────────────


def _listing(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*")}


class TestInv20NoPersistence:
    """Loading a snapshot creates no database rows and no files. The secret-rejection
    half of INV-20 is `TestStage5SecretDetection.test_secret_hit_rejects_the_whole_candidate`."""

    def test_load_creates_no_file_under_the_root(self, tmp_path: Path) -> None:
        _write(tmp_path, "docs/ok.md", "paragraph one")
        before = _listing(tmp_path)

        snapshot = swap(None, build_candidate(_config(_entry("docs/ok.md")), tmp_path))

        assert snapshot.source_count == 1
        assert _listing(tmp_path) == before
        assert not [p for p in tmp_path.rglob("*") if p.suffix in {".sqlite", ".db"}]

    def test_load_never_opens_a_database_connection(self, tmp_path: Path) -> None:
        from unittest.mock import patch

        _write(tmp_path, "docs/ok.md", "paragraph one")
        with patch("sqlite3.connect", side_effect=AssertionError("SQLite was opened")):
            swap(None, build_candidate(_config(_entry("docs/ok.md")), tmp_path))

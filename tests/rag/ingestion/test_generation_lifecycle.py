"""Generation lifecycle and failure-injection tests (REQ-002, REQ-003, REQ-005).

Drives the real ChunkSplitter and the pipeline_utils helpers in tmp_path: a generation is
written under generation-scoped names with a manifest, validated, activated by a pointer
rename, and only then is the previous generation removed.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from unittest.mock import patch

import orjson
import pytest
from rag.exceptions import ChunkFormatError
from rag.ingestion.chunk_grouping import ChunkGroupingStrategy
from rag.ingestion.chunk_splitter import ChunkSplitter
from rag.ingestion.pipeline_utils import (
    _KEY_FIELDS,
    ChunkMetadata,
    cleanup_other_generations,
    compute_chunk_generation_id,
    leftover_temp_files,
    manifest_path,
    pointer_path,
    read_chunk_json,
    read_pointer,
    select_active_chunk_files,
    temp_path_for,
    validate_generation,
)

from tests.rag.ingestion.test_chunk_splitter import (
    _CODE_BLOCK,
    _CRAWL_CONFIG,
    _LONG_SINGLE,
    _make_crawl_json,
)

_STEM = "page"


def _splitter(tmp_path: Path) -> ChunkSplitter:
    cfg = dict(_CRAWL_CONFIG)
    cfg["rag_src_dir"] = str(tmp_path)
    cfg["min_chunk"] = 40
    cfg["max_chunk"] = 200
    cfg["en_stopwords"] = []
    cfg["ja_stop_pos"] = []
    return ChunkSplitter(config=cfg)


def _source(tmp_path: Path, content: str = _LONG_SINGLE, code: list[str] | None = None):
    payload = _make_crawl_json(
        lang="en", content=content, url="http://example.com/page"
    )
    payload["code_blocks"] = code or []
    src = tmp_path / f"{_STEM}.json"
    src.write_bytes(orjson.dumps(payload))
    return src


def _build(tmp_path: Path, **kwargs) -> tuple[ChunkSplitter, Path, int]:
    splitter = _splitter(tmp_path)
    src = _source(tmp_path, **kwargs)
    return splitter, src, splitter.process_file(src, force=True)


def _generation_files(chunk_dir: Path, generation_id: str) -> list[Path]:
    return sorted(chunk_dir.glob(f"{_STEM}-{generation_id}-*.json"))


def test_a_built_generation_is_complete_validated_and_active(tmp_path: Path) -> None:
    _, _, count = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    generation_id = read_pointer(chunk_dir, _STEM)

    assert count >= 2 and generation_id is not None
    assert len(_generation_files(chunk_dir, generation_id)) == count
    assert manifest_path(chunk_dir, _STEM, generation_id).exists()
    validate_generation(chunk_dir, _STEM, generation_id)
    assert [p.name for p in select_active_chunk_files(chunk_dir)] == [
        p.name for p in _generation_files(chunk_dir, generation_id)
    ]


def test_activation_failure_keeps_the_previous_generation(tmp_path: Path) -> None:
    splitter, src, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    previous = read_pointer(chunk_dir, _STEM)
    assert previous is not None
    before = {p.name: p.read_bytes() for p in chunk_dir.glob("*")}
    src.write_bytes(
        orjson.dumps(
            dict(
                orjson.loads(src.read_bytes()),
                content=_LONG_SINGLE
                + " An extra closing sentence for a new generation.",
            )
        )
    )
    real = os.replace

    def fail_on_pointer(temp: Any, final: Any, *args: Any, **kwargs: Any):
        if str(final).endswith(".active"):
            raise OSError("simulated activation failure")
        return real(temp, final, *args, **kwargs)

    with patch("os.replace", fail_on_pointer), pytest.raises(OSError):
        splitter.process_file(src, force=True)

    assert read_pointer(chunk_dir, _STEM) == previous
    assert {p.name: p.read_bytes() for p in chunk_dir.glob("*")} == before
    validate_generation(chunk_dir, _STEM, previous)


def test_hash_mismatch_invalidates_before_activation(tmp_path: Path) -> None:
    _, _, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    generation_id = read_pointer(chunk_dir, _STEM)
    assert generation_id is not None
    victim = _generation_files(chunk_dir, generation_id)[0]
    victim.write_bytes(victim.read_bytes() + b" ")

    with pytest.raises(ChunkFormatError, match="hash mismatch"):
        validate_generation(chunk_dir, _STEM, generation_id)


def test_missing_file_invalidates_before_activation(tmp_path: Path) -> None:
    _, _, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    generation_id = read_pointer(chunk_dir, _STEM)
    assert generation_id is not None
    _generation_files(chunk_dir, generation_id)[-1].unlink()

    with pytest.raises(ChunkFormatError, match="missing"):
        validate_generation(chunk_dir, _STEM, generation_id)


def test_count_mismatch_invalidates_before_activation(tmp_path: Path) -> None:
    _, _, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    generation_id = read_pointer(chunk_dir, _STEM)
    assert generation_id is not None
    path = manifest_path(chunk_dir, _STEM, generation_id)
    manifest = orjson.loads(path.read_bytes())
    manifest["expected_count"] += 1
    path.write_bytes(orjson.dumps(manifest))

    with pytest.raises(ChunkFormatError, match="count mismatch"):
        validate_generation(chunk_dir, _STEM, generation_id)


def test_a_generation_with_a_gap_in_indices_is_invalid(tmp_path: Path) -> None:
    _, _, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    generation_id = read_pointer(chunk_dir, _STEM)
    assert generation_id is not None
    files = _generation_files(chunk_dir, generation_id)
    manifest_file = manifest_path(chunk_dir, _STEM, generation_id)
    manifest = orjson.loads(manifest_file.read_bytes())
    # Drop the first file from disk and from the manifest: indices now start at 1.
    files[0].unlink()
    manifest["files"] = [e for e in manifest["files"] if e["name"] != files[0].name]
    manifest["expected_count"] = len(manifest["files"])
    manifest_file.write_bytes(orjson.dumps(manifest))

    with pytest.raises(ChunkFormatError, match="not contiguous"):
        validate_generation(chunk_dir, _STEM, generation_id)


def test_consumers_never_see_a_partial_or_stale_generation(tmp_path: Path) -> None:
    splitter, src, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    active = read_pointer(chunk_dir, _STEM)
    assert active is not None
    stale = chunk_dir / f"{_STEM}-{'f' * 16}-0000.json"
    stale.write_bytes(next(iter(_generation_files(chunk_dir, active))).read_bytes())
    partial = chunk_dir / f"other-{'e' * 16}-0000.json"  # a stem with no pointer
    partial.write_bytes(stale.read_bytes())

    selected = {p.name for p in select_active_chunk_files(chunk_dir)}

    assert stale.name not in selected and partial.name not in selected
    assert selected == {p.name for p in _generation_files(chunk_dir, active)}


def test_a_corrupt_pointer_resolves_to_no_active_files(tmp_path: Path) -> None:
    _, _, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    pointer_path(chunk_dir, _STEM).write_text("not-a-generation-id")

    assert read_pointer(chunk_dir, _STEM) is None
    assert select_active_chunk_files(chunk_dir) == []


def test_text_and_code_chunks_keep_one_group_and_contiguous_indices(
    tmp_path: Path,
) -> None:
    _, _, count = _build(tmp_path, code=[_CODE_BLOCK])
    chunk_dir = tmp_path / "chunk"
    files = select_active_chunk_files(chunk_dir)
    docs = [read_chunk_json(p) for p in files]

    assert {d.chunk_type for d in docs} == {"text", "code"}
    assert sorted(d.chunk_index for d in docs) == list(range(count))
    groups, rejected = ChunkGroupingStrategy().group(files)
    assert rejected == [] and len(groups) == 1


def test_identical_content_rebuilds_to_the_same_generation(tmp_path: Path) -> None:
    splitter, src, count = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    first = read_pointer(chunk_dir, _STEM)
    before = {p.name: p.stat().st_mtime_ns for p in chunk_dir.glob("*.json")}

    assert splitter.process_file(src, force=True) == count

    assert read_pointer(chunk_dir, _STEM) == first
    assert {p.name: p.stat().st_mtime_ns for p in chunk_dir.glob("*.json")} == before


def test_the_previous_generation_is_removed_only_after_activation(
    tmp_path: Path,
) -> None:
    splitter, src, _ = _build(tmp_path)
    chunk_dir = tmp_path / "chunk"
    previous = read_pointer(chunk_dir, _STEM)
    assert previous is not None
    changed = _LONG_SINGLE + " Another sentence that changes the generation."
    src.write_bytes(orjson.dumps(dict(orjson.loads(src.read_bytes()), content=changed)))
    seen: list[bool] = []
    real = os.replace

    def spy(temp: Any, final: Any, *args: Any, **kwargs: Any):
        if str(final).endswith(".active"):
            # At activation the previous generation must still be fully present.
            seen.append(bool(_generation_files(chunk_dir, previous)))
        return real(temp, final, *args, **kwargs)

    with patch("os.replace", spy):
        assert splitter.process_file(src, force=True) >= 1

    current = read_pointer(chunk_dir, _STEM)
    assert seen == [True]
    assert current is not None and current != previous
    assert _generation_files(chunk_dir, previous) == []
    assert not manifest_path(chunk_dir, _STEM, previous).exists()


# ── TestChunkGenerationIdKeys (chunkrev007 REQ-004) ───────────────────────────

_METADATA = {
    "url": "http://example.com/page",
    "title": "Test Page",
    "lang": "en",
    "fetched_at": "2026-01-01T00:00:00Z",
    "etag": None,
    "last_modified": None,
    "source_file": "page.json",
    "chunking_strategy": "text",
}

_TRIPLES = [("text", "x" * 60, None), ("code", "y" * 60, "normalized")]

# Recorded from the code before the ownership move (20261219), so id drift is visible.
_GOLDEN_ID = "1d7bfe31ed63d5e5"


class TestChunkGenerationIdKeys:
    """pipeline_utils owns the eight grouping keys and the digest reads them strictly."""

    def test_golden_generation_id_is_stable(self) -> None:
        """Byte-identical ids for the same keys and triples (REQ-003)."""
        assert (
            compute_chunk_generation_id(dict(_METADATA), list(_TRIPLES)) == _GOLDEN_ID
        )

    def test_key_tuple_follows_declaration_order(self) -> None:
        """The digest key tuple is derived from the declaration order (REQ-001, REQ-003)."""
        order = (
            "url",
            "title",
            "lang",
            "fetched_at",
            "etag",
            "last_modified",
            "source_file",
            "chunking_strategy",
        )
        assert tuple(ChunkMetadata.__annotations__) == order
        assert _KEY_FIELDS == order

    def test_missing_key_raises_instead_of_hashing_none(self) -> None:
        """A mapping lacking a grouping key fails loudly (REQ-002)."""
        mapping = dict(_METADATA)
        mapping.pop("source_file")
        with pytest.raises(KeyError):
            compute_chunk_generation_id(mapping, list(_TRIPLES))

    def test_every_key_changes_the_id(self) -> None:
        """No grouping key is ignored by the digest (REQ-004)."""
        base = compute_chunk_generation_id(dict(_METADATA), list(_TRIPLES))
        for key in _KEY_FIELDS:
            changed = dict(_METADATA)
            changed[key] = "changed"
            assert base != compute_chunk_generation_id(changed, list(_TRIPLES))

    def test_extracted_metadata_keys_equal_declaration(self, tmp_path: Path) -> None:
        """A real splitter produces exactly the declared keys (REQ-004)."""
        splitter = _splitter(tmp_path)
        src = _source(tmp_path)
        doc = splitter._read_source_data(src)
        assert doc is not None
        assert set(splitter._extract_chunk_metadata(doc, src, "text")) == set(
            ChunkMetadata.__annotations__
        )


# ── TestGenerationCleanupHelpers (chunkrev010 REQ-005, REQ-007) ───────────────

_GEN_KEEP = "a" * 16
_GEN_OTHER = "b" * 16


class TestGenerationCleanupHelpers:
    """Direct helper tests for the generation-cleanup vocabulary (REQ-005)."""

    def _fixture(self, tmp_path: Path) -> Path:
        """Two generations of _STEM plus an unrelated file and another stem."""
        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir()
        for gen in (_GEN_KEEP, _GEN_OTHER):
            for idx in ("0000", "0001"):
                (chunk_dir / f"{_STEM}-{gen}-{idx}.json").write_bytes(b"{}")
            manifest_path(chunk_dir, _STEM, gen).write_bytes(b"{}")
        (chunk_dir / f"other-{_GEN_OTHER}-0000.json").write_bytes(b"{}")
        (chunk_dir / "notes.txt").write_bytes(b"{}")
        return chunk_dir

    def test_keep_removes_only_the_other_generation_of_the_stem(
        self, tmp_path: Path
    ) -> None:
        chunk_dir = self._fixture(tmp_path)
        removed = cleanup_other_generations(chunk_dir, _STEM, _GEN_KEEP)

        assert removed == 3  # the other generation's two chunk files and its manifest
        # Kept-generation and unrelated files survive; the other stem is untouched.
        remaining = {p.name for p in chunk_dir.iterdir()}
        assert remaining == {
            f"{_STEM}-{_GEN_KEEP}-0000.json",
            f"{_STEM}-{_GEN_KEEP}-0001.json",
            manifest_path(chunk_dir, _STEM, _GEN_KEEP).name,
            f"other-{_GEN_OTHER}-0000.json",
            "notes.txt",
        }

    def test_retire_all_removes_every_generation_of_the_stem(
        self, tmp_path: Path
    ) -> None:
        chunk_dir = self._fixture(tmp_path)
        removed = cleanup_other_generations(chunk_dir, _STEM, None)

        # Documented contract: None keeps nothing, so every matched generation
        # file and manifest of the stem is removed and only those.
        assert removed == 6
        remaining = {p.name for p in chunk_dir.iterdir()}
        assert remaining == {f"other-{_GEN_OTHER}-0000.json", "notes.txt"}

    def test_leftover_helper_finds_all_three_temp_kinds(self, tmp_path: Path) -> None:
        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir()
        found = [
            f"{_STEM}-{_GEN_KEEP}-0000.json.tmp",
            f"{_STEM}-{_GEN_KEEP}.manifest.tmp",
            f"{_STEM}.active.tmp",
        ]
        for name in found:
            (chunk_dir / name).write_bytes(b"")
        for name in (
            f"other-{_GEN_OTHER}-0001.json.tmp",
            "other.manifest.tmp",
            "other.active.tmp",
        ):
            (chunk_dir / name).write_bytes(b"")

        assert sorted(p.name for p in leftover_temp_files(chunk_dir, _STEM)) == sorted(
            found
        )
        assert leftover_temp_files(tmp_path / "missing", _STEM) == []

    def test_writer_and_recovery_helpers_agree_on_the_manifest_temp_name(
        self, tmp_path: Path
    ) -> None:
        # REQ-007 round trip: writing a manifest temp through temp_path_for and
        # recovering it through leftover_temp_files pins their agreement without
        # either side spelling a literal.
        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir()
        temp = temp_path_for(manifest_path(chunk_dir, _STEM, _GEN_KEEP))
        temp.write_bytes(b"")

        assert [p.name for p in leftover_temp_files(chunk_dir, _STEM)] == [temp.name]

"""tests/rag/ingestion/test_crawl_persister_lang.py

Unit and integration tests for local-file ``lang="auto"`` resolution in
CrawlPersister.save() / WebCrawler.crawl_file(), and the ``file://`` + ``auto``
dispatch through WebCrawler.crawl().
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any, cast

import orjson
import pytest
import respx
from httpx import Response
from rag.ingestion import crawl_persister, crawler_utils, orchestrator
from rag.ingestion.crawl_persister import CrawlPersister
from rag.ingestion.crawler import WebCrawler
from rag.ingestion.pipeline_utils import (
    ARTIFACT_TYPE_CRAWL,
    CREATED_BY_BY_TYPE,
    ENVELOPE_KEYS,
    ENVELOPE_SCHEMA_VERSION,
    compute_crawl_generation_id,
    read_crawl_json,
)

# Japanese fixture >= 100 chars so detect_lang() is deterministic (CJK ratio >= threshold).
_JAPANESE_FIXTURE = (
    "日本語のテキストです。これはテストのために作成された文章です。"
    "一百文字以上あって、CJK判定が安定するように設計されています。"
    "日本語の文字が含まれているので、言語検出は明確に日本語と判断します。"
    "この文章は確実に一百文字を超えていて、検出が安定しています。"
)
# English fixture >= 100 chars so detect_lang() is deterministic (CJK ratio < threshold).
_ENGLISH_FIXTURE = (
    "This is an English test fixture created for language detection. "
    "It is long enough at over one hundred characters to produce a stable "
    "result from the CJK-ratio heuristic used by the crawler."
)
_SHORT_FIXTURE = "too short"

# Two distinct URLs sharing an 80-character-or-longer common prefix. Their
# url_to_slug() outputs collapse to the same 80-char label, so without a
# per-URL uniqueness component they would collide within the same wall-clock
# second. The trailing /page-a vs /page-b suffix sits past the truncation point.
_LONG_PREFIX = "https://example.com/" + "x" * 100
_COLLIDING_URL_A = _LONG_PREFIX + "/page-a"
_COLLIDING_URL_B = _LONG_PREFIX + "/page-b"


def _config(tmp_path: Path) -> dict:
    """Return a minimal WebCrawler config rooted at tmp_path."""
    return {
        "target_urls": [],
        "rag_src_dir": str(tmp_path / "rag-src"),
        "skip_external": True,
        "crawl_delay": 0,
        "max_depth": 1,
        "min_chunk": 10,
        "fetch_retry": 1,
        "allowed_private_hosts": [],
        "max_body_bytes": 2097152,
    }


def _read_written_json(rag_src: Path) -> dict:
    """Return the parsed payload of the single JSON written into rag_src."""
    files = list(rag_src.glob("*.json"))
    assert len(files) == 1, f"expected exactly one JSON, found {len(files)}"
    parsed: dict[str, object] = orjson.loads(files[0].read_bytes())
    return parsed


def _persister_records(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """Return the records emitted by the persister's own logger."""
    return [
        record
        for record in caplog.records
        if record.name == "rag.ingestion.crawl_persister"
    ]


class TestCrawlPayloadCharacterization:
    """REQ-008: the written payload keys and the two log records are pinned as they are."""

    def _assert_keys(self, payload: dict, expected: dict[str, object]) -> None:
        assert set(payload) == set(expected)
        for key, value in expected.items():
            assert payload[key] == value

    def test_save_writes_the_expected_payload_and_log_record(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO)
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)

        assert persister.save(target, "en") == 1

        url = f"file://{target.resolve()}"
        mtime_utc = datetime.fromtimestamp(target.stat().st_mtime, tz=UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        expected: dict[str, object] = {
            "url": url,
            "title": target.name,
            "lang": "en",
            "fetched_at": mtime_utc,
            "content": _ENGLISH_FIXTURE,
            "code_blocks": [],
            "etag": hashlib.sha256(
                _ENGLISH_FIXTURE.encode("utf-8", errors="ignore")
            ).hexdigest(),
            "last_modified": mtime_utc,
            "schema_version": ENVELOPE_SCHEMA_VERSION,
            "artifact_type": ARTIFACT_TYPE_CRAWL,
            "created_by": CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CRAWL],
            "generation_id": compute_crawl_generation_id(url, _ENGLISH_FIXTURE, []),
        }
        self._assert_keys(_read_written_json(tmp_path / "rag-src"), expected)

        records = _persister_records(caplog)
        assert [record.getMessage() for record in records] == ["saved local file"]
        assert records[0].levelno == logging.INFO
        assert cast("Any", records[0]).url == url
        assert cast("Any", records[0]).source_type == "file"

    def test_save_http_writes_the_expected_payload_and_log_record(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO)
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))
        url = "https://example.com/page"

        path = persister.save_http(
            url,
            title="Page",
            lang="en",
            content="body text",
            code_blocks=["print(1)"],
            etag="etag-value",
            last_modified="2026-12-17T00:00:00Z",
            fetched_at="2026-12-17T00:00:01Z",
        )

        assert path is not None
        expected: dict[str, object] = {
            "url": url,
            "title": "Page",
            "lang": "en",
            "fetched_at": "2026-12-17T00:00:01Z",
            "content": "body text",
            "code_blocks": ["print(1)"],
            "etag": "etag-value",
            "last_modified": "2026-12-17T00:00:00Z",
            "schema_version": ENVELOPE_SCHEMA_VERSION,
            "artifact_type": ARTIFACT_TYPE_CRAWL,
            "created_by": CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CRAWL],
            "generation_id": compute_crawl_generation_id(
                url, "body text", ["print(1)"]
            ),
        }
        self._assert_keys(orjson.loads(path.read_bytes()), expected)

        records = _persister_records(caplog)
        assert [record.getMessage() for record in records] == ["saved"]
        assert records[0].levelno == logging.INFO
        assert cast("Any", records[0]).url == url
        assert cast("Any", records[0]).source_type == "http"

    def test_save_stores_a_python_file_as_one_code_block(self, tmp_path: Path) -> None:
        """REQ-005: the computed .py split is what the payload carries."""
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))
        target = tmp_path / "script.py"
        target.write_text("print(1)")

        assert persister.save(target, "en") == 1

        payload = _read_written_json(tmp_path / "rag-src")
        url = f"file://{target.resolve()}"
        assert payload["content"] == ""
        assert payload["code_blocks"] == ["print(1)"]
        assert payload["generation_id"] == compute_crawl_generation_id(
            url, "", ["print(1)"]
        )
        assert payload["etag"] == hashlib.sha256(b"print(1)").hexdigest()


class TestCrawlEnvelope:
    """Both crawl writers emit the full validated envelope (REQ-001)."""

    _ENVELOPE = {
        "schema_version": "1",
        "artifact_type": "crawl",
        "created_by": "crawler",
    }

    def _assert_envelope(self, payload: dict, path: Path) -> None:
        for key, value in self._ENVELOPE.items():
            assert payload[key] == value
        generation_id = payload["generation_id"]
        assert isinstance(generation_id, str) and len(generation_id) == 16
        assert int(generation_id, 16) >= 0
        assert read_crawl_json(path).url == payload["url"]  # strict reader accepts it

    def test_local_file_payload_carries_the_envelope(self, tmp_path: Path) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)

        assert crawler.crawl_file(target, "en") == 1

        (path,) = (tmp_path / "rag-src").glob("*.json")
        self._assert_envelope(orjson.loads(path.read_bytes()), path)

    def test_http_payload_carries_the_envelope(self, tmp_path: Path) -> None:
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))

        persister.save_http(
            "http://example.com/a", title="A", lang="en", content="body", code_blocks=[]
        )

        (path,) = (tmp_path / "rag-src").glob("*.json")
        self._assert_envelope(orjson.loads(path.read_bytes()), path)

    def test_written_envelope_keys_come_from_the_canonical_constants(
        self, tmp_path: Path
    ) -> None:
        """Both crawl writers source the envelope values from the canonical constants."""
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src-http"))
        persister.save_http(
            "http://example.com/a", title="A", lang="en", content="body", code_blocks=[]
        )
        http_payload = _read_written_json(tmp_path / "rag-src-http")

        config = _config(tmp_path)
        config["rag_src_dir"] = str(tmp_path / "rag-src-file")
        crawler = WebCrawler(config)
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)
        assert crawler.crawl_file(target, "en") == 1
        file_payload = _read_written_json(tmp_path / "rag-src-file")

        for payload in (http_payload, file_payload):
            assert ENVELOPE_KEYS <= set(payload)
            assert payload["artifact_type"] == ARTIFACT_TYPE_CRAWL
            assert payload["created_by"] == CREATED_BY_BY_TYPE["crawl"]

    def test_supported_lang_constants_are_the_single_source(self) -> None:
        """REQ-005 / AC-2: the modules read the definition; none keeps its own copy.

        Asserted with identity, not equality, so a module that copies the set
        cannot pass. Red before rows 2 and 3 land: neither module has the import
        yet, which is the red-first state the release unit records.
        """
        assert crawl_persister._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS
        assert orchestrator._SUPPORTED_LANGS is crawler_utils._SUPPORTED_LANGS

    def test_generation_id_follows_the_content(self, tmp_path: Path) -> None:
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))
        ids = []
        for content in ("one", "two"):
            persister.save_http(
                "http://example.com/a",
                title="A",
                lang="en",
                content=content,
                code_blocks=[],
            )
            (path,) = (tmp_path / "rag-src").glob("*.json")
            ids.append(orjson.loads(path.read_bytes())["generation_id"])
            path.unlink()
        assert ids[0] != ids[1]


class TestWritePathRouting:
    """REQ-008: both public save methods route through the private writer."""

    def test_both_save_methods_call_the_private_writer(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)
        calls: list[tuple[str, str, str]] = []

        def fake_writer(
            self: CrawlPersister,
            payload: dict,
            url: str,
            message: str,
            source_type: str,
        ) -> Path:
            calls.append((url, message, source_type))
            return tmp_path / "rag-src" / "stub.json"

        monkeypatch.setattr(CrawlPersister, "_write_crawl_payload", fake_writer)

        assert persister.save(target, "en") == 1
        written = persister.save_http(
            "https://example.com/page",
            title="Page",
            lang="en",
            content="body text",
            code_blocks=[],
        )
        assert written == tmp_path / "rag-src" / "stub.json"
        assert calls == [
            (f"file://{target.resolve()}", "saved local file", "file"),
            ("https://example.com/page", "saved", "http"),
        ]
        # The writer is the only place that writes, so nothing reaches rag-src here.
        assert not list((tmp_path / "rag-src").glob("*.json"))


class TestSaveAutoResolution:
    def test_auto_resolves_japanese(self, tmp_path: Path) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "doc.txt"
        target.write_text(_JAPANESE_FIXTURE)

        result = crawler.crawl_file(target, "auto")

        assert result == 1
        payload = _read_written_json(tmp_path / "rag-src")
        assert payload["lang"] == "ja"

    def test_auto_resolves_english(self, tmp_path: Path) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)

        result = crawler.crawl_file(target, "auto")

        assert result == 1
        payload = _read_written_json(tmp_path / "rag-src")
        assert payload["lang"] == "en"

    def test_auto_short_text_falls_back_to_english(self, tmp_path: Path) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "short.txt"
        target.write_text(_SHORT_FIXTURE)

        result = crawler.crawl_file(target, "auto")

        assert result == 1
        payload = _read_written_json(tmp_path / "rag-src")
        assert payload["lang"] == "en"

    def test_unsupported_lang_returns_zero_and_writes_nothing(
        self, tmp_path: Path
    ) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "doc.txt"
        target.write_text(_ENGLISH_FIXTURE)

        result = crawler.crawl_file(target, "fr")

        assert result == 0
        assert not list((tmp_path / "rag-src").glob("*.json"))


class TestCrawlFilePlusAutoDispatch:
    @pytest.mark.asyncio
    async def test_file_target_auto_resolves_within_supported(
        self, tmp_path: Path
    ) -> None:
        crawler = WebCrawler(_config(tmp_path))
        target = tmp_path / "doc.txt"
        target.write_text(_JAPANESE_FIXTURE)
        await crawler.crawl([(f"file://{target.resolve()}", "auto")])

        files = list((tmp_path / "rag-src").glob("*.json"))
        assert len(files) == 1
        payload = orjson.loads(files[0].read_bytes())
        assert payload["lang"] in {"en", "ja"}

    @pytest.mark.asyncio
    async def test_unsupported_hint_reaches_the_orchestrator_guard(
        self, tmp_path: Path, stub_dns, caplog
    ) -> None:
        """REQ-005 / AC-2, AC-3: crawl_site reaches the guard and skips the page.

        Content below MIN_TEXT_LENGTH_FOR_DETECTION makes the resolver return the
        hint unchanged, so the guard decides through the imported constant. The
        membership is read through the imported name, not a re-declared set, which
        is red before row 3 lands: orchestrator has no binding for the name yet.
        The skip shape stays: nothing persisted, one DEBUG record with the
        existing message text.
        """
        stub_dns.dns["example.com"] = ["93.184.216.34"]
        crawler = WebCrawler(_config(tmp_path))
        url = "http://example.com/short"

        caplog.set_level(logging.DEBUG)
        with respx.mock:
            respx.route(method="GET", path="/short").mock(
                return_value=Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><body><p>short body</p></body></html>",
                )
            )
            await crawler.orchestrator.crawl_site(url, "de")

        assert "de" not in orchestrator._SUPPORTED_LANGS
        assert not list((tmp_path / "rag-src").glob("*.json"))
        # The guard record on the orchestrator logger; extraction libraries also
        # emit DEBUG, so the count is scoped to the guard's own logger.
        guard_records = [
            r
            for r in caplog.records
            if r.levelno == logging.DEBUG and r.name == "rag.ingestion.orchestrator"
        ]
        assert [r.getMessage() for r in guard_records] == [
            "lang='de' not supported: http://example.com/short"
        ]


class TestMakeCrawlFilePathUniqueness:
    def _persister(self, tmp_path: Path) -> CrawlPersister:
        return CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))

    def test_long_prefix_urls_produce_distinct_paths(self, tmp_path: Path) -> None:
        persister = self._persister(tmp_path)

        path_a = persister.make_crawl_filepath(_COLLIDING_URL_A)
        path_b = persister.make_crawl_filepath(_COLLIDING_URL_B)

        assert path_a != path_b
        assert path_a.suffix == ".json"
        assert path_b.suffix == ".json"

    def test_simulated_save_writes_one_file_per_url(self, tmp_path: Path) -> None:
        rag_src = tmp_path / "rag-src"
        persister = self._persister(tmp_path)

        persister.save_http(
            _COLLIDING_URL_A, title="A", lang="en", content="content-a", code_blocks=[]
        )
        persister.save_http(
            _COLLIDING_URL_B, title="B", lang="en", content="content-b", code_blocks=[]
        )

        files = sorted(rag_src.glob("*.json"))
        assert len(files) == 2
        contents = {orjson.loads(f.read_bytes())["content"] for f in files}
        assert contents == {"content-a", "content-b"}


class TestCrawlFilenameTimestamp:
    """REQ-006: the filename prefix is the UTC rendering of the taken "now"."""

    def test_prefix_is_the_utc_rendering_of_a_non_utc_now(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fixed = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone(timedelta(hours=9)))

        class FixedDatetime(datetime):
            @classmethod
            def now(cls, tz: tzinfo | None = None) -> FixedDatetime:
                return cast("FixedDatetime", fixed.astimezone(tz) if tz else fixed)
                return fixed.astimezone(tz) if tz else fixed

        monkeypatch.setattr(crawl_persister, "datetime", FixedDatetime)
        persister = CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))

        name = persister.make_crawl_filepath("https://example.com/page").name

        assert name.startswith("20261217030000-")


class TestSaveHttpSkipContract:
    def _persister(self, tmp_path: Path) -> CrawlPersister:
        return CrawlPersister(rag_src_dir=str(tmp_path / "rag-src"))

    @pytest.mark.parametrize(
        ("lang", "content", "code_blocks"),
        [
            pytest.param("de", "some content", [], id="unsupported-lang"),
            pytest.param("en", "some content", "not-a-list", id="non-list-code-blocks"),
            pytest.param("en", "", [], id="empty-content"),
        ],
    )
    def test_skip_branches_return_none_and_write_nothing(
        self,
        tmp_path: Path,
        lang: str,
        content: str,
        code_blocks: Any,
    ) -> None:
        persister = self._persister(tmp_path)

        result = persister.save_http(
            "https://example.com/skip",
            title="skip",
            lang=lang,
            content=content,
            code_blocks=code_blocks,
        )

        assert result is None
        assert not list((tmp_path / "rag-src").glob("*.json"))

    def test_normal_path_returns_existing_path(self, tmp_path: Path) -> None:
        persister = self._persister(tmp_path)

        result = persister.save_http(
            "https://example.com/ok",
            title="t",
            lang="en",
            content="x",
            code_blocks=[],
        )

        assert isinstance(result, Path)
        assert result.parent == tmp_path / "rag-src"
        assert result.exists()

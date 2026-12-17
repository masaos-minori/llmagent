"""tests/rag/ingestion/test_crawler_config_validation.py

Missing-required-key validation for WebCrawler.__init__ (ragrev019):
single-key removal, several keys named in declared order, complete config,
a negative-value case for the shared numeric minimum set, and a drift guard
keeping the required-key tuple and config/crawler.toml in sync.

Also covers the component construction boundary after crawlrev003: the negative
case that the address-policy allowlist is a required argument of HttpFetcher, and
the per-component effective-value cases that each component holds the value the
single parse point parsed for its required key.
"""

import tomllib
from pathlib import Path

import pytest
from rag.ingestion.crawler import _REQUIRED_KEYS, WebCrawler
from rag.ingestion.http_fetcher import HttpFetcher


def _complete_config(tmp_path: Path) -> dict:
    """Return a config containing every required key, rooted at tmp_path."""
    return {
        "rag_src_dir": str(tmp_path / "rag-src"),
        "crawl_delay": 0,
        "max_depth": 1,
        "min_chunk": 0,
        "fetch_retry": 1,
        "target_urls": [],
        "allowed_private_hosts": [],
        "max_body_bytes": 2097152,
    }


@pytest.mark.parametrize("key", _REQUIRED_KEYS)
def test_each_required_key_missing(tmp_path: Path, key: str) -> None:
    """Removing one required key raises one ValueError naming that key."""
    cfg = _complete_config(tmp_path)
    del cfg[key]
    with pytest.raises(ValueError, match=key):
        WebCrawler(config=cfg)


def test_several_missing_keys_named_in_declared_order(tmp_path: Path) -> None:
    """Removing several required keys raises one ValueError naming all of them in declared order."""
    cfg = _complete_config(tmp_path)
    del cfg["rag_src_dir"]
    del cfg["min_chunk"]
    with pytest.raises(ValueError) as excinfo:
        WebCrawler(config=cfg)
    msg = str(excinfo.value)
    assert "rag_src_dir" in msg and "min_chunk" in msg
    assert msg.index("rag_src_dir") < msg.index("min_chunk")


def test_complete_config_constructs(tmp_path: Path) -> None:
    """A complete config constructs normally and parses target_urls as before."""
    crawler = WebCrawler(config=_complete_config(tmp_path))
    assert crawler._target_urls == []


def test_negative_depth_rejected_at_construction(tmp_path: Path) -> None:
    """A negative depth value raises one ValueError naming the key through the crawl-path validator call (REQ-005)."""
    cfg = _complete_config(tmp_path)
    cfg["max_depth"] = -1
    with pytest.raises(ValueError, match="max_depth"):
        WebCrawler(config=cfg)


def test_shipped_crawler_toml_covers_required_keys() -> None:
    """The shipped config/crawler.toml defines every key in the required tuple."""
    toml_path = Path(__file__).resolve().parents[3] / "config" / "crawler.toml"
    with toml_path.open("rb") as f:
        data = tomllib.load(f)
    assert set(_REQUIRED_KEYS) <= set(data.keys())


def test_fetcher_construction_without_allowlist_names_the_argument() -> None:
    """The allowlist is a required argument, so omitting it raises TypeError naming it."""
    with pytest.raises(TypeError, match="allowed_private_hosts"):
        HttpFetcher(  # type: ignore[call-arg]  # — omitting the required argument is the assertion's subject
            fetch_retry=1,
            fetch_timeout=15,
            sqlite_timeout=30,
            sqlite_busy_timeout_ms=30000,
            rag_db_path="",
            max_body_bytes=2097152,
            skip_external=True,
        )


def test_persister_effective_value_for_rag_src_dir(tmp_path: Path) -> None:
    """CrawlPersister holds the parse point's value for its required key (REQ-007)."""
    cfg = _complete_config(tmp_path)
    crawler = WebCrawler(config=cfg)
    assert crawler.crawl_persister._rag_src_dir == Path(cfg["rag_src_dir"])


def test_fetcher_effective_values_for_its_required_keys(tmp_path: Path) -> None:
    """HttpFetcher holds the parse point's values for its three required keys (REQ-007)."""
    cfg = _complete_config(tmp_path)
    crawler = WebCrawler(config=cfg)
    assert crawler.http_fetcher._fetch_retry == int(cfg["fetch_retry"])
    assert crawler.http_fetcher._allowlist == tuple(cfg["allowed_private_hosts"])
    assert crawler.http_fetcher._max_body_bytes == int(cfg["max_body_bytes"])


def test_orchestrator_effective_values_for_its_required_keys(tmp_path: Path) -> None:
    """CrawlOrchestrator holds the parse point's value for its one required key (REQ-007); the depth bound is no longer held here, it lives in the LinkDiscovery owner (crawlrev004)."""
    cfg = _complete_config(tmp_path)
    crawler = WebCrawler(config=cfg)
    assert crawler.orchestrator._crawl_delay == float(cfg["crawl_delay"])


def test_content_extractor_effective_value_for_min_chunk(tmp_path: Path) -> None:
    """ContentExtractor holds the parse point's value for its required key (REQ-007)."""
    cfg = _complete_config(tmp_path)
    crawler = WebCrawler(config=cfg)
    assert crawler.content_extractor._min_chunk == int(cfg["min_chunk"])

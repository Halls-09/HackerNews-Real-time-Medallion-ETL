"""Fault-tolerant concurrent extractor for the Hacker News REST API."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from hn_platform.config import Settings

logger = logging.getLogger("hn_platform.extract")


class HackerNewsExtractor:
    """Fetches top stories concurrently with retry, exponential backoff, and timeout guards."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=self.settings.max_retries,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(
            max_retries=retry,
            pool_connections=self.settings.max_workers,
            pool_maxsize=self.settings.max_workers * 2,
        )
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        session.headers.update({"User-Agent": "HN-DataPulse-ETL/1.0"})
        return session

    def fetch_top_story_ids(self, limit: int) -> list[int]:
        url = f"{self.settings.hn_api_base}/topstories.json"
        response = self.session.get(url, timeout=self.settings.request_timeout_sec)
        response.raise_for_status()
        ids = response.json()
        if not isinstance(ids, list):
            raise ValueError("Unexpected response format from topstories endpoint")
        return [int(story_id) for story_id in ids[:limit]]

    def _fetch_item(self, item_id: int) -> dict[str, Any] | None:
        url = f"{self.settings.hn_api_base}/item/{item_id}.json"
        for attempt in range(1, self.settings.max_retries + 1):
            try:
                resp = self.session.get(url, timeout=self.settings.request_timeout_sec)
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, dict):
                        return data
                    return None
                logger.warning("Item %s returned status %s", item_id, resp.status_code)
            except requests.RequestException as exc:
                logger.warning(
                    "Item %s fetch failed (attempt %d/%d): %s",
                    item_id,
                    attempt,
                    self.settings.max_retries,
                    exc,
                )
            time.sleep(0.3 * attempt)
        return None

    def extract(self, limit: int | None = None) -> list[dict[str, Any]]:
        """Extract top N stories concurrently with per-item fault isolation."""
        target_limit = limit or self.settings.default_story_limit
        story_ids = self.fetch_top_story_ids(target_limit)

        results: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=self.settings.max_workers) as pool:
            futures = {pool.submit(self._fetch_item, sid): sid for sid in story_ids}
            for future in as_completed(futures):
                item = future.result()
                if item:
                    results.append(item)

        # Preserve original ranking order
        rank_map = {sid: idx + 1 for idx, sid in enumerate(story_ids)}
        results.sort(key=lambda r: rank_map.get(int(r.get("id", 0)), 9999))
        logger.info("Extracted %d/%d Hacker News stories", len(results), len(story_ids))
        return results

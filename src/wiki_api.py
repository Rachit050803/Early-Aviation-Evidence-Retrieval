"""Polite MediaWiki API client: descriptive User-Agent, minimum gap between requests, maxlag, retries."""
from __future__ import annotations

import time
from typing import Any

import requests

RETRY_STATUS = {429, 500, 502, 503, 504}


class WikiAPIError(RuntimeError):
    """Raised when the API returns an error or keeps failing after retries."""


class WikiClient:
    """Minimal GET client for the MediaWiki Action API."""

    def __init__(
        self,
        api_url: str,
        user_agent: str,
        min_interval_s: float = 1.0,
        maxlag_s: int = 5,
        max_retries: int = 3,
        timeout_s: float = 30.0,
    ) -> None:
        self.api_url = api_url
        self.min_interval_s = min_interval_s
        self.maxlag_s = maxlag_s
        self.max_retries = max_retries
        self.timeout_s = timeout_s
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent
        self._last_request: float | None = None
        self.n_requests = 0

    @classmethod
    def from_config(cls, cfg: dict[str, Any]) -> "WikiClient":
        """Build a client from the `wikipedia` section of config.yaml."""
        w = cfg["wikipedia"]
        return cls(
            api_url=w["api_url"],
            user_agent=w["user_agent"],
            min_interval_s=float(w["min_request_interval_s"]),
            maxlag_s=int(w["maxlag_s"]),
            max_retries=int(w["max_retries"]),
            timeout_s=float(w["timeout_s"]),
        )

    def _throttle(self) -> None:
        """Sleep so consecutive requests are at least `min_interval_s` apart."""
        if self._last_request is not None:
            gap = time.monotonic() - self._last_request
            if gap < self.min_interval_s:
                time.sleep(self.min_interval_s - gap)

    @staticmethod
    def _backoff(attempt: int, retry_after: str | None) -> None:
        """Wait before a retry: honour Retry-After, else exponential (2, 4, 8 s ...)."""
        try:
            wait = float(retry_after) if retry_after else 0.0
        except ValueError:
            wait = 0.0
        time.sleep(max(wait, 2.0 * 2**attempt))

    def get(self, params: dict[str, Any]) -> dict[str, Any]:
        """Send one GET request (formatversion=2 JSON) and return the decoded response."""
        query = {"format": "json", "formatversion": "2", "maxlag": self.maxlag_s, **params}
        last_error = "unknown"
        for attempt in range(self.max_retries + 1):
            self._throttle()
            try:
                resp = self.session.get(self.api_url, params=query, timeout=self.timeout_s)
            except requests.RequestException as exc:
                last_error = repr(exc)
                self._last_request = time.monotonic()
                self._backoff(attempt, None)
                continue
            self._last_request = time.monotonic()
            self.n_requests += 1
            if resp.status_code in RETRY_STATUS:
                last_error = f"HTTP {resp.status_code}"
                self._backoff(attempt, resp.headers.get("Retry-After"))
                continue
            resp.raise_for_status()
            data = resp.json()
            err = data.get("error")
            if err and err.get("code") == "maxlag":
                last_error = "maxlag"
                self._backoff(attempt, resp.headers.get("Retry-After"))
                continue
            if err:
                raise WikiAPIError(f"{err.get('code')}: {err.get('info')}")
            return data
        raise WikiAPIError(f"gave up after {self.max_retries + 1} attempts: {last_error}")

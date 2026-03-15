from __future__ import annotations

import logging
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)
_SKIP_BROWSER_BACKENDS = False


def fetch_page(
    url: str,
    *,
    prefer_browser: bool,
    wait_selector: str | None = None,
    timeout_ms: int = 45_000,
    wait_ms: int = 1_200,
) -> tuple[Any, str]:
    """Fetch a page and return the Scrapling response plus the backend name."""

    global _SKIP_BROWSER_BACKENDS
    candidates: list[tuple[str, Callable[[str], Any]]] = []
    if prefer_browser and not _SKIP_BROWSER_BACKENDS:
        candidates.extend(
            [
                ("stealthy", lambda target: _fetch_with_stealth(target, wait_selector, timeout_ms, wait_ms)),
                ("dynamic", lambda target: _fetch_with_dynamic(target, wait_selector, timeout_ms, wait_ms)),
            ]
        )
    candidates.append(("fetcher", lambda target: _fetch_with_fetcher(target, timeout_ms)))

    failures: list[str] = []
    for name, fetcher in candidates:
        try:
            response = fetcher(url)
            return response, name
        except Exception as exc:  # pragma: no cover - exercised in integration usage
            failures.append(f"{name}: {exc}")
            LOGGER.warning("Fetcher backend %s failed: %s", name, exc)
            if name in {"stealthy", "dynamic"} and _looks_like_missing_browser(exc):
                _SKIP_BROWSER_BACKENDS = True

    details = "; ".join(failures) if failures else "no backend was attempted"
    raise RuntimeError(
        "Failed to fetch page. Install project dependencies with "
        "`python -m pip install -e .[dev]`, then run "
        "`python -m playwright install chromium` and `python -m patchright install chromium`. "
        f"Backend errors: {details}"
    )


def _fetch_with_fetcher(url: str, timeout_ms: int):
    from scrapling import Fetcher

    return Fetcher.get(url, timeout=max(1, timeout_ms // 1000))


def _fetch_with_dynamic(url: str, wait_selector: str | None, timeout_ms: int, wait_ms: int):
    from scrapling import DynamicFetcher

    return DynamicFetcher.fetch(
        url,
        headless=True,
        timeout=timeout_ms,
        wait=wait_ms,
        wait_selector=wait_selector,
        disable_resources=False,
    )


def _fetch_with_stealth(url: str, wait_selector: str | None, timeout_ms: int, wait_ms: int):
    from scrapling import StealthyFetcher

    return StealthyFetcher.fetch(
        url,
        headless=True,
        timeout=timeout_ms,
        wait=wait_ms,
        wait_selector=wait_selector,
        disable_resources=False,
    )


def _looks_like_missing_browser(error: Exception) -> bool:
    message = str(error)
    return "Executable doesn't exist" in message or "playwright install" in message.lower()

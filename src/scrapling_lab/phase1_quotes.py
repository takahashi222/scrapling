from __future__ import annotations

import logging
import time
from pathlib import Path
from urllib.parse import urljoin

from .backends import fetch_page
from .models import QuoteItem
from .utils import clean_text, export_records

LOGGER = logging.getLogger(__name__)


def parse_quotes_page(response) -> tuple[list[QuoteItem], str | None]:
    quotes: list[QuoteItem] = []
    for node in response.css(".quote"):
        text = clean_text(node.css(".text::text").get())
        author = clean_text(node.css(".author::text").get())
        tags = [clean_text(tag) for tag in node.css(".tags .tag::text").getall()]
        if not text or not author:
            continue
        quotes.append(
            QuoteItem(
                text=text,
                author=author,
                tags=[tag for tag in tags if tag],
                source_url=response.url,
            )
        )

    next_href = response.css("li.next a::attr(href)").get()
    next_url = urljoin(response.url, str(next_href)) if next_href else None
    return quotes, next_url


def crawl_quotes(base_url: str, pages: int = 2, delay_seconds: float = 1.0) -> list[QuoteItem]:
    seen: set[tuple[str, str]] = set()
    records: list[QuoteItem] = []
    next_url: str | None = base_url

    for page_index in range(pages):
        if not next_url:
            break
        response, backend = fetch_page(next_url, prefer_browser=False)
        LOGGER.info("Phase 1 page %s fetched with backend=%s", page_index + 1, backend)
        page_quotes, next_url = parse_quotes_page(response)
        for quote in page_quotes:
            key = (quote.text, quote.author)
            if key in seen:
                continue
            seen.add(key)
            records.append(quote)
        if next_url and page_index < pages - 1:
            time.sleep(delay_seconds)

    return records


def run_phase1(output: str | Path, pages: int = 2, delay_seconds: float = 1.0) -> Path:
    records = crawl_quotes("https://quotes.toscrape.com", pages=pages, delay_seconds=delay_seconds)
    return export_records(records, output)

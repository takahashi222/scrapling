from __future__ import annotations

import logging
import re
import time
from dataclasses import replace
from pathlib import Path
from urllib.parse import quote_plus

from .backends import fetch_page
from .models import AmazonChairRecord
from .utils import (
    canonical_amazon_product_url,
    clean_text,
    export_records,
    extract_rank_numbers,
    now_iso,
    parse_bought_count,
    parse_float,
    parse_int,
    parse_price,
)

LOGGER = logging.getLogger(__name__)

BOUGHT_PATTERN = re.compile(r"(\d+(?:\.\d+)?\s*[KM]?\+?\s+bought in past month)", re.IGNORECASE)


def amazon_search_url(query: str, page: int) -> str:
    return f"https://www.amazon.com/s?k={quote_plus(query)}&page={page}"


def is_sponsored(node) -> bool:
    return bool(node.css(".puis-sponsored-label-text, [aria-label*='Sponsored']").length)


def parse_search_results(response) -> list[AmazonChairRecord]:
    records: list[AmazonChairRecord] = []
    fetched_at = now_iso()

    for node in response.css('div[data-component-type="s-search-result"]'):
        asin = clean_text(node.attrib.get("data-asin", ""))
        if not asin or is_sponsored(node):
            continue

        href = (
            node.css("a[href*='/dp/']::attr(href)").get()
            or node.css("h2 a::attr(href)").get()
        )
        if not href:
            continue

        title = clean_text(
            node.css("h2 a span::text").get()
            or node.css("h2 span::text").get()
            or node.css("a.a-link-normal span::text").get()
        )
        bought_text = clean_text(node.get_all_text(separator=" ", strip=True).re_first(BOUGHT_PATTERN, default=""))
        rating = parse_float(node.css("span.a-icon-alt::text").get())
        review_count = parse_int(node.get_all_text(separator=" ", strip=True).re_first(r"\(?[\d,]+\)?\s+ratings?", default=""))
        price = parse_price(node.css("span.a-price span.a-offscreen::text").get())

        record = AmazonChairRecord(
            asin=asin,
            title=title,
            price=price,
            rating=rating,
            review_count=review_count,
            bought_past_month_text=bought_text,
            best_seller_rank_text="",
            product_url=canonical_amazon_product_url(asin),
            fetched_at=fetched_at,
            sales_proxy_score=0.0,
            sales_proxy_note="Signals collected from search results only.",
        )
        records.append(apply_sales_proxy(record))

    return records


def parse_detail_signals(response) -> dict[str, object]:
    title = clean_text(response.css("#productTitle::text").get())
    price = parse_price(response.css("span.a-price span.a-offscreen::text").get())
    rating = parse_float(response.css("#acrPopover::attr(title)").get() or response.css("span.a-icon-alt::text").get())
    review_count = parse_int(response.css("#acrCustomerReviewText::text").get())
    bought_text = clean_text(response.get_all_text(separator=" ", strip=True).re_first(BOUGHT_PATTERN, default=""))

    best_seller_rank = ""
    rank_nodes = response.css("#productDetails_detailBullets_sections1 tr, #detailBullets_feature_div li, #detailBulletsWrapper_feature_div li")
    for node in rank_nodes:
        text = clean_text(node.get_all_text(separator=" ", strip=True))
        if "Best Sellers Rank" in text:
            matches = re.findall(r"#\d[\d,]* in [^#\(\)]+", text)
            best_seller_rank = " | ".join(clean_text(match) for match in matches) if matches else text
            break

    return {
        "title": title,
        "price": price,
        "rating": rating,
        "review_count": review_count,
        "bought_past_month_text": bought_text,
        "best_seller_rank_text": best_seller_rank,
    }


def enrich_with_detail(record: AmazonChairRecord, response) -> AmazonChairRecord:
    detail = parse_detail_signals(response)
    merged = replace(
        record,
        title=detail["title"] or record.title,
        price=detail["price"] if detail["price"] is not None else record.price,
        rating=detail["rating"] if detail["rating"] is not None else record.rating,
        review_count=detail["review_count"] if detail["review_count"] is not None else record.review_count,
        bought_past_month_text=detail["bought_past_month_text"] or record.bought_past_month_text,
        best_seller_rank_text=detail["best_seller_rank_text"] or record.best_seller_rank_text,
    )
    return apply_sales_proxy(merged)


def apply_sales_proxy(record: AmazonChairRecord) -> AmazonChairRecord:
    score = 0.0
    notes: list[str] = []

    bought_count = parse_bought_count(record.bought_past_month_text)
    if bought_count is not None:
        if bought_count >= 2_000:
            score += 45
        elif bought_count >= 1_000:
            score += 38
        elif bought_count >= 500:
            score += 30
        elif bought_count >= 200:
            score += 22
        elif bought_count >= 100:
            score += 16
        else:
            score += 8
        notes.append(f"recent demand signal: {record.bought_past_month_text}")

    if record.review_count is not None:
        if record.review_count >= 5_000:
            score += 20
        elif record.review_count >= 1_000:
            score += 15
        elif record.review_count >= 300:
            score += 10
        elif record.review_count >= 100:
            score += 6
        else:
            score += 3
        notes.append(f"review count: {record.review_count}")

    if record.rating is not None:
        if record.rating >= 4.6:
            score += 15
        elif record.rating >= 4.3:
            score += 12
        elif record.rating >= 4.0:
            score += 9
        elif record.rating >= 3.5:
            score += 5
        else:
            score += 2
        notes.append(f"rating: {record.rating:.1f}")

    ranks = extract_rank_numbers(record.best_seller_rank_text)
    if ranks:
        best_rank = min(ranks)
        if best_rank <= 10:
            score += 20
        elif best_rank <= 50:
            score += 16
        elif best_rank <= 200:
            score += 12
        elif best_rank <= 1_000:
            score += 8
        elif best_rank <= 5_000:
            score += 4
        notes.append(f"best seller rank: {record.best_seller_rank_text}")

    if record.price is not None:
        notes.append(f"observed price: {record.price:.2f}")

    if not notes:
        notes.append("Only sparse public signals found.")

    return replace(record, sales_proxy_score=round(score, 2), sales_proxy_note="; ".join(notes))


def crawl_amazon_chairs(
    query: str,
    pages: int = 1,
    delay_seconds: float = 1.5,
    detail_limit: int = 8,
) -> list[AmazonChairRecord]:
    records: list[AmazonChairRecord] = []

    for page_number in range(1, pages + 1):
        search_url = amazon_search_url(query, page_number)
        response, backend = fetch_page(
            search_url,
            prefer_browser=True,
            wait_selector='div[data-component-type="s-search-result"]',
        )
        LOGGER.info("Amazon search page %s fetched with backend=%s", page_number, backend)
        records.extend(parse_search_results(response))
        if page_number < pages:
            time.sleep(delay_seconds)

    deduped: dict[str, AmazonChairRecord] = {record.asin: record for record in records}
    final_records: list[AmazonChairRecord] = []
    records_for_detail = list(deduped.values())[: max(0, detail_limit)]
    for index, record in enumerate(records_for_detail, start=1):
        try:
            detail_response, backend = fetch_page(
                record.product_url,
                prefer_browser=True,
                wait_selector="#productTitle",
            )
            LOGGER.info("Amazon detail %s (%s) fetched with backend=%s", index, record.asin, backend)
            final_records.append(enrich_with_detail(record, detail_response))
        except Exception as exc:
            LOGGER.warning("Amazon detail %s (%s) failed: %s", index, record.asin, exc)
            final_records.append(record)
        time.sleep(delay_seconds)

    return sorted(
        final_records,
        key=lambda item: (
            -item.sales_proxy_score,
            -(item.review_count or 0),
            -(item.rating or 0.0),
        ),
    )


def run_phase2(
    output: str | Path,
    query: str = "gaming chair",
    pages: int = 1,
    delay_seconds: float = 1.5,
    detail_limit: int = 8,
) -> Path:
    records = crawl_amazon_chairs(
        query=query,
        pages=pages,
        delay_seconds=delay_seconds,
        detail_limit=detail_limit,
    )
    return export_records(records, output)

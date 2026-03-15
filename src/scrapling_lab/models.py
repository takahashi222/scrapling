from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class QuoteItem:
    text: str
    author: str
    tags: list[str]
    source_url: str


@dataclass(slots=True)
class AmazonChairRecord:
    asin: str
    title: str
    price: Optional[float]
    rating: Optional[float]
    review_count: Optional[int]
    bought_past_month_text: str
    best_seller_rank_text: str
    product_url: str
    fetched_at: str
    sales_proxy_score: float
    sales_proxy_note: str


@dataclass(slots=True)
class AIAnalysisResult:
    model: str
    created_at: str
    prompt: str
    markdown: str

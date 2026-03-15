from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path

from openai import OpenAI

from .models import AIAnalysisResult, AmazonChairRecord
from .utils import load_dotenv, now_iso, read_csv_rows


def load_ai_settings() -> tuple[str, str, str]:
    load_dotenv()
    api_key = os.getenv("AI_API_KEY", "").strip()
    base_url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip()
    model = os.getenv("AI_MODEL", "").strip()

    if not api_key:
        raise ValueError("Missing AI_API_KEY. Create a .env file or export the variable first.")
    if not model:
        raise ValueError("Missing AI_MODEL. Set it in .env or the shell before running phase3.")

    return api_key, base_url, model


def load_amazon_records(input_path: str | Path) -> list[AmazonChairRecord]:
    rows = read_csv_rows(input_path)
    records: list[AmazonChairRecord] = []
    for row in rows:
        records.append(
            AmazonChairRecord(
                asin=row["asin"],
                title=row["title"],
                price=float(row["price"]) if row.get("price") else None,
                rating=float(row["rating"]) if row.get("rating") else None,
                review_count=int(row["review_count"]) if row.get("review_count") else None,
                bought_past_month_text=row.get("bought_past_month_text", ""),
                best_seller_rank_text=row.get("best_seller_rank_text", ""),
                product_url=row["product_url"],
                fetched_at=row["fetched_at"],
                sales_proxy_score=float(row["sales_proxy_score"]),
                sales_proxy_note=row["sales_proxy_note"],
            )
        )
    return records


def summarize_records(records: list[AmazonChairRecord], top_n: int = 5) -> dict[str, object]:
    ranked = sorted(records, key=lambda item: item.sales_proxy_score, reverse=True)
    top_items = [
        {
            "asin": item.asin,
            "title": item.title,
            "price": item.price,
            "rating": item.rating,
            "review_count": item.review_count,
            "bought_past_month_text": item.bought_past_month_text,
            "best_seller_rank_text": item.best_seller_rank_text,
            "sales_proxy_score": item.sales_proxy_score,
        }
        for item in ranked[:top_n]
    ]

    price_bands = Counter()
    rating_bands: dict[str, list[float]] = defaultdict(list)
    anomalies: list[dict[str, object]] = []

    for item in records:
        if item.price is not None:
            if item.price < 100:
                price_bands["<100"] += 1
            elif item.price < 200:
                price_bands["100-199"] += 1
            elif item.price < 300:
                price_bands["200-299"] += 1
            else:
                price_bands["300+"] += 1

        if item.rating is not None:
            if item.rating >= 4.5:
                band = "4.5+"
            elif item.rating >= 4.0:
                band = "4.0-4.4"
            else:
                band = "<4.0"
            rating_bands[band].append(item.sales_proxy_score)

        if (item.review_count or 0) > 2_000 and (item.rating or 0) < 4.0:
            anomalies.append(
                {
                    "asin": item.asin,
                    "title": item.title,
                    "reason": "High review count but rating below 4.0",
                }
            )
        elif item.sales_proxy_score >= 40 and not item.bought_past_month_text:
            anomalies.append(
                {
                    "asin": item.asin,
                    "title": item.title,
                    "reason": "High proxy score without explicit bought-in-past-month text",
                }
            )

    rating_vs_score = {
        band: round(sum(values) / len(values), 2)
        for band, values in rating_bands.items()
        if values
    }

    return {
        "count": len(records),
        "top_items": top_items,
        "price_bands": dict(price_bands),
        "rating_vs_score": rating_vs_score,
        "anomalies": anomalies[:5],
    }


def build_prompt(summary: dict[str, object]) -> str:
    payload = json.dumps(summary, ensure_ascii=False, indent=2)
    return (
        "你是一名电商选品分析师。请基于下面的亚马逊电竞椅公开信号数据摘要，"
        "输出一份中文 Markdown 报告，并严格包含以下五个部分：\n"
        "1. 热销候选 Top N\n"
        "2. 价格带分布\n"
        "3. 评分与销量代理关系\n"
        "4. 异常样本\n"
        "5. 选品建议\n\n"
        "要求：\n"
        "- 明确说明这不是 Amazon 精确销量，而是基于公开信号的代理分析。\n"
        "- 结论要引用摘要中的字段，不要编造不可见数据。\n"
        "- 用简洁、专业、可执行的中文。\n\n"
        f"数据摘要：\n{payload}"
    )


def generate_report_from_client(records: list[AmazonChairRecord], client: OpenAI, model: str) -> AIAnalysisResult:
    summary = summarize_records(records)
    prompt = build_prompt(summary)
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": "You analyze ecommerce scraping output and write concise Chinese reports.",
            },
            {"role": "user", "content": prompt},
        ],
    )
    message = response.choices[0].message.content or ""
    markdown = message.strip()
    if not markdown:
        raise RuntimeError("The model returned an empty analysis.")
    return AIAnalysisResult(model=model, created_at=now_iso(), prompt=prompt, markdown=markdown)


def run_phase3(input_path: str | Path, output: str | Path) -> Path:
    api_key, base_url, model = load_ai_settings()
    records = load_amazon_records(input_path)
    client = OpenAI(api_key=api_key, base_url=base_url)
    result = generate_report_from_client(records, client, model)
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(result.markdown, encoding="utf-8")
    return output_path

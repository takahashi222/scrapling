from pathlib import Path

from scrapling.parser import Selector

from scrapling_lab.phase2_amazon import apply_sales_proxy, enrich_with_detail, parse_detail_signals, parse_search_results


class FakeResponse(Selector):
    def __init__(self, html: str, url: str):
        super().__init__(content=html, url=url)
        self.status = 200


def fixture_text(name: str) -> str:
    return Path("tests/fixtures", name).read_text(encoding="utf-8")


def test_parse_search_results_skips_sponsored_and_extracts_public_fields():
    response = FakeResponse(fixture_text("amazon_search_sample.html"), "https://www.amazon.com/s?k=gaming+chair")
    records = parse_search_results(response)

    assert len(records) == 1
    record = records[0]
    assert record.asin == "B0TEST1234"
    assert record.title == "GTPLAYER Gaming Chair with Footrest"
    assert record.price == 189.99
    assert record.rating == 4.4
    assert record.review_count == 1234
    assert record.bought_past_month_text == "500+ bought in past month"
    assert record.sales_proxy_score > 0


def test_parse_detail_and_enrich_record():
    search_response = FakeResponse(fixture_text("amazon_search_sample.html"), "https://www.amazon.com/s?k=gaming+chair")
    base_record = parse_search_results(search_response)[0]
    detail_response = FakeResponse(fixture_text("amazon_detail_sample.html"), "https://www.amazon.com/dp/B0TEST1234")

    detail = parse_detail_signals(detail_response)
    enriched = enrich_with_detail(base_record, detail_response)

    assert detail["best_seller_rank_text"] == "#1,412 in Home & Kitchen | #2 in Computer Gaming Chairs"
    assert enriched.best_seller_rank_text.endswith("Computer Gaming Chairs")
    assert "best seller rank" in enriched.sales_proxy_note.lower()


def test_sales_proxy_is_explainable():
    response = FakeResponse(fixture_text("amazon_search_sample.html"), "https://www.amazon.com/s?k=gaming+chair")
    record = parse_search_results(response)[0]
    scored = apply_sales_proxy(record)

    assert scored.sales_proxy_score >= 40
    assert "recent demand signal" in scored.sales_proxy_note.lower()

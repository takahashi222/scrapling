import pytest

from scrapling_lab.models import AmazonChairRecord
from scrapling_lab.phase3_ai import build_prompt, generate_report_from_client, load_ai_settings, summarize_records


class FakeCompletions:
    def create(self, **kwargs):
        self.kwargs = kwargs
        message = type("Message", (), {"content": "# 热销候选 Top N\n- GTPLAYER"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


class FakeClient:
    def __init__(self):
        self.chat = type("Chat", (), {"completions": FakeCompletions()})()


def sample_records() -> list[AmazonChairRecord]:
    return [
        AmazonChairRecord(
            asin="B0TEST1234",
            title="GTPLAYER Gaming Chair",
            price=189.99,
            rating=4.4,
            review_count=1234,
            bought_past_month_text="500+ bought in past month",
            best_seller_rank_text="#2 in Computer Gaming Chairs",
            product_url="https://www.amazon.com/dp/B0TEST1234",
            fetched_at="2026-03-08T10:00:00+00:00",
            sales_proxy_score=57.0,
            sales_proxy_note="recent demand signal: 500+ bought in past month",
        )
    ]


def test_load_ai_settings_requires_key(monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.setenv("AI_MODEL", "gpt-4.1-mini")

    with pytest.raises(ValueError, match="AI_API_KEY"):
        load_ai_settings()


def test_build_prompt_contains_required_sections():
    summary = summarize_records(sample_records())
    prompt = build_prompt(summary)

    assert "热销候选 Top N" in prompt
    assert "不是 Amazon 精确销量" in prompt


def test_generate_report_from_client_returns_markdown():
    result = generate_report_from_client(sample_records(), FakeClient(), "fake-model")

    assert result.model == "fake-model"
    assert result.markdown.startswith("# 热销候选 Top N")

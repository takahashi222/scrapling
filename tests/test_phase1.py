from pathlib import Path

from scrapling.parser import Selector

from scrapling_lab.models import QuoteItem
from scrapling_lab.phase1_quotes import parse_quotes_page, run_phase1


class FakeResponse(Selector):
    def __init__(self, html: str, url: str):
        super().__init__(content=html, url=url)
        self.status = 200


def fixture_text(name: str) -> str:
    return Path("tests/fixtures", name).read_text(encoding="utf-8")


def test_parse_quotes_page_extracts_quotes_and_next_url():
    response = FakeResponse(fixture_text("quotes_page_1.html"), "https://quotes.toscrape.com/")
    records, next_url = parse_quotes_page(response)

    assert len(records) == 2
    assert isinstance(records[0], QuoteItem)
    assert records[0].author == "Linus Torvalds"
    assert records[0].tags == ["code", "linux"]
    assert next_url == "https://quotes.toscrape.com/page/2/"


def test_phase1_cli_writes_csv(monkeypatch, tmp_path):
    sample = [
        QuoteItem(text="A", author="B", tags=["x"], source_url="https://quotes.toscrape.com/"),
    ]

    monkeypatch.setattr("scrapling_lab.phase1_quotes.crawl_quotes", lambda *args, **kwargs: sample)
    output_path = tmp_path / "quotes.csv"

    written = run_phase1(output=output_path)

    assert written == output_path
    content = output_path.read_text(encoding="utf-8-sig")
    assert "author" in content
    assert "B" in content

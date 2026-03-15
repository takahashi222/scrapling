from __future__ import annotations

import csv
import json
import logging
import os
import re
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, TypeVar
from urllib.parse import urljoin

T = TypeVar("T")

LOGGER = logging.getLogger("scrapling_lab")


def configure_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(message)s")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_parent(path: str | Path) -> Path:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path


def export_records(records: Iterable[object], output_path: str | Path) -> Path:
    path = ensure_parent(output_path)
    records = list(records)
    suffix = path.suffix.lower()
    if suffix == ".json":
        payload = [to_dict(record) for record in records]
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    payload = [to_dict(record) for record in records]
    fieldnames = list(payload[0].keys()) if payload else []
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(payload)
    return path


def read_csv_rows(input_path: str | Path) -> list[dict[str, str]]:
    with Path(input_path).open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def to_dict(record: object) -> dict[str, object]:
    if is_dataclass(record):
        return asdict(record)
    raise TypeError(f"Unsupported record type: {type(record)!r}")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def parse_price(value: str | None) -> float | None:
    if not value:
        return None
    match = re.search(r"(\d[\d,]*)(?:\.(\d+))?", value.replace("\xa0", " "))
    if not match:
        return None
    whole = match.group(1).replace(",", "")
    fraction = match.group(2) or "0"
    try:
        return float(f"{whole}.{fraction}")
    except ValueError:
        return None


def parse_int(value: str | None) -> int | None:
    if not value:
        return None
    digits = re.sub(r"[^\d]", "", value)
    if not digits:
        return None
    return int(digits)


def parse_float(value: str | None) -> float | None:
    if not value:
        return None
    match = re.search(r"\d+(?:\.\d+)?", value)
    return float(match.group(0)) if match else None


def parse_bought_count(value: str | None) -> int | None:
    if not value:
        return None
    cleaned = value.replace(",", "").upper()
    match = re.search(r"(\d+(?:\.\d+)?)\s*([KM]?)\+?\s*BOUGHT", cleaned)
    if not match:
        return None
    base = float(match.group(1))
    multiplier = match.group(2)
    if multiplier == "K":
        base *= 1_000
    elif multiplier == "M":
        base *= 1_000_000
    return int(base)


def extract_rank_numbers(value: str | None) -> list[int]:
    if not value:
        return []
    return [int(match.replace(",", "")) for match in re.findall(r"#([\d,]+)", value)]


def canonical_amazon_product_url(asin: str) -> str:
    return urljoin("https://www.amazon.com", f"/dp/{asin}")


def load_dotenv(dotenv_path: str | Path = ".env") -> None:
    path = Path(dotenv_path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())

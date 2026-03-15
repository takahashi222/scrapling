from __future__ import annotations

import argparse

from .phase1_quotes import run_phase1
from .phase2_amazon import run_phase2
from .phase3_ai import run_phase3
from .utils import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Three-phase Scrapling learning project.")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    phase1 = subparsers.add_parser("phase1", help="Crawl quotes.toscrape.com for beginner practice.")
    phase1.add_argument("--output", default="outputs/phase1_quotes.csv")
    phase1.add_argument("--pages", type=int, default=2)
    phase1.add_argument("--delay", type=float, default=1.0)

    phase2 = subparsers.add_parser("phase2", help="Collect Amazon gaming chair public signals.")
    phase2.add_argument("--output", default="outputs/phase2_amazon.csv")
    phase2.add_argument("--query", default="gaming chair")
    phase2.add_argument("--pages", type=int, default=1)
    phase2.add_argument("--delay", type=float, default=1.5)
    phase2.add_argument("--detail-limit", type=int, default=8)

    phase3 = subparsers.add_parser("phase3", help="Send phase2 CSV to an OpenAI-compatible model.")
    phase3.add_argument("--input", required=True)
    phase3.add_argument("--output", default="outputs/phase3_report.md")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(verbose=args.verbose)

    if args.command == "phase1":
        path = run_phase1(output=args.output, pages=args.pages, delay_seconds=args.delay)
    elif args.command == "phase2":
        path = run_phase2(
            output=args.output,
            query=args.query,
            pages=args.pages,
            delay_seconds=args.delay,
            detail_limit=args.detail_limit,
        )
    else:
        path = run_phase3(input_path=args.input, output=args.output)

    print(path)
    return 0

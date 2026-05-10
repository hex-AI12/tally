"""CLI entry point for tally."""
from __future__ import annotations

import argparse
import re
import sys
from typing import TextIO

from . import __version__
from .counter import TallyConfig, compute_numeric_stats, count_lines
from .formatter import format_csv, format_json, format_numeric_stats, format_table


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer value: {value}") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def non_negative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer value: {value}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be 0 or greater")
    return parsed


def non_empty_string(value: str) -> str:
    if value == "":
        raise argparse.ArgumentTypeError("must not be empty")
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tally",
        description=(
            "Count frequency of lines from stdin (or a file). "
            "Like `sort | uniq -c` but with percentages, bars, and stats."
        ),
        epilog="""
examples:
  cat access.log | tally
  cat access.log | tally -f 6         # count field 7 (0-indexed)
  cat errors.log | tally --top 10
  cat data.txt | tally --numeric
  cat access.log | tally --include 'ERROR' --top 5
  cat data.csv | tally -f 2 -d ','
  cat data.txt | tally --json
  cat data.txt | tally --csv
""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p.add_argument(
        "file",
        nargs="?",
        default=None,
        help="Input file (default: stdin)",
    )

    # Field selection
    p.add_argument(
        "--field", "-f",
        type=non_negative_int,
        default=None,
        metavar="N",
        help="Extract field N (0-indexed) instead of whole line",
    )
    p.add_argument(
        "--delimiter", "-d",
        type=non_empty_string,
        default="\t",
        metavar="DELIM",
        help="Field delimiter (default: tab)",
    )

    # Filtering
    p.add_argument(
        "--include", "-i",
        metavar="REGEX",
        default=None,
        help="Only count lines matching this regex",
    )
    p.add_argument(
        "--exclude", "-e",
        metavar="REGEX",
        default=None,
        help="Skip lines matching this regex",
    )
    p.add_argument(
        "--no-skip-blank",
        action="store_true",
        help="Include blank lines in count",
    )
    p.add_argument(
        "--case-insensitive", "-I",
        action="store_true",
        help="Case-insensitive counting",
    )

    # Output control
    output_group = p.add_mutually_exclusive_group()
    output_group.add_argument(
        "--top", "-n",
        type=positive_int,
        metavar="N",
        default=None,
        help="Show only the top N most frequent values",
    )
    output_group.add_argument(
        "--bottom",
        type=positive_int,
        metavar="N",
        default=None,
        help="Show only the bottom N least frequent values",
    )

    # Output format
    fmt_group = p.add_mutually_exclusive_group()
    fmt_group.add_argument("--json", action="store_true", help="Output as JSON")
    fmt_group.add_argument("--csv", action="store_true", help="Output as CSV")

    p.add_argument(
        "--numeric",
        action="store_true",
        help="Treat values as numbers and show descriptive stats",
    )
    p.add_argument(
        "--no-bar",
        action="store_true",
        help="Hide the distribution bar chart",
    )
    p.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output",
    )
    p.add_argument(
        "--version", "-V",
        action="version",
        version=f"tally {__version__}",
    )

    return p


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Input source
    if args.file is not None:
        try:
            source: TextIO = open(args.file, "r", encoding="utf-8")
        except OSError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 2
    elif not sys.stdin.isatty():
        source = sys.stdin
    else:
        parser.print_help()
        return 2

    config = TallyConfig(
        field=args.field,
        delimiter=args.delimiter,
        case_sensitive=not args.case_insensitive,
        skip_blank=not args.no_skip_blank,
        include_pattern=args.include,
        exclude_pattern=args.exclude,
        numeric=args.numeric,
    )

    try:
        result = count_lines(source, config)
    except KeyboardInterrupt:
        return 130
    except (ValueError, re.error) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    if result.total_counted == 0:
        print("(no data to tally)", file=sys.stderr)
        return 1

    # Build item list
    if args.bottom is not None:
        items = result.bottom(args.bottom)
    else:
        items = result.top(args.top)  # top(None) = all, sorted

    # Numeric stats
    stats = compute_numeric_stats(result) if args.numeric else None

    # Output
    _out = out or sys.stdout
    if args.json:
        format_json(result, items, stats=stats, out=_out)
    elif args.csv:
        format_csv(result, items, out=_out)
    else:
        format_table(
            result,
            items,
            show_bar=not args.no_bar,
            no_color=args.no_color,
            out=_out,
        )
        if stats:
            format_numeric_stats(stats, no_color=args.no_color, out=_out)

    return 0


if __name__ == "__main__":
    sys.exit(main())

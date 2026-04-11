"""Output formatters for tally results."""
from __future__ import annotations

import json
import sys
from typing import TextIO

from .counter import NumericStats, TallyResult


# ANSI
_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"


def _use_color(no_color: bool) -> bool:
    return not no_color and sys.stdout.isatty()


def _bar(fraction: float, width: int = 20) -> str:
    filled = round(fraction * width)
    return "█" * filled + "░" * (width - filled)


def format_table(
    result: TallyResult,
    items: list[tuple[str, int]],
    *,
    show_bar: bool = True,
    no_color: bool = False,
    out: TextIO = sys.stdout,
) -> None:
    """Render a formatted frequency table."""
    if not items:
        print("(no data)", file=out)
        return

    color = _use_color(no_color)
    max_key_len = max(len(k) for k, _ in items)
    max_key_len = max(max_key_len, 5)  # min column width

    # Header
    header = f"{'VALUE':<{max_key_len}}  {'COUNT':>8}  {'PCT':>7}"
    if show_bar:
        header += f"  {'DISTRIBUTION'}"
    if color:
        print(f"{_BOLD}{header}{_RESET}", file=out)
        print(f"{_DIM}{'-' * len(header)}{_RESET}", file=out)
    else:
        print(header, file=out)
        print("-" * len(header), file=out)

    max_count = items[0][1] if items else 1

    for key, count in items:
        pct = result.percentage(count)
        bar = _bar(count / max_count) if show_bar else ""

        key_col = f"{key:<{max_key_len}}"
        count_col = f"{count:>8,}"
        pct_col = f"{pct:>6.1f}%"

        line = f"{key_col}  {count_col}  {pct_col}"
        if show_bar:
            if color:
                bar_colored = f"{_CYAN}{bar}{_RESET}"
                line += f"  {bar_colored}"
            else:
                line += f"  {bar}"

        print(line, file=out)

    # Footer
    print(file=out)
    footer_parts = [
        f"total: {result.total_counted:,}",
        f"unique: {result.unique:,}",
    ]
    if result.skipped:
        footer_parts.append(f"skipped: {result.skipped:,}")
    footer = "  ".join(footer_parts)
    if color:
        print(f"{_DIM}{footer}{_RESET}", file=out)
    else:
        print(footer, file=out)


def format_json(
    result: TallyResult,
    items: list[tuple[str, int]],
    *,
    stats: NumericStats | None = None,
    out: TextIO = sys.stdout,
) -> None:
    """Output as JSON."""
    payload: dict = {
        "total": result.total_counted,
        "unique": result.unique,
        "skipped": result.skipped,
        "items": [
            {"value": k, "count": c, "pct": round(result.percentage(c), 2)}
            for k, c in items
        ],
    }
    if stats:
        payload["stats"] = {
            "count": stats.count,
            "total": stats.total,
            "mean": round(stats.mean, 4),
            "median": stats.median,
            "mode": stats.mode,
            "min": stats.minimum,
            "max": stats.maximum,
            "std_dev": round(stats.std_dev, 4),
            "parse_errors": stats.parse_errors,
        }
    print(json.dumps(payload, indent=2), file=out)


def format_csv(
    result: TallyResult,
    items: list[tuple[str, int]],
    *,
    out: TextIO = sys.stdout,
) -> None:
    """Output as CSV."""
    import csv
    writer = csv.writer(out)
    writer.writerow(["value", "count", "pct"])
    for key, count in items:
        writer.writerow([key, count, f"{result.percentage(count):.2f}"])


def format_numeric_stats(stats: NumericStats, *, no_color: bool = False, out: TextIO = sys.stdout) -> None:
    """Print a numeric stats block."""
    color = _use_color(no_color)
    label = "── numeric stats ──"
    if color:
        print(f"\n{_BOLD}{label}{_RESET}", file=out)
    else:
        print(f"\n{label}", file=out)

    rows = [
        ("count", f"{stats.count:,}"),
        ("sum", f"{stats.total:g}"),
        ("mean", f"{stats.mean:.4g}"),
        ("median", f"{stats.median:g}"),
        ("mode", ", ".join(stats.mode) if stats.mode else "—"),
        ("min", f"{stats.minimum:g}"),
        ("max", f"{stats.maximum:g}"),
        ("std dev", f"{stats.std_dev:.4g}"),
    ]
    if stats.parse_errors:
        rows.append(("parse errors", str(stats.parse_errors)))

    for label, value in rows:
        print(f"  {label:<12} {value}", file=out)

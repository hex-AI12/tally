"""Core counting and statistics logic for tally."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class TallyResult:
    counts: Counter  # {value: count}
    total_lines: int  # lines read (including blanks)
    skipped: int  # blank or filtered lines

    @property
    def total_counted(self) -> int:
        return sum(self.counts.values())

    @property
    def unique(self) -> int:
        return len(self.counts)

    def top(self, n: int | None = None) -> list[tuple[str, int]]:
        """Return items sorted by count descending, then value ascending."""
        items = sorted(self.counts.items(), key=lambda x: (-x[1], x[0]))
        if n is not None:
            items = items[:n]
        return items

    def bottom(self, n: int | None = None) -> list[tuple[str, int]]:
        """Return items sorted by count ascending, then value ascending."""
        items = sorted(self.counts.items(), key=lambda x: (x[1], x[0]))
        if n is not None:
            items = items[:n]
        return items

    def percentage(self, count: int) -> float:
        if self.total_counted == 0:
            return 0.0
        return count / self.total_counted * 100


@dataclass
class TallyConfig:
    field: int | None = None          # 0-indexed field to extract (None = whole line)
    delimiter: str = "\t"             # field delimiter
    case_sensitive: bool = True
    strip: bool = True                # strip leading/trailing whitespace
    skip_blank: bool = True           # skip empty lines
    include_pattern: str | None = None  # only count lines matching this regex
    exclude_pattern: str | None = None  # skip lines matching this regex
    numeric: bool = False             # try to parse values as numbers for stats


def count_lines(lines: Iterable[str], config: TallyConfig) -> TallyResult:
    """Read lines and produce frequency counts."""
    counts: Counter = Counter()
    total_lines = 0
    skipped = 0

    inc_re = re.compile(config.include_pattern) if config.include_pattern else None
    exc_re = re.compile(config.exclude_pattern) if config.exclude_pattern else None

    for raw in lines:
        total_lines += 1
        line = raw.rstrip("\n").rstrip("\r")

        if config.strip:
            line = line.strip()

        if config.skip_blank and not line:
            skipped += 1
            continue

        if inc_re and not inc_re.search(line):
            skipped += 1
            continue

        if exc_re and exc_re.search(line):
            skipped += 1
            continue

        # Extract field if requested
        if config.field is not None:
            parts = line.split(config.delimiter)
            if config.field < len(parts):
                value = parts[config.field]
                if config.strip:
                    value = value.strip()
            else:
                skipped += 1
                continue
        else:
            value = line

        if not config.case_sensitive:
            value = value.lower()

        counts[value] += 1

    return TallyResult(counts=counts, total_lines=total_lines, skipped=skipped)


@dataclass
class NumericStats:
    count: int
    total: float
    mean: float
    median: float
    mode: list[str]
    minimum: float
    maximum: float
    std_dev: float
    parse_errors: int


def compute_numeric_stats(result: TallyResult) -> NumericStats | None:
    """Try to interpret keys as numbers and compute descriptive stats."""
    values: list[float] = []
    parse_errors = 0
    expanded: list[float] = []  # one entry per occurrence

    for key, count in result.counts.items():
        try:
            v = float(key)
            values.append(v)
            expanded.extend([v] * count)
        except ValueError:
            parse_errors += 1

    if not expanded:
        return None

    expanded.sort()
    n = len(expanded)
    total = sum(expanded)
    mean = total / n

    # Median
    mid = n // 2
    if n % 2 == 1:
        median = expanded[mid]
    else:
        median = (expanded[mid - 1] + expanded[mid]) / 2

    # Mode (most common keys)
    max_count = max(result.counts[k] for k in result.counts if _is_numeric(k))
    mode_vals = [k for k, c in result.counts.items() if c == max_count and _is_numeric(k)]

    # Std dev
    variance = sum((x - mean) ** 2 for x in expanded) / n
    std_dev = math.sqrt(variance)

    return NumericStats(
        count=n,
        total=total,
        mean=mean,
        median=median,
        mode=sorted(mode_vals),
        minimum=expanded[0],
        maximum=expanded[-1],
        std_dev=std_dev,
        parse_errors=parse_errors,
    )


def _is_numeric(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False

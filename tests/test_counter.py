"""Tests for the tally counter logic."""
import pytest
from collections import Counter
from tally.counter import TallyConfig, count_lines, compute_numeric_stats, TallyResult


def lines(*args):
    return list(args)


# ── basic counting ────────────────────────────────────────────────────────────

def test_basic_count():
    result = count_lines(lines("a", "b", "a", "c", "a"), TallyConfig())
    assert result.counts["a"] == 3
    assert result.counts["b"] == 1
    assert result.counts["c"] == 1


def test_total_counted():
    result = count_lines(lines("a", "b", "a"), TallyConfig())
    assert result.total_counted == 3
    assert result.total_lines == 3


def test_unique():
    result = count_lines(lines("a", "b", "a"), TallyConfig())
    assert result.unique == 2


def test_blank_lines_skipped_by_default():
    result = count_lines(lines("a", "", "b", "  ", "a"), TallyConfig())
    assert result.skipped == 2
    assert result.total_counted == 3


def test_blank_lines_included_when_configured():
    config = TallyConfig(skip_blank=False)
    result = count_lines(lines("a", "", "b"), config)
    assert result.total_counted == 3
    assert result.skipped == 0


def test_strips_newlines():
    result = count_lines(["a\n", "b\n", "a\n"], TallyConfig())
    assert result.counts["a"] == 2
    assert result.counts["b"] == 1


# ── sorting ───────────────────────────────────────────────────────────────────

def test_top_returns_most_frequent_first():
    result = count_lines(lines("a", "b", "b", "c", "c", "c"), TallyConfig())
    top = result.top()
    assert top[0] == ("c", 3)
    assert top[1] == ("b", 2)
    assert top[2] == ("a", 1)


def test_top_n_limits_results():
    result = count_lines(lines("a", "b", "b", "c", "c", "c"), TallyConfig())
    top2 = result.top(2)
    assert len(top2) == 2
    assert top2[0][0] == "c"


def test_bottom_returns_least_frequent_first():
    result = count_lines(lines("a", "b", "b", "c", "c", "c"), TallyConfig())
    bottom = result.bottom()
    assert bottom[0] == ("a", 1)


def test_alphabetical_tiebreak():
    result = count_lines(lines("z", "a", "m"), TallyConfig())
    top = result.top()
    keys = [k for k, _ in top]
    assert keys == ["a", "m", "z"]


# ── field extraction ─────────────────────────────────────────────────────────

def test_field_extraction_tab():
    config = TallyConfig(field=1, delimiter="\t")
    result = count_lines(
        ["GET\t/home\t200", "POST\t/login\t200", "GET\t/home\t404"],
        config,
    )
    assert result.counts["/home"] == 2
    assert result.counts["/login"] == 1


def test_field_extraction_comma():
    config = TallyConfig(field=2, delimiter=",")
    result = count_lines(
        ["a,b,red", "c,d,blue", "e,f,red"],
        config,
    )
    assert result.counts["red"] == 2
    assert result.counts["blue"] == 1


def test_field_out_of_range_skipped():
    config = TallyConfig(field=5, delimiter="\t")
    result = count_lines(["a\tb\tc"], config)
    assert result.skipped == 1
    assert result.total_counted == 0


# ── filtering ─────────────────────────────────────────────────────────────────

def test_include_pattern():
    config = TallyConfig(include_pattern="ERROR")
    result = count_lines(
        lines("ERROR: disk full", "INFO: started", "ERROR: oom", "DEBUG: ok"),
        config,
    )
    assert result.total_counted == 2
    assert result.skipped == 2


def test_exclude_pattern():
    config = TallyConfig(exclude_pattern="DEBUG")
    result = count_lines(
        lines("ERROR: disk full", "INFO: started", "DEBUG: verbose"),
        config,
    )
    assert result.total_counted == 2
    assert result.skipped == 1


def test_case_insensitive():
    config = TallyConfig(case_sensitive=False)
    result = count_lines(lines("Hello", "hello", "HELLO"), config)
    assert result.counts["hello"] == 3
    assert result.unique == 1


# ── percentage ────────────────────────────────────────────────────────────────

def test_percentage():
    result = count_lines(lines("a", "a", "a", "b"), TallyConfig())
    assert result.percentage(3) == pytest.approx(75.0)
    assert result.percentage(1) == pytest.approx(25.0)


def test_percentage_empty():
    result = TallyResult(counts=Counter(), total_lines=0, skipped=0)
    assert result.percentage(0) == 0.0


# ── numeric stats ─────────────────────────────────────────────────────────────

def test_numeric_stats_basic():
    result = count_lines(lines("1", "2", "3", "4", "5"), TallyConfig())
    stats = compute_numeric_stats(result)
    assert stats is not None
    assert stats.count == 5
    assert stats.mean == pytest.approx(3.0)
    assert stats.minimum == 1.0
    assert stats.maximum == 5.0
    assert stats.median == 3.0


def test_numeric_stats_with_repeats():
    result = count_lines(lines("10", "10", "20"), TallyConfig())
    stats = compute_numeric_stats(result)
    assert stats.count == 3  # 2 + 1
    assert stats.total == pytest.approx(40.0)
    assert stats.mean == pytest.approx(40.0 / 3)


def test_numeric_stats_parse_errors():
    result = count_lines(lines("1", "2", "not_a_number", "3"), TallyConfig())
    stats = compute_numeric_stats(result)
    assert stats is not None
    assert stats.parse_errors == 1
    assert stats.count == 3


def test_numeric_stats_all_non_numeric():
    result = count_lines(lines("foo", "bar", "baz"), TallyConfig())
    stats = compute_numeric_stats(result)
    assert stats is None


def test_numeric_stats_std_dev():
    # std dev of [2, 4, 4, 4, 5, 5, 7, 9] = 2.0
    values = ["2", "4", "4", "4", "5", "5", "7", "9"]
    result = count_lines(values, TallyConfig())
    stats = compute_numeric_stats(result)
    assert stats.std_dev == pytest.approx(2.0)

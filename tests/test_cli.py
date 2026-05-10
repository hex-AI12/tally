"""Tests for the tally CLI."""
import io
import json
import sys
import pytest
from tally.cli import main


def run_with_file(tmp_path, content: str, argv: list[str] = None) -> tuple[int, str]:
    """Write content to a temp file, run tally on it, return (rc, output)."""
    f = tmp_path / "data.txt"
    f.write_text(content)
    out = io.StringIO()
    rc = main((argv or []) + [str(f)], out=out)
    return rc, out.getvalue()


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    out, _ = capsys.readouterr()
    assert "tally" in out


def test_basic_table(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\nc\na\n")
    assert rc == 0
    assert "a" in out
    assert "3" in out


def test_top_n(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\nc\na\nb\n", ["--top", "1", "--no-bar", "--no-color"])
    assert rc == 0
    data_lines = [l for l in out.strip().splitlines()
                  if l.strip() and not l.startswith("-") and "VALUE" not in l and "total" not in l]
    assert len(data_lines) == 1
    assert "a" in data_lines[0]


def test_rejects_non_positive_top(tmp_path):
    f = tmp_path / "data.txt"
    f.write_text("a\nb\n")
    with pytest.raises(SystemExit) as exc:
        main(["--top", "0", str(f)])
    assert exc.value.code == 2


def test_rejects_negative_field(tmp_path):
    f = tmp_path / "data.txt"
    f.write_text("a b\n")
    with pytest.raises(SystemExit) as exc:
        main(["--field", "-1", "--delimiter", " ", str(f)])
    assert exc.value.code == 2


def test_invalid_regex_returns_usage_error(tmp_path, capsys):
    rc, _ = run_with_file(tmp_path, "a\n", ["--include", "["])
    assert rc == 2
    assert "unterminated character set" in capsys.readouterr().err


def test_bottom_n(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\nc\na\nb\n", ["--bottom", "1", "--no-bar", "--no-color"])
    assert rc == 0
    data_lines = [l for l in out.strip().splitlines()
                  if l.strip() and not l.startswith("-") and "VALUE" not in l and "total" not in l]
    assert len(data_lines) == 1
    assert "c" in data_lines[0]


def test_json_output(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\n", ["--json"])
    assert rc == 0
    data = json.loads(out)
    assert data["total"] == 3
    assert data["unique"] == 2
    items_by_val = {i["value"]: i for i in data["items"]}
    assert items_by_val["a"]["count"] == 2
    assert items_by_val["b"]["count"] == 1


def test_csv_output(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\n", ["--csv"])
    assert rc == 0
    lines = out.strip().splitlines()
    assert lines[0] == "value,count,pct"
    assert lines[1].startswith("a,")


def test_json_with_numeric_stats(tmp_path):
    rc, out = run_with_file(tmp_path, "1\n2\n3\n4\n5\n", ["--json", "--numeric"])
    assert rc == 0
    data = json.loads(out)
    assert "stats" in data
    assert data["stats"]["mean"] == pytest.approx(3.0)
    assert data["stats"]["min"] == 1.0
    assert data["stats"]["max"] == 5.0


def test_field_extraction(tmp_path):
    content = "GET /home 200\nGET /about 200\nGET /home 404\n"
    rc, out = run_with_file(tmp_path, content, ["-f", "1", "-d", " ", "--no-bar", "--no-color"])
    assert rc == 0
    assert "/home" in out


def test_include_filter(tmp_path):
    content = "ERROR: disk\nINFO: ok\nERROR: oom\nDEBUG: verbose\n"
    rc, out = run_with_file(tmp_path, content, ["--include", "ERROR", "--no-bar", "--no-color"])
    assert rc == 0
    assert "total: 2" in out


def test_exclude_filter(tmp_path):
    content = "ERROR: disk\nINFO: ok\nDEBUG: verbose\n"
    rc, out = run_with_file(tmp_path, content, ["--exclude", "DEBUG", "--no-bar", "--no-color"])
    assert rc == 0
    assert "total: 2" in out


def test_case_insensitive(tmp_path):
    rc, out = run_with_file(tmp_path, "Hello\nhello\nHELLO\n", ["-I", "--no-bar", "--no-color"])
    assert rc == 0
    assert "3" in out
    assert "unique: 1" in out


def test_empty_file_returns_1(tmp_path):
    rc, _ = run_with_file(tmp_path, "\n\n\n")
    assert rc == 1


def test_no_bar_flag(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\n", ["--no-bar"])
    assert rc == 0
    assert "█" not in out


def test_footer_shows_total(tmp_path):
    rc, out = run_with_file(tmp_path, "x\nx\ny\n", ["--no-bar", "--no-color"])
    assert rc == 0
    assert "total: 3" in out
    assert "unique: 2" in out


def test_footer_shows_skipped(tmp_path):
    content = "a\n\nb\n\nc\n"  # 2 blank lines
    rc, out = run_with_file(tmp_path, content, ["--no-bar", "--no-color"])
    assert rc == 0
    assert "skipped: 2" in out


def test_json_pct_rounding(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\na\n", ["--json"])
    data = json.loads(out)
    items_by_val = {i["value"]: i for i in data["items"]}
    assert items_by_val["a"]["pct"] == pytest.approx(66.67, abs=0.01)


def test_header_present(tmp_path):
    rc, out = run_with_file(tmp_path, "a\nb\n", ["--no-color"])
    assert "VALUE" in out
    assert "COUNT" in out
    assert "PCT" in out

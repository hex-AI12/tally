# tally

A CLI frequency counter. Pipe lines in, get counts, percentages, and distribution bars out. Like `sort | uniq -c | sort -rn` — but with column formatting, percentages, field extraction, filtering, numeric stats, and JSON/CSV export.

## Install

```bash
pip install tally
# or
pipx install tally
```

## Quick start

```bash
# Count line frequencies
cat access.log | tally

# Top 10 most common HTTP status codes (field 9 in Combined Log Format)
cat access.log | tally -f 8

# Count error types
cat app.log | tally --include "ERROR" --top 10

# Numeric stats on response times
cat times.txt | tally --numeric

# Export for further processing
cat data.txt | tally --json
cat data.csv | tally -f 2 -d ',' --csv
```

## Example output

```
VALUE          COUNT       PCT  DISTRIBUTION
--------------------------------------------
200            45,231   72.3%  ████████████████████
404             9,812   15.7%  ████░░░░░░░░░░░░░░░░
500             3,441    5.5%  ██░░░░░░░░░░░░░░░░░░
301             2,103    3.4%  █░░░░░░░░░░░░░░░░░░░
304             1,897    3.0%  █░░░░░░░░░░░░░░░░░░░

total: 62,484  unique: 5
```

## Options

```
  FILE                  Input file (default: stdin)
  -f N, --field N       Extract field N (0-indexed) instead of whole line
  -d DELIM, --delimiter Field delimiter (default: tab)
  -i REGEX, --include   Only count lines matching regex
  -e REGEX, --exclude   Skip lines matching regex
  -I, --case-insensitive  Case-insensitive counting
  --no-skip-blank       Include blank lines in count
  -n N, --top N         Show only top N most frequent values
  --bottom N            Show only bottom N least frequent values
  --numeric             Treat values as numbers, show descriptive stats
  --json                Output as JSON
  --csv                 Output as CSV
  --no-bar              Hide distribution bars
  --no-color            Disable ANSI color
```

## Numeric mode

When values can be parsed as numbers, `--numeric` shows descriptive stats:

```bash
echo -e "1\n2\n2\n3\n4\n5" | tally --numeric

── numeric stats ──
  count        6
  sum          17
  mean         2.833
  median       2.5
  mode         2
  min          1
  max          5
  std dev      1.345
```

## JSON output

```json
{
  "total": 3,
  "unique": 2,
  "skipped": 0,
  "items": [
    {"value": "a", "count": 2, "pct": 66.67},
    {"value": "b", "count": 1, "pct": 33.33}
  ]
}
```

## Common recipes

```bash
# Most common IPs in nginx log
awk '{print $1}' /var/log/nginx/access.log | tally --top 20

# HTTP method breakdown
awk '{print $6}' /var/log/nginx/access.log | tally

# Most common words in a file
tr ' ' '\n' < document.txt | tally --top 20 --case-insensitive

# Count CSV column values
cut -d',' -f3 data.csv | tally

# Error distribution by type
grep "ERROR" app.log | awk '{print $4}' | tally

# Response time percentiles (numeric)
awk '{print $10}' access.log | tally --numeric
```

## License

MIT

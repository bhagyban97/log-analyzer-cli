# log-analyzer-cli

![CI](https://github.com/bhagyban97/log-analyzer-cli/actions/workflows/ci.yml/badge.svg)

A Python command line tool that scans log files, groups similar errors into patterns, and produces a summary report in text, JSON or CSV.


## Problem

When something breaks in production, finding the cause means opening many log files and searching for errors by hand. The same error also appears with different order IDs, IPs and timings, so counting it manually is slow and unreliable.

## Solution

`log-analyzer` scans one or more files or folders, reads each log line by line, and:

- counts entries by level (INFO, WARN, ERROR, CRITICAL)
- normalizes variable parts (numbers, IPs, UUIDs) so repeated errors group into one pattern
- shows the top error patterns, errors per hour, and errors per file
- can fail a pipeline when errors are found, so it can be used in CI

```
log files / folders -> [parse lines] -> [normalize messages] -> [count and group] -> text / JSON / CSV report
```

## Tech stack

Python 3.10+ (standard library only), pytest, GitHub Actions

## Getting started

```bash
git clone https://github.com/bhagyban97/log-analyzer-cli.git
cd log-analyzer-cli
python main.py sample
```

No extra packages are needed to run the tool. Install `pytest` only to run the tests.

## Usage

```bash
# scan a folder (recursive, *.log files)
python main.py sample

# only errors, top 3 patterns
python main.py sample --level ERROR --level CRITICAL --top 3

# filter by text in the message
python main.py sample --contains payment

# JSON or CSV output, written to a file
python main.py sample --format json --output report.json
python main.py sample --format csv --output report.csv

# exit code 1 if any errors are found (for CI pipelines)
python main.py sample --fail-on-errors
```

### Sample output

```
LOG ANALYSIS REPORT
========================================
Files scanned    : 2
Lines read       : 18
Unparsed lines   : 1
Total errors     : 9

Entries by level:
  CRITICAL 1
  ERROR    8
  INFO     6
  WARN     2

Top 5 error patterns:
  1. [4x] Payment failed for order_id=<N> reason=card_declined
  2. [2x] Failed to connect to database host=<IP> timeout=<N>s
  3. [2x] Timeout calling inventory service after <N>ms
  4. [1x] Out of memory while processing batch <N>

Errors by hour:
  2026-03-01 10:00  #### 4
  2026-03-01 11:00  ##### 5

Errors by file:
  app1.log  6
  app2.log  3
```

## Expected log format

```
2026-03-01 10:15:32,123 ERROR Failed to connect to database host=10.0.0.5
```

Timestamp, level (DEBUG, INFO, WARN/WARNING, ERROR, CRITICAL/FATAL), then the message. Lines that do not match, such as stack trace continuations, are counted as "unparsed" and skipped.

## Tests

```bash
pip install -r requirements.txt
pytest -v
```

The tests cover parsing, message normalization, filters, hourly grouping, non-UTF-8 input, JSON and CSV output, and CLI exit codes. GitHub Actions runs them on Python 3.10, 3.11 and 3.12 for every push.

## Project structure

```
├── log_analyzer/
│   ├── analyzer.py     # parsing, normalization, counting
│   ├── report.py       # text, JSON and CSV formatters
│   └── cli.py          # argument parsing and exit codes
├── tests/
│   └── test_analyzer.py
├── sample/             # example log files
├── .github/workflows/ci.yml
├── main.py
└── requirements.txt
```

## Design notes

- **Streaming:** files are read line by line, so memory use stays flat on very large logs.
- **Safe parsing:** invalid UTF-8 bytes are replaced instead of crashing the run.
- **Pattern grouping:** normalizing IDs and numbers is what turns thousands of raw lines into a short list of distinct problems.
- **CI friendly:** `--fail-on-errors` returns a non-zero exit code so a pipeline can stop on errors.

## Next steps

- Custom log format support through a configurable pattern
- Date range filtering
- Docker image and an AWS Lambda version for logs stored in S3

"""Command line interface."""

import argparse
import sys
from pathlib import Path

from . import __version__
from .analyzer import analyze
from .report import FORMATTERS

VALID_LEVELS = ["DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="log-analyzer",
        description="Scan log files, find error patterns and summarize them.",
    )
    parser.add_argument("paths", nargs="+", help="log files or directories to scan")
    parser.add_argument("--level", action="append", choices=VALID_LEVELS,
                        help="only include this level (repeat for several)")
    parser.add_argument("--contains", help="only include messages containing this text")
    parser.add_argument("--top", type=int, default=5, help="how many top patterns to show")
    parser.add_argument("--format", choices=list(FORMATTERS), default="text",
                        help="output format (default: text)")
    parser.add_argument("--output", help="write the report to this file instead of the screen")
    parser.add_argument("--fail-on-errors", action="store_true",
                        help="exit with code 1 if any errors are found (useful in CI)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    if args.top < 1:
        print("error: --top must be at least 1", file=sys.stderr)
        return 2

    report = analyze(args.paths, levels=set(args.level) if args.level else None,
                     contains=args.contains)

    if report.files_scanned == 0:
        print("error: no log files found in the given paths", file=sys.stderr)
        return 2

    output = FORMATTERS[args.format](report, args.top)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(output)

    if args.fail_on_errors and report.total_errors > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

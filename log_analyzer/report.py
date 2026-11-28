"""Format a Report as text, JSON or CSV."""

import csv
import io
import json

from .analyzer import Report


def _top(counter, n):
    return counter.most_common(n)


def to_text(report: Report, top: int = 5) -> str:
    lines = [
        "LOG ANALYSIS REPORT",
        "=" * 40,
        f"Files scanned    : {report.files_scanned}",
        f"Lines read       : {report.lines_read}",
        f"Unparsed lines   : {report.lines_unparsed}",
        f"Total errors     : {report.total_errors}",
        "",
        "Entries by level:",
    ]
    for level, count in sorted(report.level_counts.items()):
        lines.append(f"  {level:<9}{count}")

    lines += ["", f"Top {top} error patterns:"]
    patterns = _top(report.error_patterns, top)
    if patterns:
        for i, (msg, count) in enumerate(patterns, 1):
            lines.append(f"  {i}. [{count}x] {msg}")
    else:
        lines.append("  none found")

    lines += ["", "Errors by hour:"]
    hours = sorted(report.errors_by_hour.items())
    if hours:
        for hour, count in hours:
            lines.append(f"  {hour}  {'#' * min(count, 40)} {count}")
    else:
        lines.append("  none found")

    lines += ["", "Errors by file:"]
    by_file = _top(report.errors_by_file, top)
    if by_file:
        for name, count in by_file:
            lines.append(f"  {name}  {count}")
    else:
        lines.append("  none found")

    if report.skipped_files:
        lines += ["", "Skipped files:"]
        lines += [f"  {item}" for item in report.skipped_files]
    return "\n".join(lines)


def to_dict(report: Report, top: int = 5) -> dict:
    return {
        "files_scanned": report.files_scanned,
        "lines_read": report.lines_read,
        "lines_unparsed": report.lines_unparsed,
        "total_errors": report.total_errors,
        "level_counts": dict(report.level_counts),
        "top_error_patterns": [
            {"pattern": msg, "count": count}
            for msg, count in _top(report.error_patterns, top)
        ],
        "errors_by_hour": dict(sorted(report.errors_by_hour.items())),
        "errors_by_file": dict(report.errors_by_file),
        "skipped_files": report.skipped_files,
    }


def to_json(report: Report, top: int = 5) -> str:
    return json.dumps(to_dict(report, top), indent=2)


def to_csv(report: Report, top: int = 5) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["rank", "count", "error_pattern"])
    for i, (msg, count) in enumerate(_top(report.error_patterns, top), 1):
        writer.writerow([i, count, msg])
    return buffer.getvalue()


FORMATTERS = {"text": to_text, "json": to_json, "csv": to_csv}

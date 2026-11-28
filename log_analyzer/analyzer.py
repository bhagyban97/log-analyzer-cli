"""Core log parsing and analysis logic.

Files are read line by line, so memory use stays flat even for very large logs.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Optional

LOG_LINE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[,.]\d+)?)\s+"
    r"(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL|FATAL)\s+"
    r"(?P<msg>.*)$"
)

LEVEL_ALIASES = {"WARNING": "WARN", "FATAL": "CRITICAL"}
ERROR_LEVELS = {"ERROR", "CRITICAL"}

# Replace variable parts so similar errors group together.
_NORMALIZERS = [
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "<IP>"),
    (re.compile(r"\b0x[0-9a-fA-F]+\b"), "<HEX>"),
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), "<UUID>"),
    (re.compile(r"\d+"), "<N>"),
]


@dataclass
class LogEntry:
    timestamp: str
    level: str
    message: str
    source: str


@dataclass
class Report:
    files_scanned: int = 0
    lines_read: int = 0
    lines_unparsed: int = 0
    level_counts: Counter = field(default_factory=Counter)
    error_patterns: Counter = field(default_factory=Counter)
    errors_by_hour: Counter = field(default_factory=Counter)
    errors_by_file: Counter = field(default_factory=Counter)
    skipped_files: list = field(default_factory=list)

    @property
    def total_errors(self) -> int:
        return sum(self.level_counts[lvl] for lvl in ERROR_LEVELS)


def normalize_message(message: str) -> str:
    """Collapse ids, IPs and numbers so repeated errors share one pattern."""
    for pattern, replacement in _NORMALIZERS:
        message = pattern.sub(replacement, message)
    return message.strip()


def parse_line(line: str, source: str = "") -> Optional[LogEntry]:
    """Parse one log line. Returns None if it does not match the format."""
    match = LOG_LINE.match(line.rstrip("\n"))
    if not match:
        return None
    level = match.group("level")
    level = LEVEL_ALIASES.get(level, level)
    return LogEntry(match.group("ts"), level, match.group("msg"), source)


def find_log_files(paths: Iterable[str], pattern: str = "*.log") -> Iterator[Path]:
    """Yield log files from a mix of files and directories (recursive)."""
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            yield path
        elif path.is_dir():
            yield from sorted(path.rglob(pattern))


def iter_entries(path: Path) -> Iterator[Optional[LogEntry]]:
    """Yield a LogEntry per line, or None for lines that do not parse."""
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            yield parse_line(line, source=path.name)


def analyze(
    paths: Iterable[str],
    levels: Optional[set] = None,
    contains: Optional[str] = None,
) -> Report:
    """Scan the given files or directories and build a Report.

    levels:   only count these levels (for example {"ERROR", "CRITICAL"})
    contains: only count entries whose message contains this text
    """
    report = Report()
    needle = contains.lower() if contains else None

    for path in find_log_files(paths):
        try:
            report.files_scanned += 1
            for entry in iter_entries(path):
                report.lines_read += 1
                if entry is None:
                    report.lines_unparsed += 1
                    continue
                if levels and entry.level not in levels:
                    continue
                if needle and needle not in entry.message.lower():
                    continue

                report.level_counts[entry.level] += 1
                if entry.level in ERROR_LEVELS:
                    report.error_patterns[normalize_message(entry.message)] += 1
                    hour = entry.timestamp[:13].replace("T", " ") + ":00"
                    report.errors_by_hour[hour] += 1
                    report.errors_by_file[entry.source] += 1
        except OSError as exc:
            report.skipped_files.append(f"{path}: {exc.strerror or exc}")
    return report

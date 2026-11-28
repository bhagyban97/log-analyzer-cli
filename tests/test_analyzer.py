import json
from pathlib import Path

from log_analyzer.analyzer import analyze, normalize_message, parse_line
from log_analyzer.cli import main
from log_analyzer.report import to_csv, to_json, to_text

SAMPLE = Path(__file__).resolve().parent.parent / "sample"


def write_log(tmp_path, name, lines):
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_parse_valid_line():
    entry = parse_line("2026-03-01 10:15:32,123 ERROR Disk full on /dev/sda1", "a.log")
    assert entry is not None
    assert entry.level == "ERROR"
    assert entry.message == "Disk full on /dev/sda1"
    assert entry.source == "a.log"


def test_parse_invalid_line_returns_none():
    assert parse_line("  at com.example.Foo.bar(Foo.java:42)") is None


def test_level_aliases_are_normalized():
    assert parse_line("2026-03-01 10:00:00 WARNING low disk").level == "WARN"
    assert parse_line("2026-03-01 10:00:00 FATAL crash").level == "CRITICAL"


def test_normalize_groups_similar_messages():
    a = normalize_message("Payment failed for order_id=1042 host=10.0.0.5")
    b = normalize_message("Payment failed for order_id=9999 host=192.168.1.20")
    assert a == b == "Payment failed for order_id=<N> host=<IP>"


def test_normalize_masks_uuid():
    msg = "Worker id=a1b2c3d4-1111-2222-3333-444455556666 stopped"
    assert normalize_message(msg) == "Worker id=<UUID> stopped"


def test_analyze_sample_counts():
    report = analyze([str(SAMPLE)])
    assert report.files_scanned == 2
    assert report.total_errors == 9
    assert report.lines_unparsed == 1
    assert report.error_patterns.most_common(1)[0][1] == 4


def test_level_filter(tmp_path):
    log = write_log(tmp_path, "x.log", [
        "2026-03-01 10:00:00 INFO ok",
        "2026-03-01 10:01:00 ERROR boom 1",
        "2026-03-01 10:02:00 WARN careful",
    ])
    report = analyze([str(log)], levels={"ERROR"})
    assert report.level_counts == {"ERROR": 1}


def test_contains_filter_is_case_insensitive(tmp_path):
    log = write_log(tmp_path, "x.log", [
        "2026-03-01 10:00:00 ERROR Database timeout",
        "2026-03-01 10:01:00 ERROR Disk full",
    ])
    report = analyze([str(log)], contains="DATABASE")
    assert report.total_errors == 1


def test_errors_grouped_by_hour(tmp_path):
    log = write_log(tmp_path, "x.log", [
        "2026-03-01 10:05:00 ERROR a",
        "2026-03-01 10:50:00 ERROR b",
        "2026-03-01 11:01:00 ERROR c",
    ])
    report = analyze([str(log)])
    assert report.errors_by_hour["2026-03-01 10:00"] == 2
    assert report.errors_by_hour["2026-03-01 11:00"] == 1


def test_non_utf8_bytes_do_not_crash(tmp_path):
    path = tmp_path / "bad.log"
    path.write_bytes(b"2026-03-01 10:00:00 ERROR bad byte \xff\xfe here\n")
    report = analyze([str(path)])
    assert report.total_errors == 1


def test_empty_directory_scans_nothing(tmp_path):
    assert analyze([str(tmp_path)]).files_scanned == 0


def test_json_output_is_valid():
    data = json.loads(to_json(analyze([str(SAMPLE)]), top=2))
    assert data["total_errors"] == 9
    assert len(data["top_error_patterns"]) == 2


def test_csv_output_has_header():
    assert to_csv(analyze([str(SAMPLE)]), top=1).startswith("rank,count,error_pattern")


def test_text_output_mentions_totals():
    assert "Total errors     : 9" in to_text(analyze([str(SAMPLE)]))


def test_cli_fail_on_errors_exit_code():
    assert main([str(SAMPLE), "--fail-on-errors"]) == 1
    assert main([str(SAMPLE), "--level", "INFO", "--fail-on-errors"]) == 0


def test_cli_no_files_returns_error(tmp_path):
    assert main([str(tmp_path)]) == 2


def test_cli_writes_output_file(tmp_path):
    out = tmp_path / "report.json"
    assert main([str(SAMPLE), "--format", "json", "--output", str(out)]) == 0
    assert json.loads(out.read_text())["files_scanned"] == 2

import pytest
from pathlib import Path
from src.tools import compute_kpis, detect_hse_anomalies, export_html_report, execute_tool

SAMPLE_CSV = """date,shift,supervisor,workers_on_site,hours_worked,crane_active_hrs,crane_standby_hrs,notes
2026-11-23,Day,Eng. Khalid,10,10,8,2,"Minor hydraulic leak spotted on crane."
2026-11-24,Day,Eng. Tariq,20,10,6,4,"Near-miss: unsecured scaffold plank cleared."
2026-11-25,Day,Eng. Khalid,10,10,10,0,"Normal progress. Zero incidents."
"""


@pytest.fixture
def sample_csv_file(tmp_path: Path) -> Path:
    file_path = tmp_path / "logs.csv"
    file_path.write_text(SAMPLE_CSV.strip(), encoding="utf-8")
    return file_path


def test_compute_kpis_math(sample_csv_file: Path):
    result = compute_kpis(str(sample_csv_file))
    # Man-hours: (10*10) + (20*10) + (10*10) = 400
    assert result["total_man_hours"] == 400.0
    # Crane: active=24, standby=6 -> total=30 -> standby=20.0%, util=80.0%
    assert result["crane_active_hrs"] == 24.0
    assert result["crane_standby_hrs"] == 6.0
    assert result["crane_standby_pct"] == 20.0
    assert result["crane_utilization_pct"] == 80.0


def test_detect_hse_anomalies(sample_csv_file: Path):
    result = detect_hse_anomalies(str(sample_csv_file))
    assert result["anomaly_count"] == 2
    dates = [f["date"] for f in result["findings"]]
    assert "2026-11-23" in dates
    assert "2026-11-24" in dates
    assert "2026-11-25" not in dates


def test_export_html_report(tmp_path: Path):
    out_file = tmp_path / "report.html"
    res = export_html_report(
        executive_summary="Turnaround progressing on schedule.",
        total_man_hours=400.0,
        crane_standby_pct=20.0,
        hse_findings=["2026-11-24: Near-miss cleared."],
        output_path=str(out_file),
    )
    assert res["status"] == "exported"
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "400.0 hrs" in content
    assert "20.00%" in content
    assert "10048291" in content


def test_execute_tool_unknown_name():
    output = execute_tool("non_existent_tool", "{}")
    assert "Unknown tool" in output
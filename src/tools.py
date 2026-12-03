import csv
import json
from pathlib import Path
from typing import Any, Callable
from pydantic import BaseModel
from src.config import COMPANY_META
from src.schemas import (
    ReadLogsInput,
    ComputeKPIsInput,
    DetectHSEInput,
    ExportHTMLInput,
)

HSE_KEYWORDS = ["near-miss", "near miss", "leak", "injury", "unsafe", "hazard", "incident", "halted", "unsecured"]


def _load_rows(csv_path: str) -> list[dict[str, str]]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Site log file not found: {csv_path}")
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_site_logs(csv_path: str) -> dict[str, Any]:
    rows = _load_rows(csv_path)
    return {"row_count": len(rows), "logs": rows}


def compute_kpis(csv_path: str) -> dict[str, Any]:
    rows = _load_rows(csv_path)
    total_man_hours = 0.0
    total_crane_active = 0.0
    total_crane_standby = 0.0

    for row in rows:
        workers = float(row["workers_on_site"])
        hours = float(row["hours_worked"])
        total_man_hours += workers * hours
        total_crane_active += float(row["crane_active_hrs"])
        total_crane_standby += float(row["crane_standby_hrs"])

    total_crane_hrs = total_crane_active + total_crane_standby
    standby_pct = round((total_crane_standby / total_crane_hrs) * 100, 2) if total_crane_hrs > 0 else 0.0
    utilization_pct = round(100.0 - standby_pct, 2) if total_crane_hrs > 0 else 0.0

    return {
        "days_logged": len(rows),
        "total_man_hours": round(total_man_hours, 2),
        "crane_active_hrs": round(total_crane_active, 2),
        "crane_standby_hrs": round(total_crane_standby, 2),
        "crane_utilization_pct": utilization_pct,
        "crane_standby_pct": standby_pct,
    }


def detect_hse_anomalies(csv_path: str) -> dict[str, Any]:
    rows = _load_rows(csv_path)
    findings = []
    for row in rows:
        note = row.get("notes", "")
        note_lower = note.lower()
        matched = [kw for kw in HSE_KEYWORDS if kw in note_lower]
        if matched and "zero incidents" not in note_lower:
            findings.append({
                "date": row["date"],
                "supervisor": row["supervisor"],
                "matched_flags": matched,
                "note": note,
            })
    return {"anomaly_count": len(findings), "findings": findings}


def export_html_report(
    executive_summary: str,
    total_man_hours: float,
    crane_standby_pct: float,
    hse_findings: list[str],
    output_path: str,
) -> dict[str, str]:
    hse_items = (
        "".join(f"<li>{item}</li>" for item in hse_findings)
        if hse_findings
        else "<li>No HSE anomalies reported this period.</li>"
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Weekly Site Report - {COMPANY_META['project']}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 40px; color: #1f2937; }}
    h1 {{ color: #0f172a; border-bottom: 2px solid #0284c7; padding-bottom: 8px; }}
    .meta {{ color: #475569; font-size: 0.9rem; margin-bottom: 24px; }}
    .kpis {{ display: flex; gap: 20px; margin: 20px 0; }}
    .card {{ background: #f8fafc; border: 1px solid #cbd5e1; padding: 16px 24px; border-radius: 8px; }}
    .card strong {{ display: block; font-size: 1.5rem; color: #0284c7; }}
    .hse {{ background: #fef2f2; border-left: 4px solid #dc2626; padding: 12px 20px; }}
  </style>
</head>
<body>
  <h1>Weekly Executive Site Report</h1>
  <div class="meta">
    {COMPANY_META['name']} | Aramco Vendor ID: {COMPANY_META['aramco_vendor_id']} | Project: {COMPANY_META['project']}
  </div>
  <h2>Executive Summary</h2>
  <p>{executive_summary}</p>
  <div class="kpis">
    <div class="card">Total Man-Hours<strong>{total_man_hours:,.1f} hrs</strong></div>
    <div class="card">Crane Standby Rate<strong>{crane_standby_pct:.2f}%</strong></div>
  </div>
  <h2>HSE &amp; Operational Flags</h2>
  <div class="hse"><ul>{hse_items}</ul></div>
</body>
</html>"""

    dest = Path(output_path)
    dest.write_text(html, encoding="utf-8")
    return {"status": "exported", "output_path": str(dest)}


TOOL_REGISTRY: dict[str, tuple[Callable[..., Any], type[BaseModel]]] = {
    "read_site_logs": (read_site_logs, ReadLogsInput),
    "compute_kpis": (compute_kpis, ComputeKPIsInput),
    "detect_hse_anomalies": (detect_hse_anomalies, DetectHSEInput),
    "export_html_report": (export_html_report, ExportHTMLInput),
}


def get_groq_tool_schemas() -> list[dict[str, Any]]:
    schemas = []
    for name, (_, model_cls) in TOOL_REGISTRY.items():
        schemas.append({
            "type": "function",
            "function": {
                "name": name,
                "description": f"Execute {name} deterministically.",
                "parameters": model_cls.model_json_schema(),
            },
        })
    return schemas


def execute_tool(name: str, raw_args: str) -> str:
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"Unknown tool: {name}"})
    fn, schema_cls = TOOL_REGISTRY[name]
    validated = schema_cls.model_validate_json(raw_args)
    result = fn(**validated.model_dump())
    return json.dumps(result)
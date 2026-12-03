from pydantic import BaseModel, Field


class ReadLogsInput(BaseModel):
    csv_path: str = Field(..., description="Path to the weekly site logs CSV file.")


class ComputeKPIsInput(BaseModel):
    csv_path: str = Field(..., description="Path to the weekly site logs CSV file.")


class DetectHSEInput(BaseModel):
    csv_path: str = Field(..., description="Path to the weekly site logs CSV file.")


class ExportHTMLInput(BaseModel):
    executive_summary: str = Field(..., description="Concise 3-4 sentence executive overview.")
    total_man_hours: float = Field(..., ge=0)
    crane_standby_pct: float = Field(..., ge=0, le=100)
    hse_findings: list[str] = Field(default_factory=list)
    output_path: str = Field(..., description="Destination path for the HTML report.")
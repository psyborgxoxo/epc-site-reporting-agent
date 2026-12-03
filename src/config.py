import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = "openai/gpt-oss-120b"
MAX_STEPS = 8

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LOG_PATH = BASE_DIR / "data" / "weekly_site_logs.csv"
DEFAULT_REPORT_PATH = BASE_DIR / "weekly_client_report.html"

COMPANY_META = {
    "name": "Al-Jubail Industrial Services Co.",
    "aramco_vendor_id": "10048291",
    "project": "Jubail Plant 4 Heat-Exchanger Turnaround",
}
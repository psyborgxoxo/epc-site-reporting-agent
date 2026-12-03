# EPC Site-to-Client Reporting Agent

A bare-metal **ReAct AI Agent** (zero orchestration frameworks) that parses raw daily supervisor site logs, deterministically computes weekly man-hours and crane standby KPIs, flags HSE anomalies, and exports a styled HTML executive report.

## Architecture
- **ReAct Loop (`src/agent.py`):** Bounded `max_steps` loop with `tenacity` exponential backoff and automatic schema self-healing on `BadRequestError`.
- **Deterministic Offloading (`src/tools.py`):** All arithmetic and HSE keyword scanning run in pure Python so the LLM never hallucinates numbers.
- **Pydantic v2 Contracts (`src/schemas.py`):** Strict tool-call validation.

## Quick Start
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # Add your GROQ_API_KEY

# Run unit tests (zero LLM calls)
pytest -v

# Run the agent
python -m src.agent
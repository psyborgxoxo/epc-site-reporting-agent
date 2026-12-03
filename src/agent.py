from groq import Groq, BadRequestError
from tenacity import retry, stop_after_attempt, wait_exponential
from src.config import GROQ_API_KEY, MODEL, MAX_STEPS, DEFAULT_LOG_PATH, DEFAULT_REPORT_PATH
from src.tools import get_groq_tool_schemas, execute_tool

SYSTEM_PROMPT = """You are an EPC Site Reporting Agent in Al Jubail.
1. Call read_site_logs, compute_kpis, and detect_hse_anomalies on the provided CSV path.
2. Never do math yourself—use the exact numbers returned by compute_kpis.
3. Call export_html_report to save the final client report.
4. Once exported, return a concise confirmation summary."""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=6))
def call_llm(client: Groq, messages: list[dict], tools: list[dict]):
    return client.chat.completions.create(
        model=MODEL,
        temperature=0.0,
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )


def run_reporting_agent(
    csv_path: str = str(DEFAULT_LOG_PATH),
    output_path: str = str(DEFAULT_REPORT_PATH),
) -> str:
    client = Groq(api_key=GROQ_API_KEY)
    tools = get_groq_tool_schemas()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Process site logs at '{csv_path}' and export the HTML report to '{output_path}'.",
        },
    ]

    for step in range(1, MAX_STEPS + 1):
        try:
            resp = call_llm(client, messages, tools)
        except BadRequestError as exc:
            # Cognitive self-healing: feed schema/tool error back into the loop
            messages.append({
                "role": "user",
                "content": f"Tool call failed validation ({exc}). Fix your JSON arguments and retry.",
            })
            continue

        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or "Report generation complete."

        for tc in msg.tool_calls:
            print(f"[Step {step}] Tool -> {tc.function.name}")
            try:
                tool_output = execute_tool(tc.function.name, tc.function.arguments)
            except Exception as err:
                tool_output = f'{{"error": "{err}"}}'

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": tool_output,
            })

    raise RuntimeError(f"Agent exceeded max_steps ({MAX_STEPS}) without finishing.")


if __name__ == "__main__":
    summary = run_reporting_agent()
    print("\n" + summary)
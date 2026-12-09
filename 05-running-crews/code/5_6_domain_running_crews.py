"""
Module 5 Deep-Dive: Sequential, Parallel, and Batch Crews Across Banking, Medical, and Retail
Concept: Parallel `async_execution=True`, Sequential Pipelines, and `kickoff_for_each`
Read first: 05-running-crews/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 05-running-crews\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 05-running-crews\\deep-dive\\code\\domain_examples.py --domain banking
"""

import argparse
import atexit
import io
import logging
import os
import re
import sys
import urllib.error
import urllib.request
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    with urllib.request.urlopen("http://localhost:5000/", timeout=1.5):
        pass
    import mlflow

    mlflow.set_tracking_uri("http://localhost:5000/")
    mlflow.set_experiment("crewai-masterclass")
    mlflow.crewai.autolog()
    atexit.register(mlflow.flush_trace_async_logging)
except (urllib.error.URLError, OSError):
    print(
        "[WARNING] MLflow server is not running at http://localhost:5000/ - traces will not be recorded.\n"
        "          Start it in another terminal with:\n"
        "          .venv\\Scripts\\mlflow.exe server --host 127.0.0.1 --port 5000\n",
        file=sys.stderr,
    )

from crewai import LLM, Agent, Crew, Process, Task

SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"
cfg = (
    dict(re.findall(r"^[ \t]*(\w+)[ \t]*=[ \t]*['\"]?(.*?)['\"]?[ \t]*$", SETTINGS.read_text(encoding="utf-8"), re.M))
    if SETTINGS.exists()
    else {}
)


def _build_llm() -> LLM:
    """Use the first real API key found (OpenAI, Claude, Gemini, Groq, OpenRouter, NVIDIA), or fall back to local Ollama."""
    def _key(*names: str) -> str:
        for n in names:
            v = (cfg.get(n) or os.environ.get(n) or "").strip()
            if v and "FAKE" not in v.upper() and "REPLACE" not in v.upper():
                return v
        return ""

    providers = [
        (("OPENAI_API_KEY",), "OPENAI_MODEL", "gpt-4o-mini", None),
        (("ANTHROPIC_API_KEY",), "CLAUDE_MODEL", "anthropic/claude-haiku-4-5", None),
        (("GEMINI_API_KEY", "GOOGLE_API_KEY"), "GEMINI_MODEL", "gemini/gemini-3.5-flash-lite", None),
        (("GROQ_API_KEY",), "GROQ_MODEL", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
        (("OPENROUTER_API_KEY",), "OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free", "https://openrouter.ai/api/v1"),
        (("NVIDIA_API_KEY", "NVDIA_API_KEY"), "NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b", "https://integrate.api.nvidia.com/v1"),
    ]
    for key_vars, model_var, default_model, base_url in providers:
        api_key = _key(*key_vars)
        if api_key:
            model = cfg.get(model_var) or os.environ.get(model_var) or default_model
            if model_var == "GEMINI_MODEL" and not model.startswith("gemini/"):
                model = f"gemini/{model}"
            kwargs = {"model": model, "api_key": api_key}
            if base_url:
                kwargs.update({"custom_openai": True, "base_url": base_url})
            return LLM(**kwargs)

    ollama_url = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = cfg.get("OLLAMA_MODEL") or os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    return LLM(model=f"ollama/{ollama_model}", base_url=ollama_url, context_window_size=131072)


llm = _build_llm()

def run_banking() -> None:
    fraud = Agent(role="Fraud Risk Analyst", goal="Spot fraud signals in a loan application", backstory="Bank fraud specialist.", llm=llm)
    credit = Agent(role="Credit Risk Analyst", goal="Assess repayment capacity", backstory="Credit underwriter.", llm=llm)
    judge = Agent(role="Senior Loan Officer", goal="Combine both reviews into a clear recommendation", backstory="Balanced decision maker.", llm=llm)

    app = "Applicant: 5 yrs employment, $80k income, 720 credit score, verified ID, requesting $15k personal loan."
    t_fraud = Task(description=f"Check fraud risk for: {app}", expected_output="2 short bullets.", agent=fraud, async_execution=True)
    t_credit = Task(description=f"Check credit risk for: {app}", expected_output="2 short bullets.", agent=credit, async_execution=True)
    t_judge = Task(description="Combine fraud and credit reviews into a 3-sentence recommendation.", expected_output="Plain text recommendation (Approve / Review / Decline + reason).", agent=judge, context=[t_fraud, t_credit])

    print("\n===== DOMAIN 1: BANKING (Parallel Risk Checks -> Judge) =====\n")
    print(Crew(agents=[fraud, credit, judge], tasks=[t_fraud, t_credit, t_judge], process=Process.sequential).kickoff().raw.strip())


def run_medical() -> None:
    triage = Agent(role="Triage Nurse", goal="Assess urgency from intake notes", backstory="ER triage nurse.", llm=llm)
    writer = Agent(role="Discharge Educator", goal="Write simple home-care instructions", backstory="Patient advocate.", llm=llm)
    t1 = Task(description="Patient has a mild ankle sprain, X-ray negative for fracture.", expected_output="3 concise clinical care points.", agent=triage)
    t2 = Task(description="Turn the clinical points into friendly home-care steps (RICE + when to return).", expected_output="Plain text under 60 words.", agent=writer, context=[t1])
    print("\n===== DOMAIN 2: MEDICAL (Sequential Triage -> Discharge) =====\n")
    print(Crew(agents=[triage, writer], tasks=[t1, t2], process=Process.sequential).kickoff().raw.strip())


def run_retail() -> None:
    router = Agent(role="Retail Ticket Classifier", goal="Assign department and priority", backstory="Customer operations lead.", llm=llm)
    task = Task(description="Classify this ticket: '{ticket}'", expected_output="One plain-text line: Department | Priority | 1-sentence action.", agent=router)
    crew = Crew(agents=[router], tasks=[task])
    tickets = [
        {"ticket": "My package arrived with a cracked screen."},
        {"ticket": "Can I change my delivery address before shipping?"},
        {"ticket": "I was charged twice for order #9912."},
    ]
    print("\n===== DOMAIN 3: RETAIL (Batch kickoff_for_each on 3 Tickets) =====\n")
    outputs = crew.kickoff_for_each(inputs=tickets)
    for i, out in enumerate(outputs, 1):
        print(f"{i}. {out.raw.strip()}")


RUNNERS = {"banking": run_banking, "medical": run_medical, "retail": run_retail}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run multi-domain deep-dive examples.")
    parser.add_argument(
        "--domain",
        choices=["all", *RUNNERS.keys()],
        default="all",
        help="Run a single domain or all domains (default: all).",
    )
    args = parser.parse_args()
    if args.domain == "all":
        for fn in RUNNERS.values():
            fn()
    else:
        RUNNERS[args.domain]()


if __name__ == "__main__":
    main()

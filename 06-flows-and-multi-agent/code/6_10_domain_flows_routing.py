"""
Module 9 Deep-Dive: Event-Driven Flows & Routing Across Banking, Medical, and Retail
Concept: `Flow` + Typed `BaseModel` State + `@router` Branching into Domain Crews
Read first: 09-flows/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 09-flows\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 09-flows\\deep-dive\\code\\domain_examples.py --domain banking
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

from crewai.flow.flow import Flow, listen, router, start
from pydantic import BaseModel


class LoanState(BaseModel):
    credit_score: int = 750
    amount: int = 12000
    decision: str = ""


class LoanRoutingFlow(Flow[LoanState]):
    @start()
    def screen(self):
        return self.state.credit_score

    @router(screen)
    def decide_path(self):
        return "auto_approve" if self.state.credit_score >= 700 and self.state.amount <= 25000 else "manual_review"

    @listen("auto_approve")
    def approve_crew(self):
        agent = Agent(role="Loan Concierge", goal="Write a clear pre-approval notice", backstory="Friendly banker.", llm=llm)
        task = Task(description=f"Draft a 2-sentence pre-approval note for a ${self.state.amount:,} loan.", expected_output="2 plain-text sentences.", agent=agent)
        self.state.decision = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
        return self.state.decision

    @listen("manual_review")
    def review_crew(self):
        agent = Agent(role="Underwriting Liaison", goal="Explain manual review clearly", backstory="Transparent loan officer.", llm=llm)
        task = Task(description=f"Explain in 2 sentences that the ${self.state.amount:,} request needs underwriter review.", expected_output="2 plain-text sentences.", agent=agent)
        self.state.decision = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
        return self.state.decision


class TriageState(BaseModel):
    chest_pain: bool = False
    fever_f: float = 100.2
    guidance: str = ""


class MedicalTriageFlow(Flow[TriageState]):
    @start()
    def assess(self):
        return self.state.chest_pain

    @router(assess)
    def route_urgency(self):
        return "urgent" if self.state.chest_pain or self.state.fever_f >= 103.0 else "routine"

    @listen("urgent")
    def urgent_response(self):
        self.state.guidance = "URGENT: Seek emergency medical evaluation immediately or call emergency services."
        return self.state.guidance

    @listen("routine")
    def routine_crew(self):
        agent = Agent(role="Clinic Nurse", goal="Share calm routine-visit guidance", backstory="Primary care nurse.", llm=llm)
        task = Task(description=f"Patient has mild fever ({self.state.fever_f}F), no red flags. Give 2-sentence guidance.", expected_output="2 plain-text sentences reminding them to contact a doctor if symptoms worsen.", agent=agent)
        self.state.guidance = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
        return self.state.guidance


class ReturnState(BaseModel):
    days_since_delivery: int = 10
    result: str = ""


class RetailReturnFlow(Flow[ReturnState]):
    @start()
    def check_window(self):
        return self.state.days_since_delivery

    @router(check_window)
    def route_return(self):
        return "instant_refund" if self.state.days_since_delivery <= 30 else "exception_review"

    @listen("instant_refund")
    def refund_crew(self):
        agent = Agent(role="Returns Bot", goal="Confirm instant return label", backstory="Helpful retail assistant.", llm=llm)
        task = Task(description="Confirm return is within the 30-day window and a prepaid label is ready.", expected_output="2 plain-text sentences.", agent=agent)
        self.state.result = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
        return self.state.result

    @listen("exception_review")
    def exception_crew(self):
        agent = Agent(role="Store Manager", goal="Handle late return politely", backstory="Customer-focused manager.", llm=llm)
        task = Task(description="Explain politely that the 30-day window passed, and offer store credit review.", expected_output="2 plain-text sentences.", agent=agent)
        self.state.result = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
        return self.state.result


def run_banking() -> None:
    print("\n===== DOMAIN 1: BANKING (Loan Routing Flow) =====\n")
    print(LoanRoutingFlow().kickoff())


def run_medical() -> None:
    print("\n===== DOMAIN 2: MEDICAL (Patient Triage Flow) =====\n")
    print(MedicalTriageFlow().kickoff())


def run_retail() -> None:
    print("\n===== DOMAIN 3: RETAIL (Return Window Routing Flow) =====\n")
    print(RetailReturnFlow().kickoff())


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

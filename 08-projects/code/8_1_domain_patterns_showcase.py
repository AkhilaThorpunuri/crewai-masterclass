"""
Module 10 Deep-Dive: Production Patterns Across Retail, Banking, and Education
Concept: Choosing the Right Pattern (Parallel, Relay, Guardrail) for Real Domain Problems
Read first: 10-simple-patterns/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 10-simple-patterns\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 10-simple-patterns\\deep-dive\\code\\domain_examples.py --domain retail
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

from crewai.tasks.task_output import TaskOutput


def run_retail() -> None:
    pricing = Agent(role="Pricing Analyst", goal="Assess competitor price gap", backstory="Retail strategist.", llm=llm)
    stock = Agent(role="Stock Analyst", goal="Assess inventory cushion", backstory="Supply chain analyst.", llm=llm)
    lead = Agent(role="Merchandising Lead", goal="Decide Hold or Discount", backstory="Decisive retail manager.", llm=llm)
    t1 = Task(description="Our price: $80. Competitor price: $72.", expected_output="1 sentence on price gap.", agent=pricing, async_execution=True)
    t2 = Task(description="We have 400 units left and season ends in 3 weeks.", expected_output="1 sentence on stock urgency.", agent=stock, async_execution=True)
    t3 = Task(description="Decide Hold or Discount and explain in 2 sentences.", expected_output="2 plain-text sentences.", agent=lead, context=[t1, t2])
    print("\n===== DOMAIN 1: RETAIL (Parallel Pattern: Price + Stock -> Decision) =====\n")
    print(Crew(agents=[pricing, stock, lead], tasks=[t1, t2, t3]).kickoff().raw.strip())


def run_banking() -> None:
    drafter = Agent(role="Support Drafter", goal="Explain fee waiver clearly", backstory="Helpful banker.", llm=llm)
    reviewer = Agent(role="Compliance Editor", goal="Keep tone polite and accurate", backstory="Bank compliance editor.", llm=llm)
    t1 = Task(description="Draft a short reply confirming a one-time $35 overdraft fee waiver.", expected_output="3 plain-text sentences.", agent=drafter)
    t2 = Task(description="Polish the draft to be polite, clear, and under 40 words.", expected_output="Plain text under 40 words.", agent=reviewer, context=[t1])
    print("\n===== DOMAIN 2: BANKING (Relay Pattern: Draft -> Compliance Review) =====\n")
    print(Crew(agents=[drafter, reviewer], tasks=[t1, t2]).kickoff().raw.strip())


def _study_guardrail(output: TaskOutput) -> tuple[bool, str]:
    text = output.raw.strip()
    if len(text.split()) > 55:
        return False, "Keep the study plan under 55 words."
    return True, text


def run_education() -> None:
    coach = Agent(role="Study Planner", goal="Create realistic daily study blocks", backstory="Student success coach.", llm=llm)
    task = Task(description="Make a 3-day revision plan for a Biology quiz (1 hour/day).", expected_output="Plain text, 3 short lines (Day 1, Day 2, Day 3), under 55 words.", agent=coach, guardrail=_study_guardrail, guardrail_max_retries=2)
    print("\n===== DOMAIN 3: EDUCATION (Guardrail Pattern: Concise Study Plan) =====\n")
    print(Crew(agents=[coach], tasks=[task]).kickoff().raw.strip())


RUNNERS = {"retail": run_retail, "banking": run_banking, "education": run_education}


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

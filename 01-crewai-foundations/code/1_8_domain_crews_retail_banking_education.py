"""
Module 4 Deep-Dive: Core CrewAI Building Blocks Across Retail, Banking, and Education
Concept: Agents, Tasks, `context`, and `CrewOutput` in Production Domains
Read first: 04-crewai-basics/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 04-crewai-basics\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 04-crewai-basics\\deep-dive\\code\\domain_examples.py --domain retail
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

def run_retail() -> None:
    planner = Agent(role="Inventory Analyst", goal="Identify urgent restock items", backstory="Supply chain specialist.", llm=llm)
    buyer = Agent(role="Purchasing Coordinator", goal="Draft concise reorder actions", backstory="Retail operations buyer.", llm=llm)
    t1 = Task(description="Stock data: Winter Jackets (4 left, sells 10/week), Socks (120 left, sells 15/week). Identify urgent restocks.", expected_output="2 bullet points.", agent=planner)
    t2 = Task(description="Write a 2-sentence reorder memo to the supplier for the urgent item only.", expected_output="2 plain-text sentences.", agent=buyer, context=[t1])
    res = Crew(agents=[planner, buyer], tasks=[t1, t2]).kickoff()
    print("\n===== DOMAIN 1: RETAIL (Inventory Restock Crew) =====\n")
    print(res.raw.strip())


def run_banking() -> None:
    monitor = Agent(role="Fraud Operations Analyst", goal="Summarize suspicious account activity clearly", backstory="Bank security specialist.", llm=llm)
    t1 = Task(description="Alert: 3 rapid ATM withdrawals totaling $1,500 in a new city within 10 minutes. Summarize action for the shift lead.", expected_output="Plain text: 1 headline + 2 action bullets.", agent=monitor)
    res = Crew(agents=[monitor], tasks=[t1]).kickoff()
    print("\n===== DOMAIN 2: BANKING (Fraud Alert Brief) =====\n")
    print(res.raw.strip())


def run_education() -> None:
    grader = Agent(role="Math Rubric Reviewer", goal="Identify strengths and one skill gap", backstory="Supportive math tutor.", llm=llm)
    coach = Agent(role="Study Coach", goal="Suggest one 15-minute practice activity", backstory="Encouraging academic coach.", llm=llm)
    t1 = Task(description="Student solved 8/10 algebra equations correctly but missed both word problems.", expected_output="2 short sentences: 1 strength, 1 gap.", agent=grader)
    t2 = Task(description="Suggest one encouraging 15-minute practice routine to fix the gap.", expected_output="Plain text under 50 words.", agent=coach, context=[t1])
    res = Crew(agents=[grader, coach], tasks=[t1, t2]).kickoff()
    print("\n===== DOMAIN 3: EDUCATION (Student Feedback Crew) =====\n")
    print(res.raw.strip())
    print(f"\n[CrewOutput check: {len(res.tasks_output)} task outputs captured]")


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

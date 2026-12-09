"""
Module 8 Deep-Dive: Hierarchical Manager Delegation Across Banking, Medical, and Education
Concept: Custom `manager_agent` Coordinating Domain Specialists (`Process.hierarchical`)
Read first: 08-advanced-crews/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 08-advanced-crews\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 08-advanced-crews\\deep-dive\\code\\domain_examples.py --domain banking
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

def _run_hierarchical(title: str, manager_role: str, spec1: tuple[str, str], spec2: tuple[str, str], brief_text: str) -> None:
    manager = Agent(role=manager_role, goal="Delegate parts of the brief to the right specialist and combine into a concise answer", backstory="Experienced team lead.", llm=llm, allow_delegation=True)
    a1 = Agent(role=spec1[0], goal=spec1[1], backstory="Focused specialist.", llm=llm, allow_delegation=False)
    a2 = Agent(role=spec2[0], goal=spec2[1], backstory="Focused specialist.", llm=llm, allow_delegation=False)
    task = Task(description=brief_text, expected_output="A concise plain-text response with 2 labelled sections.")
    crew = Crew(agents=[a1, a2], tasks=[task], process=Process.hierarchical, manager_agent=manager)
    print(f"\n===== {title} =====\n")
    print(crew.kickoff().raw.strip())


def run_banking() -> None:
    _run_hierarchical(
        "DOMAIN 1: BANKING (Branch Manager -> Fraud + Card Specialists)",
        "Branch Operations Manager",
        ("Fraud Specialist", "Advise how to secure a compromised account"),
        ("Card Services Specialist", "Explain how a replacement debit card is issued"),
        "Customer lost their debit card and saw a suspicious charge. Provide: 1) Security steps, 2) Card replacement steps.",
    )


def run_medical() -> None:
    _run_hierarchical(
        "DOMAIN 2: MEDICAL (Care Coordinator -> Triage + Insurance Specialists)",
        "Patient Care Coordinator",
        ("Triage Nurse", "Suggest safe pre-visit preparation steps"),
        ("Insurance Navigator", "Explain what coverage documents to bring"),
        "New patient booked a specialist knee consultation. Provide: 1) Pre-visit prep, 2) Insurance checklist.",
    )


def run_education() -> None:
    _run_hierarchical(
        "DOMAIN 3: EDUCATION (Academic Dean -> Study Coach + Career Advisor)",
        "Academic Dean",
        ("Study Coach", "Create a 2-week exam prep tip"),
        ("Career Advisor", "Suggest 1 internship search step"),
        "Final-year CS student has exams in 2 weeks and wants a summer internship. Provide: 1) Exam tip, 2) Internship step.",
    )


RUNNERS = {"banking": run_banking, "medical": run_medical, "education": run_education}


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

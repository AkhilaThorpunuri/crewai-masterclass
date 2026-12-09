"""
Module 2 Deep-Dive: Multi-Agent Pipelines Across Banking, Medical, and Education
Concept: Specialist Handoffs & Separation of Concerns
Read first: 02-multi-agent-thinking/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 02-multi-agent-thinking\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 02-multi-agent-thinking\\deep-dive\\code\\domain_examples.py --domain banking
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
    analyst = Agent(role="Loan Analyst", goal="Assess key loan eligibility factors", backstory="Detail-oriented underwriter.", llm=llm)
    compliance = Agent(role="Compliance Reviewer", goal="Ensure fair, transparent disclosures", backstory="Banking compliance officer.", llm=llm)
    t1 = Task(description="Evaluate a $20,000 car loan request: income $65k/yr, credit score 740, no missed payments.", expected_output="3 short bullet points of strengths and risks.", agent=analyst)
    t2 = Task(description="Turn the analyst notes into a clear, compliant customer pre-qualification summary.", expected_output="Plain text (under 70 words, no JSON) stating next steps and noting final approval requires verification.", agent=compliance, context=[t1])
    print("\n===== DOMAIN 1: BANKING (Loan Pre-Qualification Relay) =====\n")
    print(Crew(agents=[analyst, compliance], tasks=[t1, t2]).kickoff().raw.strip())


def run_medical() -> None:
    clinician = Agent(role="Clinical Note Summarizer", goal="Extract key symptoms and red flags", backstory="Experienced triage nurse.", llm=llm)
    translator = Agent(role="Patient Communication Specialist", goal="Explain next steps in calm, simple language", backstory="Health educator.", llm=llm)
    t1 = Task(description="Summarize intake: 3-day mild fever (100.4F), sore throat, no breathing difficulty.", expected_output="3 concise clinical bullets.", agent=clinician)
    t2 = Task(description="Write a calm patient follow-up note based on the summary, advising when to see a doctor.", expected_output="Plain text (under 70 words, no JSON) with a reminder to seek medical care if symptoms worsen.", agent=translator, context=[t1])
    print("\n===== DOMAIN 2: MEDICAL (Intake to Patient Guidance) =====\n")
    print(Crew(agents=[clinician, translator], tasks=[t1, t2]).kickoff().raw.strip())


def run_education() -> None:
    teacher = Agent(role="Curriculum Planner", goal="Break a topic into 3 clear learning objectives", backstory="Middle-school science teacher.", llm=llm)
    quizzer = Agent(role="Assessment Designer", goal="Write short check-for-understanding questions", backstory="Instructional designer.", llm=llm)
    t1 = Task(description="Create 3 learning objectives for a 20-minute lesson on fractions for Grade 5.", expected_output="3 numbered learning objectives.", agent=teacher)
    t2 = Task(description="Write 2 short practice questions aligned with those objectives.", expected_output="Plain text: the 3 objectives followed by 2 short questions.", agent=quizzer, context=[t1])
    print("\n===== DOMAIN 3: EDUCATION (Lesson Plan to Quiz) =====\n")
    print(Crew(agents=[teacher, quizzer], tasks=[t1, t2]).kickoff().raw.strip())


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

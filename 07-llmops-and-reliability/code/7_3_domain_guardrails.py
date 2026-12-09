"""
Module 7 Deep-Dive: Guardrails & Structured Outputs Across Banking, Medical, and Retail
Concept: Python Guardrails + Automatic Retries on Domain Compliance Rules
Read first: 07-reliable-outputs/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 07-reliable-outputs\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 07-reliable-outputs\\deep-dive\\code\\domain_examples.py --domain banking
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


def banking_guardrail(output: TaskOutput) -> tuple[bool, str]:
    text = output.raw.strip()
    if "guaranteed" in text.lower():
        return False, "Never promise 'guaranteed' loan approval. Rewrite with compliant wording."
    if len(text.split()) > 45:
        return False, "Keep the reply under 45 words."
    return True, text


def medical_guardrail(output: TaskOutput) -> tuple[bool, str]:
    text = output.raw.strip()
    if "doctor" not in text.lower() and "clinician" not in text.lower():
        return False, "Must include a clear reminder to consult a doctor or clinician."
    return True, text


def retail_guardrail(output: TaskOutput) -> tuple[bool, str]:
    text = output.raw.strip()
    if "$49" not in text:
        return False, "Must mention the exact sale price '$49'."
    if len(text.split()) > 25:
        return False, "Must be 25 words or fewer."
    return True, text


def run_banking() -> None:
    agent = Agent(role="Bank Marketing Writer", goal="Write compliant credit offers", backstory="Consumer banking writer.", llm=llm)
    task = Task(description="Write a short message inviting customers to apply for a personal loan.", expected_output="Plain text under 45 words, compliant.", agent=agent, guardrail=banking_guardrail, guardrail_max_retries=2)
    print("\n===== DOMAIN 1: BANKING (Compliance Guardrail) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_medical() -> None:
    agent = Agent(role="Health Info Assistant", goal="Share safe general wellness tips", backstory="Careful health educator.", llm=llm)
    task = Task(description="Give 2 general tips for managing seasonal allergies.", expected_output="Plain text, 2 short sentences.", agent=agent, guardrail=medical_guardrail, guardrail_max_retries=2)
    print("\n===== DOMAIN 2: MEDICAL (Mandatory Clinician Disclaimer Guardrail) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_retail() -> None:
    agent = Agent(role="Retail Copywriter", goal="Write punchy sale banners", backstory="E-commerce copywriter.", llm=llm)
    task = Task(description="Write a short promo for our Bluetooth Speaker on sale for $49.", expected_output="Plain text, max 25 words, include $49.", agent=agent, guardrail=retail_guardrail, guardrail_max_retries=2)
    print("\n===== DOMAIN 3: RETAIL (Price & Word-Count Guardrail) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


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

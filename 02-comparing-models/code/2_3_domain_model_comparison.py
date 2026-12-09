"""
Module 3 Deep-Dive: Model Trade-offs Across Retail, Banking, and Medical
Concept: Comparing Local vs. Cloud Models on Domain Constraints
Read first: 03-comparing-models/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 03-comparing-models\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 03-comparing-models\\deep-dive\\code\\domain_examples.py --domain retail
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

import time


def _run_domain_prompt(domain_label: str, role: str, prompt: str, expected: str) -> None:
    agent = Agent(role=role, goal="Follow every constraint accurately", backstory="Precise domain specialist.", llm=llm)
    task = Task(description=prompt, expected_output=expected, agent=agent)
    t0 = time.perf_counter()
    out = Crew(agents=[agent], tasks=[task]).kickoff().raw.strip()
    dt = time.perf_counter() - t0
    print(f"\n===== {domain_label} ({llm.model} | {dt:.1f}s) =====\n")
    print(out)


def run_retail() -> None:
    _run_domain_prompt(
        "DOMAIN 1: RETAIL (Return Policy Accuracy)",
        "Retail Support Writer",
        "Write a 2-sentence reply stating: free returns within 30 days on orders over $50; $6 return label fee under $50.",
        "Exactly 2 plain-text sentences containing $50, 30 days, and $6.",
    )


def run_banking() -> None:
    _run_domain_prompt(
        "DOMAIN 2: BANKING (Fee Disclosure Precision)",
        "Banking Disclosure Writer",
        "State our wire fees: $25 domestic outgoing wire, $0 incoming wire, same-day cutoff 4:00 PM ET. Do not invent other fees.",
        "Plain text under 45 words listing only those three facts.",
    )


def run_medical() -> None:
    _run_domain_prompt(
        "DOMAIN 3: MEDICAL (Private Clinic Prep - Ideal for Local Ollama)",
        "Clinic Intake Coordinator",
        "Give a 3-bullet fasting blood-test prep checklist: fast 8-12 hours, water is allowed, bring photo ID and insurance card.",
        "Exactly 3 plain-text bullets starting with '- '.",
    )


RUNNERS = {"retail": run_retail, "banking": run_banking, "medical": run_medical}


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

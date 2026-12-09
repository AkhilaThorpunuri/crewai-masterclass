"""
6.12 Mixing Models (Strong Cloud Planner + Cheap/Local Worker)
Module 6 · Flows & Multi-Agent Patterns | Read first: 06-flows-and-multi-agent/md/6_12_mixing_models.md

What you'll learn:
  Different agents in the SAME crew can use DIFFERENT models:
    - A stronger Cloud LLM (Gemini, Claude, OpenAI, Groq, OpenRouter, or NVIDIA)
      handles planning, risk analysis, or clinical synthesis.
    - A free local Ollama model (llama3.2:3b) handles simple formatting/drafting.
  Demonstrated across 3 real-world domains: Banking, Medical, and Retail.

Run (from the repo root):
  .venv\\Scripts\\python 06-flows-and-multi-agent\\code\\6_12_mixing_models.py
  .venv\\Scripts\\python 06-flows-and-multi-agent\\code\\6_12_mixing_models.py --domain banking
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


def _get_key(*names: str) -> str:
    for n in names:
        v = (cfg.get(n) or os.environ.get(n) or "").strip()
        if v and "FAKE" not in v.upper() and "REPLACE" not in v.upper():
            return v
    return ""


def _ollama_is_running(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}/api/tags", timeout=2):
            return True
    except (urllib.error.URLError, OSError):
        return False


def _build_mixed_llms() -> tuple[LLM, LLM]:
    """Return (planner_llm, worker_llm): strong Cloud model for planning, local Ollama for drafting."""
    providers = [
        (("OPENAI_API_KEY",), "OPENAI_MODEL", "gpt-4o-mini", None),
        (("ANTHROPIC_API_KEY",), "CLAUDE_MODEL", "anthropic/claude-haiku-4-5", None),
        (("GEMINI_API_KEY", "GOOGLE_API_KEY"), "GEMINI_MODEL", "gemini/gemini-3.5-flash-lite", None),
        (("GROQ_API_KEY",), "GROQ_MODEL", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
        (("OPENROUTER_API_KEY",), "OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free", "https://openrouter.ai/api/v1"),
        (("NVIDIA_API_KEY", "NVDIA_API_KEY"), "NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b", "https://integrate.api.nvidia.com/v1"),
    ]
    cloud_llm = None
    for key_vars, model_var, default_model, base_url in providers:
        api_key = _get_key(*key_vars)
        if api_key:
            model = cfg.get(model_var) or os.environ.get(model_var) or default_model
            if model_var == "GEMINI_MODEL" and not model.startswith("gemini/"):
                model = f"gemini/{model}"
            kwargs = {"model": model, "api_key": api_key}
            if base_url:
                kwargs.update({"custom_openai": True, "base_url": base_url})
            cloud_llm = LLM(**kwargs)
            break

    ollama_url = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = cfg.get("OLLAMA_MODEL") or os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    local_llm = (
        LLM(model=f"ollama/{ollama_model}", base_url=ollama_url, context_window_size=131072)
        if _ollama_is_running(ollama_url)
        else None
    )

    planner_llm = cloud_llm or local_llm
    worker_llm = local_llm or cloud_llm
    if planner_llm is None or worker_llm is None:
        raise SystemExit("No cloud API key found in settings.config and Ollama is not running.")
    return planner_llm, worker_llm


planner_llm, worker_llm = _build_mixed_llms()


def _run_mixed_crew(title: str, planner_role: str, worker_role: str, plan_prompt: str, draft_prompt: str) -> None:
    planner = Agent(
        role=planner_role,
        goal="Analyze the problem carefully and produce accurate key decisions",
        backstory="Senior domain strategist.",
        llm=planner_llm,
    )
    worker = Agent(
        role=worker_role,
        goal="Turn the strategist's notes into a clear, friendly plain-text message",
        backstory="Fast, concise communicator.",
        llm=worker_llm,
    )
    t_plan = Task(description=plan_prompt, expected_output="3 concise bullet points.", agent=planner)
    t_draft = Task(
        description=draft_prompt,
        expected_output="Plain text only (no JSON, under 55 words).",
        agent=worker,
        context=[t_plan],
    )
    out = Crew(agents=[planner, worker], tasks=[t_plan, t_draft], process=Process.sequential).kickoff().raw.strip()
    print(f"\n===== {title} =====")
    print(f"Planner LLM: {planner_llm.model}  |  Worker LLM: {worker_llm.model}\n")
    print(out)


def run_banking() -> None:
    _run_mixed_crew(
        "DOMAIN 1: BANKING (Cloud Risk Planner -> Local Support Writer)",
        "Senior Credit Risk Planner",
        "Customer Support Drafter",
        "Applicant earns $75k/yr, credit score 695, wants a $15k auto loan. List 3 review points and next documents needed.",
        "Rewrite the planner's points into a friendly 3-sentence customer update.",
    )


def run_medical() -> None:
    _run_mixed_crew(
        "DOMAIN 2: MEDICAL (Cloud Clinical Planner -> Local Patient Educator)",
        "Clinical Care Planner",
        "Patient Educator",
        "Patient recovering from a minor wrist sprain (no fracture). List 3 safe recovery steps and 1 red-flag symptom.",
        "Turn those notes into a calm, plain-text patient summary reminding them to contact a doctor if symptoms worsen.",
    )


def run_retail() -> None:
    _run_mixed_crew(
        "DOMAIN 3: RETAIL (Cloud Merchandising Strategist -> Local Copywriter)",
        "Merchandising Strategist",
        "Retail Copywriter",
        "Winter coats have 300 units left with 2 weeks of winter remaining (price $120). Decide the best clearance offer.",
        "Write a punchy 2-sentence store promo banner based on the strategist's offer.",
    )


RUNNERS = {"banking": run_banking, "medical": run_medical, "retail": run_retail}


def main() -> None:
    parser = argparse.ArgumentParser(description="Mixing strong planner + local worker models across domains.")
    parser.add_argument("--domain", choices=["all", *RUNNERS.keys()], default="all")
    args = parser.parse_args()
    if args.domain == "all":
        for fn in RUNNERS.values():
            fn()
    else:
        RUNNERS[args.domain]()


if __name__ == "__main__":
    main()

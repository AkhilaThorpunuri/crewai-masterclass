"""
4.4 Async Crews
Module 4 · Running Crews | Read first: 05-running-crews/basic/md/4_4_async_crews.md

What you'll learn:
  4.3 ran TASKS in parallel inside one crew.
  Here we run whole, separate CREWS at the same time with
  kickoff_async() + asyncio.gather(), and measure the speed-up.

Run (from the repo root):
  .venv\\Scripts\\python 05-running-crews\\basic\\code\\4_4_async_crews.py
"""

import asyncio
import os
import re
import sys
import time
from pathlib import Path

import logging
import warnings
warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
sys.stdout.reconfigure(encoding="utf-8")

import atexit
import urllib.error
import urllib.request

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

from crewai import LLM, Agent, Crew, Task

# --- LLM setup: read the NVIDIA key from settings.config (repo root) ---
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

COUNTRIES = ["Japan", "Peru", "Kenya"]


def make_crew() -> Crew:
    """Each country gets its own, independent crew."""
    guide = Agent(role="Travel Guide", goal="Give quick travel tips", backstory="You've been everywhere.", llm=llm)
    tip = Task(description="Give the single best travel tip for {country}.", expected_output="One sentence.", agent=guide)
    return Crew(agents=[guide], tasks=[tip])


# 1) One after another: total = sum of all three
start = time.perf_counter()
one_by_one = [make_crew().kickoff(inputs={"country": c}) for c in COUNTRIES]
sequential_time = time.perf_counter() - start


# 2) All at once: total ≈ the slowest one
async def run_all_at_once():
    jobs = [make_crew().kickoff_async(inputs={"country": c}) for c in COUNTRIES]  # nothing runs yet
    return await asyncio.gather(*jobs)  # start them all and wait for every one


start = time.perf_counter()
together = asyncio.run(run_all_at_once())
async_time = time.perf_counter() - start

print("\n===== RESULTS (async run) =====\n")
for country, result in zip(COUNTRIES, together):
    print(f"{country:<6} {result.raw.strip()}")

print("\n===== SPEED =====\n")
print(f"One by one     : {sequential_time:5.1f}s")
print(f"All at once    : {async_time:5.1f}s")
print(f"Speed-up       : {sequential_time / async_time:.1f}x")

# ---------------------------------------------------------------
# Takeaways
#   - kickoff_async returns an awaitable; asyncio.gather runs many together.
#   - Great for independent jobs: one crew per customer, per file, per country.
#   - LLM calls spend most time WAITING on the network, so overlap is cheap.
#   - Watch your provider's rate limits when you run many at once.

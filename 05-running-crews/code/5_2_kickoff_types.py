"""
4.1 Types of Kickoff
Module 4 · Running Crews | Read first: 05-running-crews/basic/md/4_1_kickoff_types.md

What you'll learn:
  The 4 ways to start a crew, and when to use each:
    crew.kickoff(inputs)                       one job, wait for it
    crew.kickoff_for_each(list)                many jobs, one after another
    await crew.kickoff_async(inputs)           one job, without blocking
    await crew.kickoff_for_each_async(list)    many jobs, all at the same time

Run (from the repo root):
  .venv\\Scripts\\python 05-running-crews\\basic\\code\\4_1_kickoff_types.py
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


def make_crew() -> Crew:
    """A FRESH crew for each demo. Gotcha: after kickoff(), a crew's tasks keep the
    filled-in {animal}, so reusing that same crew object would repeat 'octopus'."""
    zoologist = Agent(role="Zoologist", goal="Share surprising animal facts", backstory="You love weird animal trivia.", llm=llm)
    fact = Task(description="Give one surprising fact about the {animal}.", expected_output="One sentence.", agent=zoologist)
    return Crew(agents=[zoologist], tasks=[fact])


ANIMALS = [{"animal": "octopus"}, {"animal": "owl"}, {"animal": "axolotl"}]
timings = []


def report(method: str, results, seconds: float) -> None:
    timings.append((method, len(results), seconds))
    print(f"\n----- {method}  ({seconds:.1f}s) -----")
    for r in results:
        print(f"  • {r.raw.strip()}")


# 1) kickoff: the normal case. Blocks until done.
start = time.perf_counter()
one = make_crew().kickoff(inputs={"animal": "octopus"})
report("kickoff", [one], time.perf_counter() - start)

# 2) kickoff_for_each: a batch, run one after another. Blocks.
start = time.perf_counter()
many = make_crew().kickoff_for_each(inputs=ANIMALS)
report("kickoff_for_each", many, time.perf_counter() - start)


# 3 & 4 are "async": they must be awaited inside an async function.
async def async_demos() -> None:
    # 3) kickoff_async: one job, but your program can do other things meanwhile.
    start = time.perf_counter()
    job = asyncio.create_task(make_crew().kickoff_async(inputs={"animal": "octopus"}))
    print("\n(kickoff_async started... the program is free to do other work here)")
    result = await job
    report("kickoff_async", [result], time.perf_counter() - start)

    # 4) kickoff_for_each_async: the whole batch at the same time.
    start = time.perf_counter()
    results = await make_crew().kickoff_for_each_async(inputs=ANIMALS)
    report("kickoff_for_each_async", results, time.perf_counter() - start)


asyncio.run(async_demos())

print("\n===== SUMMARY =====\n")
print(f"{'Method':<24} {'Jobs':>4} {'Seconds':>8}")
for method, jobs, seconds in timings:
    print(f"{method:<24} {jobs:>4} {seconds:>8.1f}")

# ---------------------------------------------------------------
# Takeaways
#   - kickoff: default. kickoff_for_each: simple batches.
#   - The async versions don't make ONE job faster; they let jobs overlap.
#   - Compare kickoff_for_each vs kickoff_for_each_async: same 3 jobs,
#     the async batch should finish in roughly the time of the slowest one.

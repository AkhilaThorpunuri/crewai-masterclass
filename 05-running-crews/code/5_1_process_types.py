"""
3.4 CrewAI Process Types
Module 3 · CrewAI Basics | Read first: 04-crewai-basics/basic/md/3_4_process_types.md

What you'll learn:
  The same team and the same tasks, run with both process types:
    Process.sequential   -> tasks run in the order you list them
    Process.hierarchical -> a manager agent decides who does what
  We compare who did the work, LLM calls and time.

Run (from the repo root):
  .venv\\Scripts\\python 04-crewai-basics\\basic\\code\\3_4_process_types.py
"""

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

from crewai import LLM, Agent, Crew, Process, Task
from crewai.events import LLMCallCompletedEvent, crewai_event_bus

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

# Track which agent made each LLM call
calls = []


@crewai_event_bus.on(LLMCallCompletedEvent)
def on_llm(source, event):
    calls.append(event.agent_role or "-")


def build_team():
    """Fresh agents each run, so the two runs don't share state."""
    researcher = Agent(role="Researcher", goal="Find key facts", backstory="Facts only.", llm=llm, allow_delegation=False)
    writer = Agent(role="Writer", goal="Write clear summaries", backstory="Short and simple.", llm=llm, allow_delegation=False)
    return researcher, writer


def run(process: Process) -> None:
    calls.clear()
    researcher, writer = build_team()
    if process == Process.sequential:
        # Sequential: YOU assign each task to an agent and set the order.
        tasks = [
            Task(description="List 3 facts about honeybees.", expected_output="3 bullets.", agent=researcher),
            Task(description="Write a 50-word summary from the facts.", expected_output="One paragraph.", agent=writer),
        ]
        crew = Crew(agents=[researcher, writer], tasks=tasks, process=process)
    else:
        # Hierarchical: NO agent on the task. A manager (manager_llm) delegates.
        tasks = [Task(description="Find 3 facts about honeybees, then write a 50-word summary from them.", expected_output="One paragraph.")]
        crew = Crew(agents=[researcher, writer], tasks=tasks, process=process, manager_llm=llm)

    start = time.perf_counter()
    result = crew.kickoff()
    crewai_event_bus.flush()  # wait for CrewAI's events to be delivered
    seconds = time.perf_counter() - start

    print(f"\n===== {process.value.upper()} =====\n")
    print(result.raw.strip())
    who = {role: calls.count(role) for role in dict.fromkeys(calls)}
    print(f"\nLLM calls: {len(calls)}  {who}")
    print(f"Time     : {seconds:.1f}s")


run(Process.sequential)
run(Process.hierarchical)

# ---------------------------------------------------------------
# Takeaways
#   - Sequential: predictable, cheap, you control the order. Start here.
#   - Hierarchical: flexible, a "Crew Manager" plans and delegates,
#     but it costs extra LLM calls (look at the call counts).

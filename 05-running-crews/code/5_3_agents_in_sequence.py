"""
4.2 Agents in Sequence
Module 4 · Running Crews | Read first: 05-running-crews/basic/md/4_2_agents_in_sequence.md

What you'll learn:
  In a sequential crew each task WAITS for the one before it, and the
  earlier output is passed on through `context`. We draw a timeline
  of when each task started and finished to prove it.

Run (from the repo root):
  .venv\\Scripts\\python 05-running-crews\\basic\\code\\4_2_agents_in_sequence.py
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
from crewai.events import TaskCompletedEvent, TaskStartedEvent, crewai_event_bus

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

# --- Record when each task starts and ends ---
T0 = time.perf_counter()
timeline = {}


@crewai_event_bus.on(TaskStartedEvent)
def task_started(source, event):
    timeline[event.task.name] = [time.perf_counter() - T0, None]


@crewai_event_bus.on(TaskCompletedEvent)
def task_done(source, event):
    timeline[event.task.name][1] = time.perf_counter() - T0


# --- A 3-step pipeline ---
researcher = Agent(role="Researcher", goal="Collect facts", backstory="Accurate and brief.", llm=llm)
writer = Agent(role="Writer", goal="Write a short article", backstory="Clear and friendly.", llm=llm)
editor = Agent(role="Editor", goal="Polish the article", backstory="Strict but kind.", llm=llm)

research = Task(name="1 research", description="List 4 facts about {topic}.", expected_output="4 bullets.", agent=researcher)
write = Task(name="2 write", description="Write a 100-word article on {topic} from the facts.", expected_output="One paragraph.", agent=writer, context=[research])
edit = Task(name="3 edit", description="Polish the article. Keep it under 100 words.", expected_output="The final paragraph.", agent=editor, context=[write])

crew = Crew(agents=[researcher, writer, editor], tasks=[research, write, edit], process=Process.sequential)
T0 = time.perf_counter()
result = crew.kickoff(inputs={"topic": "the deep sea"})
crewai_event_bus.flush()  # wait for CrewAI's events to be delivered

print("\n===== FINAL ARTICLE =====\n")
print(result.raw)

# --- Draw the timeline: each '█' is a slice of time ---
print("\n===== TIMELINE =====\n")
total = max(end for _, end in timeline.values())
for name, (start, end) in timeline.items():
    left = int(start / total * 50)
    width = max(1, int((end - start) / total * 50))
    print(f"{name:<11} |{' ' * left}{'█' * width}{' ' * (50 - left - width)}| {start:5.1f}s -> {end:5.1f}s")
print(f"\nTotal: {total:.1f}s. No bars overlap: each task waited for the previous one.")

# ---------------------------------------------------------------
# Takeaways
#   - Sequential = an assembly line. Order is the list order.
#   - context=[earlier_task] is how output is handed forward.
#   - Total time = sum of all steps. Module 4.3 shows how to overlap them.

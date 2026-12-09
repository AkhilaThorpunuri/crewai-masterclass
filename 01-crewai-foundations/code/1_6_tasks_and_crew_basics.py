"""
3.3 CrewAI Components
Module 3 · CrewAI Basics | Read first: 04-crewai-basics/basic/md/3_3_crewai_components.md

What you'll learn:
  The core components in one program: LLM, Agent, Tool, Task, Crew, Process,
  and the CrewOutput result object you get back.
  At the end we print a "component map" of everything that ran.

Run (from the repo root):
  .venv\\Scripts\\python 04-crewai-basics\\basic\\code\\3_3_crewai_components.py
"""

import os
import re
import sys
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
from crewai.tools import tool

# COMPONENT: LLM ------------------------------------------------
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


# COMPONENT: Tool -----------------------------------------------
@tool("Reading time")
def reading_time(text: str) -> str:
    """Estimate how long a text takes to read (200 words per minute)."""
    words = len(text.split())
    return f"{words} words, about {max(1, round(words / 200))} min"


# COMPONENT: Agents ---------------------------------------------
writer = Agent(role="Blog Writer", goal="Write short, clear blog intros", backstory="Plain words, short sentences.", llm=llm)
editor = Agent(
    role="Editor",
    goal="Polish text and report its reading time",
    backstory="You always measure reading time with your tool.",
    tools=[reading_time],
    llm=llm,
)

# COMPONENT: Tasks ----------------------------------------------
draft = Task(description="Write a 80-word blog intro about {topic}.", expected_output="One paragraph, about 80 words.", agent=writer)
polish = Task(
    description="Polish the intro, then use the reading time tool on it.",
    expected_output="The polished paragraph, then a line 'Reading time: ...'.",
    agent=editor,
    context=[draft],
)

# COMPONENT: Crew + Process -------------------------------------
crew = Crew(agents=[writer, editor], tasks=[draft, polish], process=Process.sequential)

# COMPONENT: Kickoff -> CrewOutput ------------------------------
result = crew.kickoff(inputs={"topic": "learning to code at 40"})

print("\n===== FINAL RESULT (result.raw) =====\n")
print(result.raw)

print("\n===== COMPONENT MAP =====\n")
print(f"LLM       {llm.model}")
print(f"Process   {crew.process.value}")
for agent in crew.agents:
    tools = ", ".join(t.name for t in agent.tools) or "none"
    print(f"Agent     {agent.role:<12} tools: {tools}")
for i, task_output in enumerate(result.tasks_output, 1):
    print(f"Task {i}    by {task_output.agent:<12} -> {len(task_output.raw.split())} words")

print("\n===== THE RESULT OBJECT (CrewOutput) =====\n")
print(f"result.raw           -> final text ({len(result.raw)} chars)")
print(f"result.tasks_output  -> {len(result.tasks_output)} TaskOutput objects, one per task")
print(f"result.pydantic      -> {result.pydantic}  (filled when a task uses output_pydantic, see 6.1)")
print(f"result.json_dict     -> {result.json_dict}  (filled when a task uses output_json)")

# ---------------------------------------------------------------
# Takeaways
#   - LLM thinks, Tool acts, Agent = both + identity, Task = the job,
#     Crew + Process = the team and its way of working.
#   - kickoff() returns a CrewOutput: the final answer AND every step.
#   - Memory (7.2) and Flows (Module 8) build on these same pieces.

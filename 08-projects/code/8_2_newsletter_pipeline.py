"""
2.2 Newsletter Pipeline Example
Module 2 · Thinking in Multi-Agent Systems | Read first: 02-multi-agent-thinking/basic/md/2_2_newsletter_pipeline.md

What you'll learn:
  How to design a real multi-agent pipeline:
    Researcher -> Writer -> Editor  ->  newsletter_<topic>.md
  Each agent has ONE job. Each task says exactly what it hands on.

Run (from the repo root):
  .venv\\Scripts\\python 02-multi-agent-thinking\\basic\\code\\2_2_newsletter_pipeline.py "Python tips"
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

topic = sys.argv[1] if len(sys.argv) > 1 else "Python tips"
output_file = Path(__file__).parent / "output" / f"newsletter_{re.sub(r'[^a-z0-9]+', '_', topic.lower()).strip('_')}.md"

# --- The team: one job each ---
researcher = Agent(
    role="Newsletter Researcher",
    goal="Find 3 useful, accurate ideas about {topic} for beginners",
    backstory="You pick ideas readers can use today, and explain why each matters.",
    llm=llm,
)
writer = Agent(
    role="Newsletter Writer",
    goal="Turn research notes into a friendly, scannable newsletter",
    backstory="You write short paragraphs, clear headings and a warm tone.",
    llm=llm,
)
editor = Agent(
    role="Newsletter Editor",
    goal="Make the newsletter correct, consistent and ready to send",
    backstory="You fix errors, trim waffle and keep the format exactly right.",
    llm=llm,
)

# --- The handoffs: what each step produces for the next ---
research = Task(
    description="Research {topic}. Pick 3 ideas a beginner can use this week.",
    expected_output="3 ideas, each with: a title, a 2-sentence explanation, and one tiny example.",
    agent=researcher,
)
write = Task(
    description="Write this week's newsletter about {topic} using the research notes.",
    expected_output=(
        "Markdown: a # title, a 1-line intro, one ## section per idea, "
        "and a closing 'Try this week' line."
    ),
    agent=writer,
    context=[research],  # gets the researcher's notes
)
edit = Task(
    description="Edit the newsletter: fix mistakes, keep it under 300 words, keep the Markdown format.",
    expected_output="The final newsletter in raw Markdown (no ``` fences).",
    agent=editor,
    context=[write],  # gets the writer's draft
    output_file=str(output_file),  # CrewAI saves the final answer here
)

crew = Crew(agents=[researcher, writer, editor], tasks=[research, write, edit], process=Process.sequential)
result = crew.kickoff(inputs={"topic": topic})

print("\n===== WHAT EACH STEP HANDED ON =====")
for task_output in result.tasks_output:
    print(f"\n--- {task_output.agent} ({len(task_output.raw.split())} words) ---")
    print(task_output.raw[:400] + ("..." if len(task_output.raw) > 400 else ""))

print(f"\n===== SAVED: {output_file} =====")

# ---------------------------------------------------------------
# Takeaways
#   - Design the pipeline first: who does what, what passes between them.
#   - expected_output is the "contract" for each handoff.
#   - result.tasks_output lets you inspect every step, not just the end.

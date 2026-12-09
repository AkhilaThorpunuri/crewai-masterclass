"""
3.1 CrewAI: What Is It?
Module 3 · CrewAI Basics | Read first: 04-crewai-basics/basic/md/3_1_what_is_crewai.md

What you'll learn:
  The smallest possible CrewAI program: 1 agent, 1 task, 1 crew.
  Every line is explained. This is the "hello world" of CrewAI.

Run (from the repo root):
  .venv\\Scripts\\python 04-crewai-basics\\basic\\code\\3_1_what_is_crewai.py "black holes"
"""

# --- Standard library imports ---
import os
import re
import sys
from pathlib import Path

# CrewAI sends anonymous usage data by default. Switch it off BEFORE importing crewai.
import logging
import warnings
warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
# CrewAI prints emoji; make the Windows console accept them.
sys.stdout.reconfigure(encoding="utf-8")

# The 4 building blocks of almost every CrewAI program.
from crewai import LLM, Agent, Crew, Task

# --- The brain: auto-detect any real API key in settings.config (or fall back to local Ollama) ---
SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"  # 2 folders up from this file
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

# --- The worker: an Agent is described in plain English ---
teacher = Agent(
    role="Friendly Teacher",  # job title
    goal="Explain {topic} so a 12-year-old understands it",  # {topic} is filled in at kickoff
    backstory="You have taught science for 20 years and love everyday examples.",  # personality
    llm=llm,  # the brain it thinks with
)

# --- The job: a Task says WHAT to do and what "done" looks like ---
explain = Task(
    description="Explain {topic} in simple words.",
    expected_output="3 short paragraphs and one everyday analogy. No jargon.",
    agent=teacher,  # who is responsible
)

# --- The team: a Crew groups agents and tasks ---
crew = Crew(agents=[teacher], tasks=[explain])

# --- Go: kickoff() runs the work and returns a result object ---
topic = sys.argv[1] if len(sys.argv) > 1 else "black holes"
result = crew.kickoff(inputs={"topic": topic})

print("\n===== RESULT =====\n")
print(result.raw)  # .raw is the final answer as plain text

# ---------------------------------------------------------------
# Takeaways
#   - CrewAI = a Python framework for teams of AI agents.
#   - You DESCRIBE agents and tasks in plain English; CrewAI runs them.
#   - Every program in this course is a variation of these ~10 lines.

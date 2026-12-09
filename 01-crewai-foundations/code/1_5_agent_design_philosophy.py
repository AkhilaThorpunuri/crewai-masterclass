"""
3.2 CrewAI Philosophy
Module 3 · CrewAI Basics | Read first: 04-crewai-basics/basic/md/3_2_crewai_philosophy.md

What you'll learn:
  CrewAI's big idea: model your AI team like a real company.
  Clear roles + clear tasks + clear handoffs = better results.
  Same task, two agents:  a vague "Assistant"  vs  a sharp specialist.

Run (from the repo root):
  .venv\\Scripts\\python 04-crewai-basics\\basic\\code\\3_2_crewai_philosophy.py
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
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
sys.stdout.reconfigure(encoding="utf-8")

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

JOB = "Write the error message shown when a customer's card payment fails."

# A) Vague agent + vague task: the LLM has to guess everything.
vague_agent = Agent(role="Assistant", goal="Help", backstory="You help.", llm=llm)
vague_task = Task(description=JOB, expected_output="An error message.", agent=vague_agent)

# B) Sharp agent + sharp task: a real job title, a measurable goal,
#    a backstory that sets tone and rules, and a precise "done".
sharp_agent = Agent(
    role="Senior UX Writer for a payments app",
    goal="Write error messages that calm users and tell them exactly what to do next",
    backstory=(
        "You've written UI copy for banks for 10 years. You never blame the user, "
        "never use technical codes, and always give one clear next step."
    ),
    llm=llm,
)
sharp_task = Task(
    description=JOB,
    expected_output="A title (max 6 words) and a body (max 25 words) with one clear next step. No error codes.",
    agent=sharp_agent,
)

print("===== A) VAGUE: role='Assistant', goal='Help' =====\n")
print(Crew(agents=[vague_agent], tasks=[vague_task]).kickoff().raw.strip())

print("\n===== B) SHARP: a real role, goal, backstory and 'done' =====\n")
print(Crew(agents=[sharp_agent], tasks=[sharp_task]).kickoff().raw.strip())

# ---------------------------------------------------------------
# Takeaways
#   - Role-playing is the core of CrewAI: treat agents like hires.
#   - Specific role + goal + backstory -> consistent tone and quality.
#   - expected_output is your acceptance test: make it measurable.

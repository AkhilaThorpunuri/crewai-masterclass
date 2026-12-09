"""
9.4 Pattern: Human in the Loop (HITL)
Module 9 · Simple Patterns | Read first: 10-simple-patterns/basic/md/9_4_human_in_the_loop.md

PROBLEM:  An AI writes an email to a customer. You don't want it sent
          until a PERSON has read it and is happy with it.
SOLUTION: human_input=True on the task. The agent writes a draft, then
          STOPS and asks you in the terminal:
            - type feedback (e.g. "shorter, mention free delivery") -> it rewrites
            - press Enter with nothing typed                        -> approved
          Only then does the script "send" it.

Run (from the repo root), then answer in the terminal:
  .venv\\Scripts\\python 10-simple-patterns\\basic\\code\\9_4_human_in_the_loop.py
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

writer = Agent(
    role="Customer Email Writer",
    goal="Write friendly emails that customers enjoy reading",
    backstory="You write warm, clear emails and happily take feedback.",
    llm=llm,
    verbose=True,  # needed so you can SEE each draft before you give feedback
)

email = Task(
    description="Write an email telling customer Maria that her order #4521 has been delayed by 2 days.",
    expected_output="A short email: subject line, greeting, 2-3 sentences, sign-off from 'The Shop Team'.",
    agent=writer,
    human_input=True,  # <- the agent pauses here and asks YOU before finishing
)

print("👀 The agent will show you a draft and ask for feedback.")
print("   Type changes and press Enter to get a new draft, or just press Enter to approve.\n")

result = Crew(agents=[writer], tasks=[email]).kickoff()

print("\n✅ APPROVED BY A HUMAN. Sending...\n")
print(result.raw.strip())
print("\n📧 Sent! (in a real app, this is where you'd call your email service)")

# ---------------------------------------------------------------
# Takeaways
#   - human_input=True = "show me before you finish".
#   - Use it for anything risky: emails to customers, payments, deleting data.
#   - The agent uses your feedback to improve the draft, so be specific.

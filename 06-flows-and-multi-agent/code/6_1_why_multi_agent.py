"""
2.1 Why Multi-Agent Systems?
Module 2 · Thinking in Multi-Agent Systems | Read first: 02-multi-agent-thinking/basic/md/2_1_why_multi_agent.md

What you'll learn:
  The same brief done two ways:
    A) ONE generalist agent does research + writing + review in one go
    B) THREE specialists, each doing one step and passing work along
  Then compare the outputs, the LLM calls, tokens and time.

Run (from the repo root):
  .venv\\Scripts\\python 02-multi-agent-thinking\\basic\\code\\2_1_why_multi_agent.py "remote work"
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

from crewai import LLM, Agent, Crew, Task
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

# Count LLM calls and tokens with CrewAI's events
stats = {"calls": 0, "tokens": 0}


@crewai_event_bus.on(LLMCallCompletedEvent)
def count(source, event):
    stats["calls"] += 1
    stats["tokens"] += (event.usage or {}).get("total_tokens", 0)


def measure(crew: Crew, topic: str) -> tuple[str, dict]:
    stats.update(calls=0, tokens=0)
    start = time.perf_counter()
    text = crew.kickoff(inputs={"topic": topic}).raw
    crewai_event_bus.flush()  # wait for CrewAI's events to be delivered
    return text, {**stats, "seconds": time.perf_counter() - start}


topic = sys.argv[1] if len(sys.argv) > 1 else "remote work"

# ---------------------------------------------------------------
# A) One generalist doing everything in one task
# ---------------------------------------------------------------
generalist = Agent(role="Content Generalist", goal="Produce great content", backstory="You do everything yourself.", llm=llm)
do_everything = Task(
    description="Research {topic}, write a 120-word post for beginners about it, then review and improve it.",
    expected_output="The final 120-word post only.",
    agent=generalist,
)
text_a, stats_a = measure(Crew(agents=[generalist], tasks=[do_everything]), topic)

# ---------------------------------------------------------------
# B) Three specialists, one step each, passing work via context
# ---------------------------------------------------------------
researcher = Agent(role="Researcher", goal="List accurate key facts about {topic}", backstory="Facts only, no fluff.", llm=llm)
writer = Agent(role="Writer", goal="Turn facts into a clear post for beginners", backstory="You write simply.", llm=llm)
reviewer = Agent(role="Reviewer", goal="Fix unclear or wrong sentences", backstory="A strict, kind editor.", llm=llm)

research = Task(description="List 5 key facts about {topic}.", expected_output="5 bullet facts.", agent=researcher)
write = Task(description="Write a 120-word post about {topic} from the facts.", expected_output="A 120-word post.", agent=writer, context=[research])
review = Task(description="Review and improve the post.", expected_output="The final 120-word post only.", agent=reviewer, context=[write])
text_b, stats_b = measure(Crew(agents=[researcher, writer, reviewer], tasks=[research, write, review]), topic)

# ---------------------------------------------------------------
# Compare
# ---------------------------------------------------------------
print("\n===== A) ONE GENERALIST =====\n")
print(text_a)
print("\n===== B) THREE SPECIALISTS =====\n")
print(text_b)

print("\n===== COMPARISON =====\n")
print(f"{'':<18} {'LLM calls':>9} {'Tokens':>8} {'Seconds':>8}")
print(f"{'A) Generalist':<18} {stats_a['calls']:>9} {stats_a['tokens']:>8,} {stats_a['seconds']:>8.1f}")
print(f"{'B) Specialists':<18} {stats_b['calls']:>9} {stats_b['tokens']:>8,} {stats_b['seconds']:>8.1f}")

# ---------------------------------------------------------------
# Takeaways
#   - Specialists cost more calls and tokens...
#   - ...but each step is focused, visible and easy to fix on its own.
#   - If B isn't clearly better for your job, you may not need a crew (see 2.3).

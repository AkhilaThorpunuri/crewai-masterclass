"""
2.3 Design Question: Agent Overkill
Module 2 · Thinking in Multi-Agent Systems | Read first: 02-multi-agent-thinking/basic/md/2_3_agent_overkill.md

What you'll learn:
  Not every problem needs agents. One simple job, solved three ways:
    1) plain Python        2) one LLM call        3) a CrewAI agent
  and compare time, tokens and correctness.

Run (from the repo root):
  .venv\\Scripts\\python 02-multi-agent-thinking\\basic\\code\\2_3_agent_overkill.py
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
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
sys.stdout.reconfigure(encoding="utf-8")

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

tokens = {"total": 0}


@crewai_event_bus.on(LLMCallCompletedEvent)
def count(source, event):
    tokens["total"] += (event.usage or {}).get("total_tokens", 0)


# The job: convert Celsius to Fahrenheit and label each reading.
READINGS_C = [12, 25, 31, 8, 19]
JOB = f"Convert these Celsius readings to Fahrenheit (1 decimal) and label each: below 15C = cold, 15-25C = mild, above 25C = hot. Readings: {READINGS_C}. Answer as lines like '12C = 53.6F cold'."
results = []


def timed(name: str, fn) -> None:
    tokens["total"] = 0
    start = time.perf_counter()
    answer = fn()
    crewai_event_bus.flush()  # wait for CrewAI's events to be delivered
    results.append((name, time.perf_counter() - start, tokens["total"], answer))


# 1) Plain Python: fixed rules, so code is perfect for this.
def plain_python() -> str:
    def label(c):
        return "cold" if c < 15 else "mild" if c <= 25 else "hot"

    return "\n".join(f"{c}C = {c * 9 / 5 + 32:.1f}F {label(c)}" for c in READINGS_C)


# 2) One LLM call: fine for fuzzy text jobs, unnecessary here.
def one_llm_call() -> str:
    return llm.call(JOB)


# 3) A full agent + crew: maximum machinery for a tiny fixed job.
def crew_agent() -> str:
    agent = Agent(role="Weather Assistant", goal="Convert and label temperatures", backstory="Precise.", llm=llm)
    task = Task(description=JOB, expected_output="One line per reading.", agent=agent)
    return Crew(agents=[agent], tasks=[task]).kickoff().raw


timed("1) Plain Python", plain_python)
timed("2) One LLM call", one_llm_call)
timed("3) CrewAI agent", crew_agent)

truth = plain_python()
print("\n===== RESULTS =====")
for name, seconds, used, answer in results:
    correct = all(line.split(" = ")[1].split()[0] in answer for line in truth.splitlines())
    print(f"\n--- {name} ---\n{answer.strip()}")
    print(f"[time {seconds:.3f}s | tokens {used:,} | numbers correct: {'✅' if correct else '❌'}]")

print("\n===== VERDICT =====\n")
print(f"{'Approach':<18} {'Seconds':>8} {'Tokens':>7}")
for name, seconds, used, _ in results:
    print(f"{name:<18} {seconds:>8.3f} {used:>7,}")

# ---------------------------------------------------------------
# Takeaways
#   - Fixed rules + exact answers -> plain code wins (free, instant, always right).
#   - Fuzzy language job, one step -> a single LLM call.
#   - Decisions, tools, several steps -> that's when an agent or crew earns its cost.

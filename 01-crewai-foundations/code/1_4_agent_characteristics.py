"""
1.3 Characteristics of Agents
Module 1 · Agent Fundamentals | Read first: 01-agent-fundamentals/basic/md/1_3_characteristics_of_agents.md

What you'll learn:
  Agents are autonomous, goal-directed, use tools, and work in a LOOP
  (think -> act -> observe). We run the same job twice:
    A) max_iter=6  -> the agent can loop as much as it needs
    B) max_iter=2  -> the loop is cut short
  and count the LLM calls and tool calls each time.

Run (from the repo root):
  .venv\\Scripts\\python 01-agent-fundamentals\\basic\\code\\1_3_characteristics_of_agents.py
"""

import io
import logging
import os
import re
import sys
import warnings
from pathlib import Path

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

from crewai import LLM, Agent, Crew, Task
from crewai.events import LLMCallCompletedEvent, ToolUsageFinishedEvent, crewai_event_bus
from crewai.tools import tool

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

# A fake "database". The agent can only see it through the tool.
POPULATION = {"tokyo": 37_400_000, "delhi": 32_900_000, "shanghai": 29_200_000}


@tool("City population")
def city_population(city: str) -> str:
    """Look up the population of ONE city."""
    value = POPULATION.get(city.lower().strip())
    return f"{city}: {value:,}" if value else f"{city}: unknown"


# Count what the agent does, using CrewAI's events.
counts = {"llm": 0, "tools": []}


@crewai_event_bus.on(LLMCallCompletedEvent)
def on_llm(source, event):
    counts["llm"] += 1


@crewai_event_bus.on(ToolUsageFinishedEvent)
def on_tool(source, event):
    if isinstance(event.tool_args, dict):
        args_text = ", ".join(f"{k}={v}" for k, v in event.tool_args.items())
    else:
        args_text = str(event.tool_args)
    counts["tools"].append(f"{event.tool_name} ({args_text})")


def run(max_iter: int) -> None:
    counts["llm"], counts["tools"] = 0, []
    analyst = Agent(
        role="Data Analyst",
        goal="Answer with exact figures from the tool",
        backstory="You look up every number. You never guess.",
        tools=[city_population],
        llm=llm,
        max_iter=max_iter,  # the loop limit
    )
    task = Task(
        description="Look up the populations of Tokyo, Delhi and Shanghai one by one, then give the total.",
        expected_output="Plain text only (no JSON, no markdown): each city's population and the total.",
        agent=analyst,
    )
    try:
        answer = Crew(agents=[analyst], tasks=[task]).kickoff().raw.strip()[:300]
    except Exception as e:  # noqa: BLE001 - a cut-short agent may fail to produce any answer
        answer = f"No usable answer ({type(e).__name__}): the loop limit stopped it mid-job"
    crewai_event_bus.flush()  # wait for CrewAI's events to be delivered
    tools_summary = ", ".join(counts["tools"]) if counts["tools"] else "none"
    print(f"\n----- max_iter={max_iter} -----")
    print(f"LLM calls : {counts['llm']}")
    print(f"Tool calls: {len(counts['tools'])} ({tools_summary})")
    print(f"Answer    : {answer}")


run(max_iter=6)
run(max_iter=2)
print(f"\nTrue total: {sum(POPULATION.values()):,}")

# ---------------------------------------------------------------
# Takeaways
#   - Autonomous: you never said "call the tool 3 times". It decided.
#   - Goal-directed: it keeps looping until the goal is met...
#   - ...or until a limit (max_iter, max_execution_time) stops it.
#     With max_iter=2 it must stop early: missing data, or no answer at all.

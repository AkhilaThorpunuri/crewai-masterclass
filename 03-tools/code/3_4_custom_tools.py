"""
5.4 Building Custom Tools
Module 5 · Tools | Read first: 06-tools/basic/md/5_4_custom_tools.md

What you'll learn:
  Two ways to build your own tools, plus the things that make them robust:
    1) @tool decorator       quick: a function + a docstring
    2) BaseTool subclass     full control: a Pydantic args_schema validates inputs
    3) Errors                raise an exception -> the agent is told and can react
    4) Caching               same tool + same input = cached result, no re-run

Run (from the repo root):
  .venv\\Scripts\\python 06-tools\\basic\\code\\5_4_custom_tools.py
"""

import os
import re
import sys
from pathlib import Path
from typing import Literal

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
from crewai.events import ToolUsageErrorEvent, ToolUsageFinishedEvent, crewai_event_bus
from crewai.tools import BaseTool, tool
from pydantic import BaseModel, Field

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


# ---------------------------------------------------------------
# 1) The quick way: @tool. Name in quotes, docstring = description,
#    type hints = the inputs the LLM must provide.
# ---------------------------------------------------------------
@tool("Km to miles")
def km_to_miles(km: float) -> str:
    """Convert kilometres to miles."""
    return f"{km} km = {km * 0.621371:.2f} miles"


# ---------------------------------------------------------------
# 2) The full way: BaseTool + a Pydantic schema for the inputs.
#    The schema documents AND validates every argument.
# ---------------------------------------------------------------
RATES_TO_USD = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "INR": 0.012}
real_runs = []  # proves caching: only real executions are added here


class CurrencyInput(BaseModel):
    amount: float = Field(description="The amount of money to convert")
    from_currency: Literal["USD", "EUR", "GBP", "INR"] = Field(description="Currency code to convert from")
    to_currency: Literal["USD", "EUR", "GBP", "INR"] = Field(description="Currency code to convert to")


class CurrencyConverter(BaseTool):
    name: str = "Currency converter"
    description: str = "Convert an amount between USD, EUR, GBP and INR using today's fixed demo rates."
    args_schema: type[BaseModel] = CurrencyInput

    def _run(self, amount: float, from_currency: str, to_currency: str) -> str:
        real_runs.append((amount, from_currency, to_currency))
        # 3) Errors: raise with a helpful message. CrewAI hands it to the agent.
        if amount <= 0:
            raise ValueError("Amount must be greater than zero. Ask the user for a positive amount.")
        converted = amount * RATES_TO_USD[from_currency] / RATES_TO_USD[to_currency]
        return f"{amount:.2f} {from_currency} = {converted:.2f} {to_currency}"


# Log every tool call: finished ones and failed ones
log = []


@crewai_event_bus.on(ToolUsageFinishedEvent)
def log_tool(source, event):
    log.append((event.tool_name, event.tool_args, "ok"))


@crewai_event_bus.on(ToolUsageErrorEvent)
def log_error(source, event):
    log.append((event.tool_name, event.tool_args, f"ERROR: {str(event.error)[:45]}"))


assistant = Agent(
    role="Travel Money Assistant",
    goal="Answer distance and money questions exactly, always with tools",
    backstory="You never convert anything in your head.",
    tools=[km_to_miles, CurrencyConverter()],
    llm=llm,
    cache=True,  # 4) Caching: identical tool calls reuse the first result (on by default)
)

task = Task(
    description=(
        "Do these in order, one tool call each: "
        "a) convert 42 km to miles; "
        "b) convert 250 USD to EUR; "
        "c) convert 250 USD to EUR again to double-check; "
        "d) convert -20 GBP to INR."
    ),
    expected_output="One line per item a-d with the result, or why it couldn't be done.",
    agent=assistant,
)

result = Crew(agents=[assistant], tasks=[task]).kickoff()

crewai_event_bus.flush()  # wait for CrewAI's events to be delivered

print("\n===== RESULT =====\n")
print(result.raw)

print("\n===== TOOL LOG =====\n")
for name, args, status in log:
    print(f"  {name:<20} {str(args):<62} {status}")
asked = sum(1 for name, _, _ in log if "currency" in name)
print(f"\nCurrency converter: asked {asked}x, really executed {len(real_runs)}x -> {asked - len(real_runs)} answered from cache")
print(f"Real executions: {real_runs}")

# ---------------------------------------------------------------
# Takeaways
#   - @tool for quick tools; BaseTool + args_schema when inputs need rules.
#   - Literal[...] in the schema limits the LLM to valid choices.
#   - Raise clear errors: the agent reads them and adapts.
#   - Caching saves time and money on repeated identical calls.

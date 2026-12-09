"""
1.2 Components of Agents
Module 1 · Agent Fundamentals | Read first: 01-agent-fundamentals/basic/md/1_2_components_of_agents.md

What you'll learn:
  An agent = LLM (brain) + role/goal/backstory (identity) + tools (hands)
             + settings (limits).
  We build one agent, run it, and PEEK at the hidden prompt CrewAI builds
  from those parts, so you can see where each component ends up.

Run (from the repo root):
  .venv\\Scripts\\python 01-agent-fundamentals\\basic\\code\\1_2_components_of_agents.py
"""

import os
import re
import sys
import textwrap
from pathlib import Path

import logging
import warnings
warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
sys.stdout.reconfigure(encoding="utf-8")

from crewai import LLM, Agent, Crew, Task
from crewai.events import LLMCallStartedEvent, crewai_event_bus
from crewai.tools import tool

# --- Component 1: the LLM (brain) ---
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


# --- Component 2: a tool (hands) ---
@tool("Recipe finder")
def find_recipe(ingredient: str) -> str:
    """Find a simple recipe that uses the given main ingredient."""
    recipes = {"egg": "Omelette: whisk 2 eggs, cook 2 min each side.", "rice": "Fried rice: fry cold rice with veg and soy."}
    return recipes.get(ingredient.lower().strip(), "No recipe found. Suggest something simple.")


# --- Components 3-5: identity (role, goal, backstory) + 6: settings ---
chef = Agent(
    role="Home Chef",  # 3. WHO it is
    goal="Suggest a quick dinner using what the user has",  # 4. WHAT it wants
    backstory="You cook fast weeknight meals and keep instructions short.",  # 5. HOW it behaves
    tools=[find_recipe],
    llm=llm,
    max_iter=3,  # 6. settings: at most 3 think->act loops
    allow_delegation=False,  #    no teammates to ask
)

# --- Capture the prompt CrewAI actually sends to the LLM (first call only) ---
captured = []


@crewai_event_bus.on(LLMCallStartedEvent)
def capture_prompt(source, event):
    if not captured and isinstance(event.messages, list):
        captured.extend(event.messages)


task = Task(description="I have eggs. What can I cook in 10 minutes?", expected_output="One dish and 3 short steps.", agent=chef)
result = Crew(agents=[chef], tasks=[task]).kickoff()
crewai_event_bus.flush()  # wait for CrewAI's events to be delivered

print("\n===== RESULT =====\n")
print(result.raw)

print("\n===== THE HIDDEN PROMPT (first LLM call) =====")
for message in captured:
    print(f"\n--- role: {message['role']} ---")
    print(textwrap.shorten(str(message["content"]), width=700, placeholder=" [...]"))

print("\n===== WHERE EACH COMPONENT WENT =====\n")
system_text = " ".join(str(m["content"]) for m in captured)
for label, value in [("role", chef.role), ("goal", chef.goal), ("backstory", chef.backstory[:30])]:
    print(f"  {label:<10} found in prompt: {'✅' if value in system_text else '❌'}  ({value!r})")
print(f"  {'tool':<10} sent as a tool definition: {find_recipe.name!r}")

# ---------------------------------------------------------------
# Takeaways
#   - role/goal/backstory are not magic: they become text in the prompt.
#   - Tools are described to the LLM so it can choose to call them.
#   - Better descriptions = better behaviour. That's "prompting" an agent.

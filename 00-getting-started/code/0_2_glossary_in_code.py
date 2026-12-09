"""
0.2 Words You Need to Know
Module 0 · Getting Started | Read first: 00-getting-started/md/0_2_words_you_need_to_know.md

What you'll learn:
  Every glossary word (LLM, Agent, Tool, Task, Crew, Process, Kickoff, Result)
  pointed out in one tiny, working program. Look for the [WORD] tags.

Run (from the repo root):
  .venv\\Scripts\\python 00-getting-started\\code\\0_2_glossary_in_code.py
"""

import io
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
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import tool

# [LLM] the "brain". Every agent thinks with one.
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


# [TOOL] something the agent can USE, not just think about.
@tool("Word counter")
def count_words(text: str) -> str:
    """Count the words in a piece of text."""
    return f"{len(text.split())} words"


# [AGENT] a worker with a role, a goal and a backstory.
poet = Agent(
    role="Haiku Poet",
    goal="Write a haiku about {subject} and verify its length",
    backstory="You write calm, simple haiku and always double-check your work.",
    tools=[count_words],
    llm=llm,
)

# [TASK] one piece of work, with a clear definition of "done".
write_haiku = Task(
    description="Write one haiku about {subject}. Use the word counter tool to check it.",
    expected_output="The haiku (3 lines), then its word count on a 4th line.",
    agent=poet,
)

# [CREW] the team: agents + tasks.   [PROCESS] the order they work in.
crew = Crew(agents=[poet], tasks=[write_haiku], process=Process.sequential)

# [KICKOFF] start the work. {subject} is filled in from inputs.
result = crew.kickoff(inputs={"subject": "morning coffee"})

# [RESULT] what comes back.
print("\n===== RESULT =====\n")
print(result.raw)

print("\n===== GLOSSARY MAP: what each word was in this program =====\n")
glossary = {
    "LLM": llm.model,
    "Agent": poet.role,
    "Tool": count_words.name,
    "Task": write_haiku.description[:50] + "...",
    "Crew": f"{len(crew.agents)} agent, {len(crew.tasks)} task",
    "Process": crew.process.value,
    "Kickoff": "crew.kickoff(inputs={'subject': 'morning coffee'})",
    "Result": f"result.raw ({len(result.raw)} characters)",
}
for word, value in glossary.items():
    print(f"  {word:<8} -> {value}")

# ---------------------------------------------------------------
# Takeaways
#   - Every CrewAI program uses the same handful of words.
#   - LLM thinks, Tool acts, Agent = LLM + identity + tools,
#     Task = the job, Crew = the team, Kickoff = "go".

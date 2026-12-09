"""
5.1 Types of Tools
Module 5 · Tools | Read first: 06-tools/basic/md/5_1_types_of_tools.md

What you'll learn:
  The 3 families of tools, all on ONE agent:
    📦 out-of-the-box  FileReadTool          (from the crewai-tools package)
    🔌 third-party     Wikipedia             (a LangChain tool, wrapped)
    🧑‍💻 custom          Word counter          (your own @tool function)
  And the difference between AGENT-level tools (always available)
  and TASK-level tools (only for that task, overriding the agent's).

Run (from the repo root):
  .venv\\Scripts\\python 06-tools\\basic\\code\\5_1_types_of_tools.py
"""

import os
import re
import sys
import warnings
from pathlib import Path

import logging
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
warnings.filterwarnings("ignore", category=DeprecationWarning)

from crewai import LLM, Agent, Crew, Task
from crewai.events import ToolUsageFinishedEvent, crewai_event_bus
from crewai.tools import tool
from crewai_tools import FileReadTool
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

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

# A small file for the out-of-the-box tool to read
notes = Path(__file__).parent / "output" / "notes.txt"
notes.parent.mkdir(exist_ok=True)
notes.write_text("Meeting notes: we decided to build our next prototype with the Rust programming language.\n", encoding="utf-8")

# 📦 Family 1: out-of-the-box. Import, configure, done.
file_reader = FileReadTool(file_path=str(notes))

# 🔌 Family 2: third-party. LangChain tools are not CrewAI tools,
#    so we wrap one inside a small @tool function.
wikipedia = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=600))


@tool("Wikipedia")
def wikipedia_search(query: str) -> str:
    """Look up a topic on Wikipedia and return a short summary."""
    return wikipedia.run(query)


# 🧑‍💻 Family 3: custom. Any Python function you like.
@tool("Word counter")
def count_words(text: str) -> str:
    """Count the words in a piece of text."""
    return f"{len(text.split())} words"


# Log which tool was used, by which agent
used = []


def simple(name: str) -> str:
    """Events report a tidied tool name ('read_a_files_content'), so compare letters only."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


@crewai_event_bus.on(ToolUsageFinishedEvent)
def log_tool(source, event):
    used.append(simple(event.tool_name))


researcher = Agent(
    role="Researcher",
    goal="Combine company notes with public facts",
    backstory="You always read the notes first, then check facts.",
    tools=[file_reader, wikipedia_search],  # AGENT-level: available for every task
    llm=llm,
)

summarise = Task(
    description="Read the meeting notes, find which programming language was chosen, look it up on Wikipedia, and summarise both in 3 sentences.",
    expected_output="3 sentences: the decision, and 2 facts about the language.",
    agent=researcher,
)
measure = Task(
    description="Count the words of your 3-sentence summary with the word counter.",
    expected_output="The word count.",
    agent=researcher,
    context=[summarise],
    tools=[count_words],  # TASK-level: replaces the agent's tools for this task only
)

result = Crew(agents=[researcher], tasks=[summarise, measure]).kickoff()

crewai_event_bus.flush()  # wait for CrewAI's events to be delivered

print("\n===== SUMMARY =====\n" + result.tasks_output[0].raw.strip())
print("\n===== WORD COUNT =====\n" + result.raw.strip())

print("\n===== TOOL FAMILIES =====\n")
family = {file_reader.name: "📦 out-of-the-box", wikipedia_search.name: "🔌 third-party", count_words.name: "🧑‍💻 custom"}
for name, kind in family.items():
    print(f"  {kind:<20} {name:<28} used {used.count(simple(name))}x")

# ---------------------------------------------------------------
# Takeaways
#   - Out-of-the-box: fastest to use. Third-party: huge ecosystem, may need
#     a wrapper. Custom: anything Python can do.
#   - Agent-level tools = the agent's toolbox. Task-level tools = a special
#     toolbox for one task (it REPLACES the agent's tools for that task).

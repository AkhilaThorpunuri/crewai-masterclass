"""
5.2 Out-of-the-box Tools
Module 5 · Tools | Read first: 06-tools/basic/md/5_2_out_of_the_box_tools.md

What you'll learn:
  Using ready-made tools from the `crewai-tools` package, no code needed:
    DirectoryReadTool  -> list files in a folder
    FileReadTool       -> read a file
    FileWriterTool     -> write a file
  The agent finds 3 meeting-note files, reads them, and writes a summary.

Setup:  pip install crewai-tools
Run (from the repo root):
  .venv\\Scripts\\python 06-tools\\basic\\code\\5_2_out_of_the_box_tools.py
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
from crewai.events import ToolUsageFinishedEvent, crewai_event_bus
from crewai_tools import DirectoryReadTool, FileReadTool, FileWriterTool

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

# --- Create 3 small note files for the agent to work on ---
notes_dir = Path(__file__).parent / "output" / "meeting_notes"
notes_dir.mkdir(parents=True, exist_ok=True)
(notes_dir / "monday.txt").write_text("Monday: agreed to launch the mobile app on 1 March. Ana owns testing.", encoding="utf-8")
(notes_dir / "wednesday.txt").write_text("Wednesday: testing found 3 login bugs. Launch is at risk.", encoding="utf-8")
(notes_dir / "friday.txt").write_text("Friday: login bugs fixed. Launch stays on 1 March. Raj writes release notes.", encoding="utf-8")
summary_file = notes_dir.parent / "weekly_summary.md"

# --- Out-of-the-box tools: just create them ---
list_files = DirectoryReadTool(directory=str(notes_dir))  # locked to this folder
read_file = FileReadTool()  # reads any path the agent gives it
write_file = FileWriterTool()  # writes filename + content (+ optional directory)

# Log every tool call
calls = []


@crewai_event_bus.on(ToolUsageFinishedEvent)
def log_tool(source, event):
    calls.append(f"{event.tool_name}: {str(event.tool_args)[:70]}")


secretary = Agent(
    role="Team Secretary",
    goal="Turn a week of meeting notes into a short summary file",
    backstory="You read every note before writing anything.",
    tools=[list_files, read_file, write_file],
    llm=llm,
)

task = Task(
    description=(
        "1) List the files in the meeting notes folder. 2) Read every file. "
        f"3) Write a Markdown summary with sections 'Decisions', 'Risks' and 'Owners' "
        f"using the file writer: filename 'weekly_summary.md', directory '{summary_file.parent.as_posix()}', overwrite true."
    ),
    expected_output="Confirmation that weekly_summary.md was written, plus the summary text.",
    agent=secretary,
)

result = Crew(agents=[secretary], tasks=[task]).kickoff()

crewai_event_bus.flush()  # wait for CrewAI's events to be delivered

print("\n===== TOOL CALLS (in order) =====\n")
for i, call in enumerate(calls, 1):
    print(f"  {i}. {call}")

print(f"\n===== {summary_file.name} =====\n")
print(summary_file.read_text(encoding="utf-8") if summary_file.exists() else "(file was not written)")

# ---------------------------------------------------------------
# Takeaways
#   - crewai-tools has dozens of tools: files, web scraping, search, PDFs, databases.
#   - Configure a tool when you create it (e.g. lock DirectoryReadTool to one folder).
#   - Tools with side effects (writing files!) deserve a narrow scope.

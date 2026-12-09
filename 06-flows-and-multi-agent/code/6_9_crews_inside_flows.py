"""
8.3 Crews inside Flows
Module 8 · Flows | Read first: 09-flows/basic/md/8_3_crews_inside_flows.md

What you'll learn:
  The newsletter from 2.2, rebuilt as a Flow with a QUALITY GATE:
      research (crew) -> write (crew) -> quality gate (code)
                            ^                 |
                            └─── "revise" ────┘   (with feedback, max 3 tries)
                                              |
                                          "publish" -> save file
  Crews do the creative work; plain code enforces the rules and the loop.

Run (from the repo root):
  .venv\\Scripts\\python 09-flows\\basic\\code\\8_3_crews_inside_flows.py "Python tips"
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
from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel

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

MAX_WORDS = 90  # the editor's limit. The writer's brief doesn't mention it, like real life
MAX_ATTEMPTS = 3


# --- Two small crews, each built by a function ---
def research_crew() -> Crew:
    researcher = Agent(role="Researcher", goal="Find 3 useful ideas about {topic}", backstory="Practical and accurate.", llm=llm)
    task = Task(description="Find 3 ideas about {topic} a beginner can use this week.", expected_output="3 bullets with one example each.", agent=researcher)
    return Crew(agents=[researcher], tasks=[task])


def writing_crew() -> Crew:
    writer = Agent(role="Newsletter Writer", goal="Write tight, friendly newsletters", backstory="Every word earns its place.", llm=llm)
    task = Task(
        description=(
            "Write a newsletter about {topic} from these notes:\n{notes}\n\n"
            "Editor feedback from last attempt (may be empty): {feedback}"
        ),
        expected_output="Raw Markdown: a '# ' title, one short section per idea, and a final line starting 'Try this week:'.",
        agent=writer,
    )
    return Crew(agents=[writer], tasks=[task])


# --- Shared state for the whole flow ---
class NewsletterState(BaseModel):
    topic: str = ""
    notes: str = ""
    draft: str = ""
    feedback: str = ""
    attempts: int = 0


class NewsletterFlow(Flow[NewsletterState]):
    @start()
    def research(self):
        self.state.notes = research_crew().kickoff(inputs={"topic": self.state.topic}).raw
        print(f"[research] {len(self.state.notes.split())} words of notes")

    # Runs after research, AND again every time the gate says "revise"
    @listen(or_(research, "revise"))
    def write(self):
        self.state.attempts += 1
        inputs = {"topic": self.state.topic, "notes": self.state.notes, "feedback": self.state.feedback}
        self.state.draft = writing_crew().kickoff(inputs=inputs).raw.strip()
        print(f"[write]    attempt {self.state.attempts}: {len(self.state.draft.split())} words")

    # The quality gate: plain code, no LLM. Returns the next label.
    @router(write)
    def quality_gate(self):
        draft = self.state.draft
        problems = []
        if len(draft.split()) > MAX_WORDS:
            problems.append(f"cut it to under {MAX_WORDS} words (now {len(draft.split())})")
        if not draft.startswith("# "):
            problems.append("start with a '# ' title")
        if "Try this week:" not in draft:
            problems.append("end with a line starting 'Try this week:'")

        if problems and self.state.attempts < MAX_ATTEMPTS:
            self.state.feedback = "; ".join(problems)
            print(f"[gate]     ❌ revise: {self.state.feedback}")
            return "revise"
        print(f"[gate]     {'✅ passed' if not problems else '⚠️ publishing anyway (max attempts)'}")
        return "publish"

    @listen("publish")
    def save_newsletter(self):  # a step can't have the same name as the label it listens to
        slug = re.sub(r"[^a-z0-9]+", "_", self.state.topic.lower()).strip("_")
        path = Path(__file__).parent / "output" / f"newsletter_{slug}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(self.state.draft + "\n", encoding="utf-8")
        print(f"[publish]  saved {path.name}")
        return self.state.draft


topic = sys.argv[1] if len(sys.argv) > 1 else "Python tips"
flow = NewsletterFlow()
newsletter = flow.kickoff(inputs={"topic": topic})

print("\n===== NEWSLETTER =====\n")
print(newsletter)
print(f"\nAttempts: {flow.state.attempts}")

# ---------------------------------------------------------------
# Takeaways
#   - A crew is just a step: crew.kickoff() inside a flow method.
#   - State carries data between crews (notes -> writer, feedback -> rewrite).
#   - A router that points back to an earlier label creates a loop. ALWAYS cap it.
#   - Code checks rules reliably; LLMs do the creative part.

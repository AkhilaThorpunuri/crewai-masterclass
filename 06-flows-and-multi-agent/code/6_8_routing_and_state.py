"""
8.2 Routing & State
Module 8 · Flows | Read first: 09-flows/basic/md/8_2_routing_and_state.md

What you'll learn:
  - Structured state: a Pydantic model instead of a loose dict
  - @router: look at the state, return a label, only that branch runs
  - or_(...): one step that runs after ANY of several branches
  Demo: a support-ticket triage flow (billing / tech / other).

Run (from the repo root):
  .venv\\Scripts\\python 09-flows\\basic\\code\\8_2_routing_and_state.py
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

from crewai import LLM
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


# 1) Structured state: typed fields with defaults. Typos become errors, not bugs.
class TicketState(BaseModel):
    ticket: str = ""
    category: str = ""
    reply: str = ""
    handled_by: str = ""


class TriageFlow(Flow[TicketState]):
    @start()
    def receive(self):
        print(f"\n🎫 {self.state.ticket}")

    # 2) The router returns a LABEL. Only listeners of that label run.
    @router(receive)
    def classify(self):
        label = llm.call(
            "Classify this support ticket. Reply with exactly one word: BILLING, TECH or OTHER.\n\n" + self.state.ticket
        ).strip().upper()
        self.state.category = next((c for c in ("BILLING", "TECH") if c in label), "OTHER").lower()
        return self.state.category

    @listen("billing")
    def billing_team(self):
        self.state.handled_by = "Billing team"
        self.state.reply = llm.call(f"As a polite billing agent, reply in 2 sentences to: {self.state.ticket}")

    @listen("tech")
    def tech_team(self):
        self.state.handled_by = "Tech support"
        self.state.reply = llm.call(f"As a patient tech support agent, give 2 troubleshooting steps for: {self.state.ticket}")

    @listen("other")
    def general_team(self):
        self.state.handled_by = "General inbox"
        self.state.reply = "Thanks for reaching out! A team member will reply within 24 hours."  # no LLM needed

    # 3) or_: runs after whichever branch actually ran.
    @listen(or_(billing_team, tech_team, general_team))
    def send_reply(self):
        self.state.reply = " ".join(str(self.state.reply).split())  # tidy: one line
        return self.state  # the flow's final result


TICKETS = [
    "I was charged twice for my subscription this month.",
    "The app crashes every time I upload a photo.",
    "Do you have a office in Lisbon? I'd love to visit.",
]

results = []
for ticket in TICKETS:
    state = TriageFlow().kickoff(inputs={"ticket": ticket})  # a fresh flow per ticket
    results.append(state)

# Print after the flows finish (CrewAI's live console display can hide prints made mid-flow)
print("\n===== TRIAGE =====")
for state in results:
    print(f"\n🎫 {state.ticket}")
    print(f"   router -> {state.category}")
    print(f"   {state.handled_by}: {state.reply[:160]}...")

print("\n===== SUMMARY =====\n")
for state in results:
    print(f"  {state.category:<8} -> {state.handled_by:<14} | {state.ticket[:45]}")

# ---------------------------------------------------------------
# Takeaways
#   - Flow[YourModel] gives typed, auto-completed state: self.state.ticket.
#   - @router = if/else for your pipeline. Labels are just strings.
#   - Not every branch needs an LLM ("other" is plain code).
#   - or_(a, b, c) joins branches; and_(a, b) waits for ALL of them.

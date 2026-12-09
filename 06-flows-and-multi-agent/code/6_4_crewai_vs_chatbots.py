"""
2.4 CrewAI vs Chatbots
Module 2 · Thinking in Multi-Agent Systems | Read first: 02-multi-agent-thinking/basic/md/2_4_crewai_vs_chatbots.md

What you'll learn:
  A CHATBOT keeps a conversation going: you lead, it replies, turn by turn.
  A CREW takes a job, works on it, and hands back a finished result.
  Same goal (plan a weekend trip), both ways.

Run (from the repo root):
  .venv\\Scripts\\python 02-multi-agent-thinking\\basic\\code\\2_4_crewai_vs_chatbots.py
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
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
sys.stdout.reconfigure(encoding="utf-8")

from crewai import LLM, Agent, Crew, Task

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
# A) Chatbot: a list of messages that grows every turn.
#    YOU drive. Each reply is one LLM call. Nothing is "finished".
#    (User turns are scripted here so the demo runs on its own.)
# ---------------------------------------------------------------
print("===== A) CHATBOT: you lead, turn by turn =====")
history = [{"role": "system", "content": "You are a friendly travel chatbot. Reply in at most 2 sentences."}]
user_turns = [
    "I want a weekend trip from London.",
    "Somewhere by the sea, please.",
    "OK, what should I pack?",
]
for turn in user_turns:
    history.append({"role": "user", "content": turn})
    reply = llm.call(history)  # the WHOLE history goes in every time
    history.append({"role": "assistant", "content": reply})
    print(f"\n👤 {turn}\n🤖 {reply.strip()}")

# ---------------------------------------------------------------
# B) Crew: one request in, a complete deliverable out.
#    The AGENTS drive: plan the trip, then build the packing list.
# ---------------------------------------------------------------
print("\n\n===== B) CREW: one request in, a finished plan out =====")
planner = Agent(role="Trip Planner", goal="Plan a realistic seaside weekend from {city}", backstory="You plan simple, affordable trips.", llm=llm)
packer = Agent(role="Packing Expert", goal="Write a packing checklist for the planned trip", backstory="You never forget the essentials.", llm=llm)

plan = Task(description="Plan a 2-day seaside weekend trip from {city}.", expected_output="Destination, how to get there, Day 1 and Day 2 in 2-3 bullets each.", agent=planner)
pack = Task(description="Write a packing checklist for this exact trip.", expected_output="A checklist of 8-10 items with [ ] boxes.", agent=packer, context=[plan])

result = Crew(agents=[planner, packer], tasks=[plan, pack]).kickoff(inputs={"city": "London"})
print("\n" + result.tasks_output[0].raw.strip())
print("\n" + result.raw.strip())

print("\n===== THE DIFFERENCE =====\n")
rows = [
    ("Who leads?", "You, every turn", "The agents"),
    ("Output", "Replies in a chat", "A finished deliverable"),
    ("Memory", f"Message history ({len(history)} messages)", "Task context between agents"),
    ("Best for", "Open-ended conversation", "A job with a clear result"),
]
print(f"{'':<12} {'Chatbot':<32} Crew")
for label, chatbot, crew in rows:
    print(f"{label:<12} {chatbot:<32} {crew}")

# ---------------------------------------------------------------
# Takeaways
#   - Chatbots are conversations; crews are jobs.
#   - A crew can sit BEHIND a chatbot: the chat collects the request,
#     the crew does the work.

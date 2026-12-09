"""
8.1 Flows in CrewAI
Module 8 · Flows | Read first: 09-flows/basic/md/8_1_flows_intro.md

What you'll learn:
  A Flow is a pipeline YOU control: plain Python steps and LLM steps,
  wired together with decorators.
      @start()             -> runs first
      @listen(step)        -> runs when `step` finishes, receives its return value
  Demo: fetch a Wikipedia summary (code) -> simplify it (LLM) -> save it (code).

Run (from the repo root):
  .venv\\Scripts\\python 09-flows\\basic\\code\\8_1_flows_intro.py "Photosynthesis"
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

import requests
from crewai import LLM
from crewai.flow.flow import Flow, listen, start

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

OUTPUT_DIR = Path(__file__).parent / "output"


class ExplainerFlow(Flow):
    # Step 1 (plain code): fetch the facts. No LLM needed for this.
    @start()
    def fetch_summary(self):
        topic = self.state["topic"]  # set from kickoff(inputs=...)
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ', '_')}"
        data = requests.get(url, headers={"User-Agent": "crew-ai-masterclass/1.0"}, timeout=30).json()
        print(f"[1 fetch]    {len(data.get('extract', ''))} characters from Wikipedia")
        return data.get("extract", f"No summary found for {topic}.")

    # Step 2 (LLM): receives step 1's return value as `summary`.
    @listen(fetch_summary)
    def simplify(self, summary):
        print("[2 simplify] asking the LLM to rewrite it for a 10-year-old")
        return llm.call(f"Rewrite this for a 10-year-old in 3 short sentences:\n\n{summary}")

    # Step 3 (plain code): save the result. The flow's final return value.
    @listen(simplify)
    def save(self, simple_text):
        OUTPUT_DIR.mkdir(exist_ok=True)
        path = OUTPUT_DIR / f"{self.state['topic'].lower().replace(' ', '_')}_for_kids.md"
        path.write_text(f"# {self.state['topic']} (for kids)\n\n{simple_text.strip()}\n", encoding="utf-8")
        print(f"[3 save]     wrote {path.name}")
        return simple_text


topic = sys.argv[1] if len(sys.argv) > 1 else "Photosynthesis"
flow = ExplainerFlow()
answer = flow.kickoff(inputs={"topic": topic})  # inputs go into flow.state

print("\n===== RESULT =====\n")
print(answer.strip())
print(f"\nflow.state = {dict(flow.state)}")

# ---------------------------------------------------------------
# Takeaways
#   - Crew = agents decide HOW. Flow = you decide WHAT runs, WHEN.
#   - Mix plain code and LLM steps freely; use code where code is enough.
#   - Each @listen step receives the previous step's return value.
#   - self.state is shared by every step (here: the topic).

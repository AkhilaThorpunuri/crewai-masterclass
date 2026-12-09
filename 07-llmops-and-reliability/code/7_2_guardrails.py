"""
6.2 Guardrails
Module 6 · Reliable Outputs | Read first: 07-reliable-outputs/basic/md/6_2_guardrails.md

What you'll learn:
  A guardrail is a Python function that checks a task's output.
      return (True,  value)        -> accepted
      return (False, "feedback")   -> the agent retries, WITH your feedback
  We set strict rules for a product tagline and log every attempt.

Run (from the repo root):
  .venv\\Scripts\\python 07-reliable-outputs\\basic\\code\\6_2_guardrails.py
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
from crewai.tasks.task_output import TaskOutput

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

PRODUCT = "BrewBot"
attempts = []


# The guardrail: plain Python rules, checked after every attempt.
def tagline_rules(output: TaskOutput) -> tuple[bool, str]:
    text = output.raw.strip().strip('"')
    problems = []
    if len(text.split()) != 5:
        problems.append(f"must be EXACTLY 5 words (you wrote {len(text.split())})")
    if PRODUCT not in text:
        problems.append(f"must include the product name '{PRODUCT}'")
    if "!" in text:
        problems.append("must not use exclamation marks")
    if re.search(r"https?://|www\.", text):
        problems.append("must not contain links")
    # A "hidden" brand rule the copywriter was never told about. The feedback teaches it.
    if not text.endswith("."):
        problems.append("must end with a full stop (brand style guide)")

    attempts.append((text, problems))
    print(f"\n[guardrail] attempt {len(attempts)}: {text!r} -> {'✅ pass' if not problems else '❌ ' + '; '.join(problems)}")
    if problems:
        return False, "Rewrite the tagline. It " + "; it ".join(problems) + "."
    return True, text


copywriter = Agent(
    role="Copywriter",
    goal="Write punchy product taglines",
    backstory="You love bold, exciting taglines.",  # tempts it to break the rules!
    llm=llm,
)

task = Task(
    description=f"Write a tagline for {PRODUCT}, a smart coffee machine that brews when your alarm rings.",
    expected_output=f"Only the tagline: exactly 5 words, includes '{PRODUCT}', no '!' and no links.",
    agent=copywriter,
    guardrail=tagline_rules,
    guardrail_max_retries=3,  # give up after 3 retries
)

try:
    result = Crew(agents=[copywriter], tasks=[task]).kickoff()
    final = result.raw
except Exception as e:  # noqa: BLE001 - raised when every retry fails the guardrail
    final = f"(no tagline passed after {len(attempts)} attempts: {type(e).__name__})"

print("\n===== ATTEMPT LOG =====\n")
for i, (text, problems) in enumerate(attempts, 1):
    print(f"  {i}. {'✅' if not problems else '❌'} {text}")
print(f"\nFINAL: {final}")

# ---------------------------------------------------------------
# Takeaways
#   - Guardrails turn "please follow the rules" into "you MUST follow the rules".
#   - The feedback string tells the agent exactly what to fix.
#   - Use code for checkable rules (length, words, format, banned content).
#   - Combine with output_pydantic (6.1): Pydantic checks SHAPE, guardrails check CONTENT.

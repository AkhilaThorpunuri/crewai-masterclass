"""
0.1 Setup & LLM Keys
Module 0 · Getting Started | Read first: 00-getting-started/md/0_1_setup_and_keys.md

What you'll learn:
  - How every script in this course finds the LLM key (settings.config)
  - How to check that Python, CrewAI and the NVIDIA LLM all work

Run (from the repo root):
  .venv\\Scripts\\python 00-getting-started\\code\\0_1_check_setup.py
"""

import io
import os
import re
import sys
import time
from importlib.metadata import version
from pathlib import Path

import logging
import warnings
warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")


def check(label: str, ok: bool, detail: str) -> bool:
    print(f"  {'✅' if ok else '❌'} {label:<22} {detail}")
    return ok


print("===== SETUP CHECK =====\n")

# 1. Python version: CrewAI supports 3.10 - 3.13
py_ok = (3, 10) <= sys.version_info[:2] <= (3, 13)
check("Python 3.10 - 3.13", py_ok, sys.version.split()[0])

# 2. CrewAI installed?
try:
    from crewai import LLM

    check("crewai installed", True, version("crewai"))
except ImportError:
    check("crewai installed", False, "run: pip install crewai")
    sys.exit(1)

# 3. settings.config (optional if you use env vars or local Ollama)
SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"
check("settings.config found", SETTINGS.exists(), str(SETTINGS))

# 4. Detect ANY configured API key (OpenAI, Claude, Gemini, Groq, OpenRouter, NVIDIA) or local Ollama
cfg = (
    dict(re.findall(r"^[ \t]*(\w+)[ \t]*=[ \t]*['\"]?(.*?)['\"]?[ \t]*$", SETTINGS.read_text(encoding="utf-8"), re.M))
    if SETTINGS.exists()
    else {}
)


def _get_key(*names: str) -> str:
    for n in names:
        val = (cfg.get(n) or os.environ.get(n) or "").strip()
        if val and "FAKE" not in val.upper() and "REPLACE" not in val.upper():
            return val
    return ""


PROVIDERS = [
    ("OpenAI", ("OPENAI_API_KEY",), "OPENAI_MODEL", "gpt-4o-mini", None),
    ("Claude (Anthropic)", ("ANTHROPIC_API_KEY",), "CLAUDE_MODEL", "anthropic/claude-haiku-4-5", None),
    ("Gemini", ("GEMINI_API_KEY", "GOOGLE_API_KEY"), "GEMINI_MODEL", "gemini/gemini-3.5-flash-lite", None),
    ("Groq", ("GROQ_API_KEY",), "GROQ_MODEL", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
    ("OpenRouter", ("OPENROUTER_API_KEY",), "OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free", "https://openrouter.ai/api/v1"),
    ("NVIDIA", ("NVIDIA_API_KEY", "NVDIA_API_KEY"), "NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b", "https://integrate.api.nvidia.com/v1"),
]

provider_name, key, llm = None, "", None
for name, key_vars, model_var, default_model, base_url in PROVIDERS:
    found = _get_key(*key_vars)
    if found:
        provider_name, key = name, found
        model = cfg.get(model_var) or os.environ.get(model_var) or default_model
        if model_var == "GEMINI_MODEL" and not model.startswith("gemini/"):
            model = f"gemini/{model}"
        kwargs = {"model": model, "api_key": found}
        if base_url:
            kwargs.update({"custom_openai": True, "base_url": base_url})
        llm = LLM(**kwargs)
        break

if llm is None:
    # Fallback: local Ollama (no API key needed)
    provider_name = "Ollama (local)"
    ollama_url = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = cfg.get("OLLAMA_MODEL") or os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    llm = LLM(model=f"ollama/{ollama_model}", base_url=ollama_url, context_window_size=131072)

masked = f"{key[:6]}...{key[-4:]}" if key else "none (using local Ollama)"
check("LLM provider", True, f"{provider_name}  [{masked}]")
check("Model", True, llm.model)

# 6. One real call, timed
start = time.perf_counter()
try:
    answer = llm.call("Reply with exactly: READY")
    check("LLM responds", "READY" in answer.upper(), f"{answer.strip()!r} in {time.perf_counter() - start:.1f}s")
except Exception as e:  # noqa: BLE001 - show any connection problem plainly
    check("LLM responds", False, str(e)[:120])
    sys.exit(1)

print("\nAll good. You're ready for Module 1.")

# ---------------------------------------------------------------
# Takeaways
#   - Keys live in settings.config (git-ignored), never in code.
#   - NVIDIA speaks the OpenAI protocol, so CrewAI's OpenAI client works
#     with just a different base_url.
#   - If this script passes, every other script in the course will run.

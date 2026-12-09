"""
The agent's "brain": auto-detects any real API key in settings.config
(OpenAI, Claude, Gemini, Groq, OpenRouter, or NVIDIA), or falls back to local Ollama.
"""

import os
import re
from pathlib import Path

from crewai import LLM

SETTINGS_FILE = Path(__file__).resolve().parents[3] / "settings.config"


def load_settings(path: Path = SETTINGS_FILE) -> dict[str, str]:
    """Parse KEY='value' lines (spaces and quotes optional)."""
    if not path.exists():
        return {}
    settings = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*([A-Za-z_]\w*)\s*=\s*['\"]?(.*?)['\"]?\s*$", line)
        if match:
            settings[match.group(1)] = match.group(2)
    return settings


def create_llm() -> LLM:
    cfg = load_settings()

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
            kwargs = {"model": model, "api_key": api_key, "temperature": 0.2, "timeout": 180}
            if base_url:
                kwargs.update({"custom_openai": True, "base_url": base_url})
            return LLM(**kwargs)

    ollama_url = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = cfg.get("OLLAMA_MODEL") or os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    return LLM(model=f"ollama/{ollama_model}", base_url=ollama_url, temperature=0.2, timeout=180, context_window_size=131072)

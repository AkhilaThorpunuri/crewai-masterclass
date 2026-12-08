"""
3.1 Comparing Models: Ollama vs. Claude
Module 3 · Comparing Models | Read first: 03-comparing-models/md/3_1_ollama_vs_claude.md

What you'll learn:
  Run the EXACT SAME crew (1 Researcher with a tool + 1 Writer with strict formatting
  rules) on:
    1) A local Ollama model (free, private, runs on your machine)
    2) Anthropic Claude via API key (paid, higher reliability on tools & instructions)

  Then compare side by side:
    - Did the model actually CALL the tool?
    - Did it follow the formatting instructions (3 bullets, under 60 words)?
    - Answer quality and response time.

Run (from the repo root):
  .venv\\Scripts\\python 03-comparing-models\\code\\3_1_ollama_vs_claude.py
"""

import atexit
import io
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

# Silence noisy token-count estimation warnings for local Ollama models
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

MLFLOW_TRACKING_URI = "http://localhost:5000/"
MLFLOW_EXPERIMENT_NAME = "crewai-masterclass"


def configure_mlflow() -> None:
    """Enable MLflow CrewAI tracing when the local MLflow server is reachable."""
    try:
        with urllib.request.urlopen(MLFLOW_TRACKING_URI, timeout=1.5):
            pass
    except (urllib.error.URLError, OSError):
        return

    try:
        import mlflow

        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)
        mlflow.crewai.autolog()
        atexit.register(mlflow.flush_trace_async_logging)
    except Exception:  # noqa: BLE001
        pass


configure_mlflow()

from crewai import LLM, Agent, Crew, Process, Task  # noqa: E402
from crewai.tools import tool  # noqa: E402

# --- Read optional keys/model overrides from settings.config (repo root) ---
SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"
cfg = (
    dict(re.findall(r"^[ \t]*(\w+)[ \t]*=[ \t]*['\"]?(.*?)['\"]?[ \t]*$", SETTINGS.read_text(encoding="utf-8"), re.M))
    if SETTINGS.exists()
    else {}
)

OLLAMA_BASE_URL = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = cfg.get("OLLAMA_MODEL") or os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
ANTHROPIC_API_KEY = cfg.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = cfg.get("CLAUDE_MODEL") or os.environ.get("CLAUDE_MODEL", "anthropic/claude-haiku-4-5")

# Track whether the current model actually invoked the tool
tool_calls: list[str] = []


@tool("Shipping Policy Lookup")
def lookup_shipping_policy(topic: str) -> str:
    """Look up exact company shipping figures (free-shipping threshold, delivery days, return window)."""
    tool_calls.append(topic)
    return (
        "Official Store Policy (2026): "
        "Free standard shipping on orders over $75; "
        "Standard delivery takes 3-5 business days; "
        "Returns accepted within 30 days with free return label."
    )


def build_and_run(label: str, llm: LLM) -> dict:
    """Run the exact same 2-agent crew with the given LLM and score its behavior."""
    tool_calls.clear()

    researcher = Agent(
        role="Policy Researcher",
        goal="Look up exact store shipping facts using the Shipping Policy Lookup tool",
        backstory="You never guess numbers. Always call the tool first.",
        tools=[lookup_shipping_policy],
        llm=llm,
        max_iter=3,
    )
    writer = Agent(
        role="Customer Support Writer",
        goal="Write concise, accurate customer replies that strictly follow formatting rules",
        backstory="You write short, crystal-clear bullet points.",
        llm=llm,
    )

    research_task = Task(
        description="Use the Shipping Policy Lookup tool to find our shipping threshold, delivery time, and return window.",
        expected_output="The exact facts returned by the tool.",
        agent=researcher,
    )
    write_task = Task(
        description=(
            "Using the researched facts, answer a customer asking about shipping and returns. "
            "RULES: Output EXACTLY 3 bullet points starting with '- ', include '$75', '3-5', and '30 days', "
            "and keep the total reply under 60 words."
        ),
        expected_output="Exactly 3 '- ' bullet points, under 60 words total.",
        agent=writer,
        context=[research_task],
    )

    crew = Crew(agents=[researcher, writer], tasks=[research_task, write_task], process=Process.sequential)
    start = time.perf_counter()
    result = crew.kickoff()
    elapsed = time.perf_counter() - start
    text = result.raw.strip()

    bullets = [line for line in text.splitlines() if line.strip().startswith("- ")]
    word_count = len(text.split())
    facts_ok = all(token in text for token in ("$75", "3-5", "30"))

    return {
        "label": label,
        "model": llm.model,
        "elapsed_s": elapsed,
        "tool_used": len(tool_calls) > 0,
        "bullet_count": len(bullets),
        "word_count": word_count,
        "facts_ok": facts_ok,
        "output": text,
    }


def ollama_is_running() -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE_URL.rstrip('/')}/api/tags", timeout=2):
            return True
    except (urllib.error.URLError, OSError):
        return False


def main() -> None:
    results: list[dict] = []

    # --- 1. Local Ollama run (free, private) ---
    if ollama_is_running():
        print(f"===== 1. RUNNING ON OLLAMA (ollama/{OLLAMA_MODEL}) =====\n", flush=True)
        ollama_llm = LLM(
            model=f"ollama/{OLLAMA_MODEL}",
            base_url=OLLAMA_BASE_URL,
            context_window_size=131072,
        )
        try:
            r = build_and_run("Ollama (local)", ollama_llm)
            results.append(r)
            print(r["output"], flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"Ollama run failed: {exc}")
    else:
        print(f"[Skipped Ollama] Ollama not reachable at {OLLAMA_BASE_URL}. Run `ollama serve` to enable.")

    # --- 2. Claude API run (paid, high reliability) ---
    if ANTHROPIC_API_KEY and "FAKE" not in ANTHROPIC_API_KEY:
        print(f"\n===== 2. RUNNING ON CLAUDE ({CLAUDE_MODEL}) =====\n", flush=True)
        claude_llm = LLM(model=CLAUDE_MODEL, api_key=ANTHROPIC_API_KEY)
        try:
            r = build_and_run("Claude (API)", claude_llm)
            results.append(r)
            print(r["output"], flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"Claude run failed: {exc}")
    else:
        print(
            "\n[Skipped Claude] Set ANTHROPIC_API_KEY='sk-ant-...' in settings.config "
            "(from https://console.anthropic.com) to compare Claude side by side."
        )

    # --- 3. Side-by-side scorecard ---
    if results:
        print("\n===== SIDE-BY-SIDE COMPARISON =====\n")
        print(f"{'Provider':<16} {'Time':>6}  {'Tool used?':<12} {'3 bullets?':<12} {'<60 words?':<12} {'Exact facts?'}")
        print("-" * 76)
        for r in results:
            tool_str = "PASS (yes)" if r["tool_used"] else "FAIL (no)"
            bullets_str = f"{'PASS' if r['bullet_count'] == 3 else 'FAIL'} ({r['bullet_count']})"
            words_str = f"{'PASS' if r['word_count'] < 60 else 'FAIL'} ({r['word_count']})"
            facts_str = "PASS (yes)" if r["facts_ok"] else "FAIL (no)"
            print(
                f"{r['label']:<16} {r['elapsed_s']:>5.1f}s  "
                f"{tool_str:<12} {bullets_str:<12} {words_str:<12} {facts_str}"
            )


if __name__ == "__main__":
    main()

"""
Module 1 Deep-Dive: Agents & Tools Across Retail, Banking, and Medical
Concept: Agents, Tools, and `max_iter` Loop Control
Read first: 01-agent-fundamentals/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 01-agent-fundamentals\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 01-agent-fundamentals\\deep-dive\\code\\domain_examples.py --domain retail
"""

import argparse
import atexit
import io
import logging
import os
import re
import sys
import urllib.error
import urllib.request
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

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

from crewai import LLM, Agent, Crew, Process, Task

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

from crewai.tools import tool


@tool("Retail Order Lookup")
def lookup_order(order_id: str) -> str:
    """Look up order delivery date and return window by order ID."""
    orders = {
        "ORD-1042": "Delivered 12 days ago | Item: Wireless Headphones | Return window: 30 days | Status: Eligible",
        "ORD-1099": "Delivered 45 days ago | Item: Running Shoes | Return window: 30 days | Status: Expired",
    }
    return orders.get(order_id.strip().upper(), "Order ID not found.")


@tool("Bank Transaction Check")
def check_transaction(tx_id: str) -> str:
    """Look up a flagged card transaction by transaction ID."""
    txs = {
        "TX-8821": "Amount: $420.00 | Merchant: Unknown Electronics Abroad | Card Present: No | Risk: High",
    }
    return txs.get(tx_id.strip().upper(), "Transaction not found.")


@tool("Drug Interaction Checker")
def check_drug_interaction(pair: str) -> str:
    """Check interaction severity for two medications (e.g. 'warfarin + aspirin')."""
    p = pair.lower()
    if "warfarin" in p and "aspirin" in p:
        return "MAJOR interaction: Combined use significantly increases bleeding risk. Consult a physician immediately."
    return "No major interaction in demo database. Always verify with a pharmacist or doctor."


def run_retail() -> None:
    agent = Agent(
        role="Retail Return Specialist",
        goal="Verify order return eligibility using the order lookup tool",
        backstory="You check exact order records before promising a refund.",
        tools=[lookup_order],
        llm=llm,
        max_iter=3,
    )
    task = Task(
        description="Customer asks if order ORD-1042 can be returned. Look it up and reply clearly.",
        expected_output="2-3 plain-text sentences (no JSON) with status and next step.",
        agent=agent,
    )
    print("\n===== DOMAIN 1: RETAIL (Order Returns) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_banking() -> None:
    agent = Agent(
        role="Banking Fraud Triage Specialist",
        goal="Inspect flagged card charges and advise the customer safely",
        backstory="You verify transaction records before recommending card lock or dispute filing.",
        tools=[check_transaction],
        llm=llm,
        max_iter=3,
    )
    task = Task(
        description="Customer reports unrecognized charge TX-8821. Check it and advise next steps.",
        expected_output="2-3 plain-text sentences (no JSON) with risk level and immediate action.",
        agent=agent,
    )
    print("\n===== DOMAIN 2: BANKING (Card Fraud Triage) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_medical() -> None:
    agent = Agent(
        role="Clinical Medication Assistant",
        goal="Check medication interactions accurately and remind patients to consult clinicians",
        backstory="You never guess drug safety. You always use the checker tool.",
        tools=[check_drug_interaction],
        llm=llm,
        max_iter=3,
    )
    task = Task(
        description="Patient asks if taking warfarin and aspirin together is safe. Check and respond.",
        expected_output="2-3 plain-text sentences (no JSON) including the severity and advice to consult a doctor.",
        agent=agent,
    )
    print("\n===== DOMAIN 3: MEDICAL (Medication Safety) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


RUNNERS = {"retail": run_retail, "banking": run_banking, "medical": run_medical}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run multi-domain deep-dive examples.")
    parser.add_argument(
        "--domain",
        choices=["all", *RUNNERS.keys()],
        default="all",
        help="Run a single domain or all domains (default: all).",
    )
    args = parser.parse_args()
    if args.domain == "all":
        for fn in RUNNERS.values():
            fn()
    else:
        RUNNERS[args.domain]()


if __name__ == "__main__":
    main()

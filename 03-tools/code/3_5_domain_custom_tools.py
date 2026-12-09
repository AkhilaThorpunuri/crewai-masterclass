"""
Module 6 Deep-Dive: Custom BaseTool + Pydantic Schemas Across Retail, Banking, and Education
Concept: Typed `BaseTool` Subclasses with Validation & Safe Error Messages
Read first: 06-tools/deep-dive/md/domain_examples.md

Run all 3 domains (from repo root):
  .venv\\Scripts\\python 06-tools\\deep-dive\\code\\domain_examples.py

Or run one specific domain:
  .venv\\Scripts\\python 06-tools\\deep-dive\\code\\domain_examples.py --domain retail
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

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class SkuInput(BaseModel):
    sku: str = Field(..., description="Product SKU code, e.g. SKU-101")


class InventoryLookupTool(BaseTool):
    name: str = "inventory_lookup"
    description: str = "Look up stock count and price for a retail product SKU."
    args_schema: type[BaseModel] = SkuInput

    def _run(self, sku: str) -> str:
        db = {"SKU-101": "Smart Watch | $199 | 14 in stock (Warehouse A)"}
        return db.get(sku.strip().upper(), f"SKU '{sku}' not found. Ask the user to verify the SKU.")


class AccountInput(BaseModel):
    account_id: str = Field(..., description="Bank account ID, e.g. ACC-500")


class AccountLimitTool(BaseTool):
    name: str = "account_limit_check"
    description: str = "Check available balance and daily wire transfer limit for a bank account."
    args_schema: type[BaseModel] = AccountInput

    def _run(self, account_id: str) -> str:
        db = {"ACC-500": "Balance: $8,400 | Daily wire limit: $5,000 | Status: Active"}
        return db.get(account_id.strip().upper(), f"Account '{account_id}' not found.")


class StudentInput(BaseModel):
    student_id: str = Field(..., description="Student ID, e.g. STU-204")


class GradebookLookupTool(BaseTool):
    name: str = "gradebook_lookup"
    description: str = "Retrieve a student's current GPA, math grade, and attendance rate."
    args_schema: type[BaseModel] = StudentInput

    def _run(self, student_id: str) -> str:
        db = {"STU-204": "GPA: 3.4 | Math: 82% | Attendance: 94% | Missing assignments: 1"}
        return db.get(student_id.strip().upper(), f"Student '{student_id}' not found.")


def run_retail() -> None:
    agent = Agent(role="Store Associate", goal="Check product availability accurately", backstory="Helpful retail clerk.", tools=[InventoryLookupTool()], llm=llm, max_iter=3)
    task = Task(description="Customer asks if SKU-101 is in stock and its price.", expected_output="2 plain-text sentences.", agent=agent)
    print("\n===== DOMAIN 1: RETAIL (Typed BaseTool: InventoryLookupTool) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_banking() -> None:
    agent = Agent(role="Banking Support Agent", goal="Verify whether a transfer fits within account limits", backstory="Accurate teller.", tools=[AccountLimitTool()], llm=llm, max_iter=3)
    task = Task(description="Can account ACC-500 send a $6,000 wire today? Check with the tool and explain.", expected_output="2 plain-text sentences.", agent=agent)
    print("\n===== DOMAIN 2: BANKING (Typed BaseTool: AccountLimitTool) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


def run_education() -> None:
    agent = Agent(role="Academic Advisor", goal="Give clear student progress summaries", backstory="Supportive advisor.", tools=[GradebookLookupTool()], llm=llm, max_iter=3)
    task = Task(description="Look up STU-204 and write a brief progress check-in.", expected_output="2 plain-text sentences.", agent=agent)
    print("\n===== DOMAIN 3: EDUCATION (Typed BaseTool: GradebookLookupTool) =====\n")
    print(Crew(agents=[agent], tasks=[task]).kickoff().raw.strip())


RUNNERS = {"retail": run_retail, "banking": run_banking, "education": run_education}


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

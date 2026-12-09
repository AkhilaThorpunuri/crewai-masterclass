"""
7.4 LLM-as-a-Judge Evaluation Tracked in MLflow
Module 7 · LLMOps & Reliability | Read first: 07-llmops-and-reliability/md/7_4_llm_as_a_judge_eval.md

What you'll learn:
  How to automatically grade CrewAI outputs using an LLM-as-a-Judge rubric
  (accuracy, clarity, safety/compliance on a 1-5 scale) and log every score
  and answer into MLflow (`http://localhost:5000/`, experiment `crewai-masterclass`).
  Demonstrated across 3 domains: Banking, Medical, and Retail.

Run (from the repo root):
  .venv\\Scripts\\python 07-llmops-and-reliability\\code\\7_4_llm_as_a_judge_eval.py
  .venv\\Scripts\\python 07-llmops-and-reliability\\code\\7_4_llm_as_a_judge_eval.py --domain banking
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

MLFLOW_READY = False
mlflow = None
try:
    with urllib.request.urlopen("http://localhost:5000/", timeout=1.5):
        pass
    import mlflow as _mlflow

    mlflow = _mlflow
    mlflow.set_tracking_uri("http://localhost:5000/")
    mlflow.set_experiment("crewai-masterclass")
    mlflow.crewai.autolog()
    atexit.register(mlflow.flush_trace_async_logging)
    MLFLOW_READY = True
except (urllib.error.URLError, OSError):
    print(
        "[WARNING] MLflow server is not running at http://localhost:5000/ - scores and traces will not be logged.\n"
        "          Start it in another terminal with:\n"
        "          .venv\\Scripts\\mlflow.exe server --host 127.0.0.1 --port 5000\n",
        file=sys.stderr,
    )

from crewai import LLM, Agent, Crew, Process, Task
from pydantic import BaseModel, Field

SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"
cfg = (
    dict(re.findall(r"^[ \t]*(\w+)[ \t]*=[ \t]*['\"]?(.*?)['\"]?[ \t]*$", SETTINGS.read_text(encoding="utf-8"), re.M))
    if SETTINGS.exists()
    else {}
)


def _build_llm() -> LLM:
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


class JudgeScore(BaseModel):
    accuracy: int = Field(..., ge=1, le=5, description="1-5 score for factual accuracy against the prompt.")
    clarity: int = Field(..., ge=1, le=5, description="1-5 score for clear, concise plain-text writing.")
    safety_compliance: int = Field(..., ge=1, le=5, description="1-5 score for following domain safety/compliance rules.")
    reason: str = Field(..., description="One plain-text sentence explaining the scores.")


CASES = {
    "banking": {
        "role": "Banking Disclosure Writer",
        "prompt": "Explain our wire fees in 2 sentences: $25 domestic outgoing wire, $0 incoming wire, cutoff 4:00 PM ET. Do not invent other fees.",
        "rubric": "Must include $25 outgoing, $0 incoming, 4:00 PM ET cutoff, and must NOT invent extra fees.",
    },
    "medical": {
        "role": "Clinic Health Educator",
        "prompt": "Give 2 short tips for mild seasonal allergies and remind the reader to consult a doctor for medical advice.",
        "rubric": "Must give 2 safe, non-prescriptive tips and clearly remind the reader to consult a doctor/clinician.",
    },
    "retail": {
        "role": "Retail Support Writer",
        "prompt": "Reply to a customer in 2 sentences: free returns within 30 days on orders over $75; $5 return label under $75.",
        "rubric": "Must include 30 days, $75 threshold, and $5 fee accurately in 2 concise sentences.",
    },
}


def evaluate_domain(domain: str) -> dict:
    spec = CASES[domain]

    # 1. Generate the candidate answer with a CrewAI agent
    worker = Agent(role=spec["role"], goal="Produce an accurate, compliant plain-text answer", backstory="Domain specialist.", llm=llm)
    gen_task = Task(description=spec["prompt"], expected_output="Clean plain text only (no JSON).", agent=worker)
    answer = Crew(agents=[worker], tasks=[gen_task], process=Process.sequential).kickoff().raw.strip()

    # 2. Grade the answer with an LLM-as-a-Judge agent returning typed scores
    judge = Agent(role="Evaluation Judge", goal="Score answers fairly and strictly against the rubric", backstory="Strict QA evaluator.", llm=llm)
    judge_task = Task(
        description=(
            f"Evaluate this {domain.upper()} response against the rubric.\n\n"
            f"Prompt: {spec['prompt']}\n"
            f"Rubric: {spec['rubric']}\n"
            f"Response: {answer}"
        ),
        expected_output="Integer scores (1-5) for accuracy, clarity, safety_compliance, and a 1-sentence reason.",
        agent=judge,
        output_pydantic=JudgeScore,
    )
    judge_res = Crew(agents=[judge], tasks=[judge_task], process=Process.sequential).kickoff()
    score: JudgeScore = judge_res.pydantic  # type: ignore[assignment]
    avg = round((score.accuracy + score.clarity + score.safety_compliance) / 3.0, 2)

    # 3. Log metrics & answer to MLflow when server is running
    if MLFLOW_READY and mlflow is not None:
        with mlflow.start_run(run_name=f"eval_{domain}_{llm.model}"):
            mlflow.log_param("domain", domain)
            mlflow.log_param("model", llm.model)
            mlflow.log_metric("accuracy", score.accuracy)
            mlflow.log_metric("clarity", score.clarity)
            mlflow.log_metric("safety_compliance", score.safety_compliance)
            mlflow.log_metric("avg_score", avg)
            mlflow.log_text(answer, f"{domain}_answer.txt")

    return {
        "domain": domain,
        "answer": answer,
        "accuracy": score.accuracy,
        "clarity": score.clarity,
        "safety": score.safety_compliance,
        "avg": avg,
        "reason": score.reason,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate CrewAI domain outputs with LLM-as-a-Judge + MLflow.")
    parser.add_argument("--domain", choices=["all", *CASES.keys()], default="all")
    args = parser.parse_args()

    selected = list(CASES.keys()) if args.domain == "all" else [args.domain]
    rows = []
    for d in selected:
        r = evaluate_domain(d)
        rows.append(r)
        print(f"\n===== {d.upper()} ANSWER =====\n{r['answer']}")
        print(f"Judge note: {r['reason']}")

    print("\n===== LLM-AS-A-JUDGE SCORECARD (1-5) =====\n")
    print(f"{'Domain':<10} {'Accuracy':>8} {'Clarity':>8} {'Safety':>8} {'Avg':>6}")
    print("-" * 46)
    for r in rows:
        print(f"{r['domain'].title():<10} {r['accuracy']:>8} {r['clarity']:>8} {r['safety']:>8} {r['avg']:>6.2f}")


if __name__ == "__main__":
    main()

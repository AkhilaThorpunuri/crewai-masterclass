"""
7.2 Memory in CrewAI
Module 7 · Advanced Crews | Read first: 08-advanced-crews/basic/md/7_2_memory.md

What you'll learn:
  Part 1: Memory on its own: remember facts, then recall them by MEANING
          (not exact words). The LLM auto-tags each memory with categories.
  Part 2: Memory in a crew: run 1 learns about the user, run 2 (a brand-new
          crew sharing the same memory) uses it without being told again.

Memory needs an EMBEDDER (turns text into numbers so similar meanings match).
We use NVIDIA's embedding model with the same API key, through a tiny custom
embedder class (NVIDIA's model needs an extra "input_type" setting).

Run (from the repo root):
  .venv\\Scripts\\python 08-advanced-crews\\basic\\code\\7_2_memory.py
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
from crewai.memory.storage.lancedb_storage import LanceDBStorage
from crewai.memory.unified_memory import Memory
from crewai.rag.embeddings.providers.custom.embedding_callable import CustomEmbeddingFunction
from openai import OpenAI

# --- LLM & Embedder setup: auto-detect any real API key in settings.config (or fall back to local Ollama) ---
SETTINGS = Path(__file__).resolve().parents[2] / "settings.config"
cfg = (
    dict(re.findall(r"^[ \t]*(\w+)[ \t]*=[ \t]*['\"]?(.*?)['\"]?[ \t]*$", SETTINGS.read_text(encoding="utf-8"), re.M))
    if SETTINGS.exists()
    else {}
)


def _get_key(*names: str) -> str:
    for n in names:
        v = (cfg.get(n) or os.environ.get(n) or "").strip()
        if v and "FAKE" not in v.upper() and "REPLACE" not in v.upper():
            return v
    return ""


def _build_llm() -> LLM:
    providers = [
        (("OPENAI_API_KEY",), "OPENAI_MODEL", "gpt-4o-mini", None),
        (("ANTHROPIC_API_KEY",), "CLAUDE_MODEL", "anthropic/claude-haiku-4-5", None),
        (("GEMINI_API_KEY", "GOOGLE_API_KEY"), "GEMINI_MODEL", "gemini/gemini-3.5-flash-lite", None),
        (("GROQ_API_KEY",), "GROQ_MODEL", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
        (("OPENROUTER_API_KEY",), "OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free", "https://openrouter.ai/api/v1"),
        (("NVIDIA_API_KEY", "NVDIA_API_KEY"), "NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b", "https://integrate.api.nvidia.com/v1"),
    ]
    for key_vars, model_var, default_model, base_url in providers:
        api_key = _get_key(*key_vars)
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


# --- The embedder: text in -> list of numbers out (auto-matches available provider) ---
class AutoEmbedder(CustomEmbeddingFunction):
    def __call__(self, input):
        texts = list(input)
        openai_key = _get_key("OPENAI_API_KEY")
        if openai_key:
            resp = OpenAI(api_key=openai_key).embeddings.create(model="text-embedding-3-small", input=texts)
            return [item.embedding for item in resp.data]

        gemini_key = _get_key("GEMINI_API_KEY", "GOOGLE_API_KEY")
        if gemini_key:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            resp = client.models.embed_content(model="gemini-embedding-001", contents=texts)
            return [e.values for e in resp.embeddings]

        nvidia_key = _get_key("NVIDIA_API_KEY", "NVDIA_API_KEY")
        if nvidia_key:
            client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nvidia_key)
            resp = client.embeddings.create(
                model="nvidia/nemotron-3.5-embed-1b",
                input=texts,
                extra_body={"input_type": "query"},
            )
            return [item.embedding for item in resp.data]

        import requests

        ollama_url = cfg.get("OLLAMA_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        embed_model = cfg.get("OLLAMA_EMBED_MODEL") or os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        resp = requests.post(f"{ollama_url.rstrip('/')}/api/embed", json={"model": embed_model, "input": texts}, timeout=60)
        resp.raise_for_status()
        return resp.json()["embeddings"]


# --- The memory: an LLM (to analyse what's saved), the embedder, and storage ---
memory = Memory(
    llm=llm,
    embedder={"provider": "custom", "config": {"embedding_callable": AutoEmbedder}},
    # A recall score mixes meaning + recency + importance. For facts like these,
    # meaning should win, so we weight it at 90%. (Defaults: 0.5 / 0.3 / 0.2.)
    semantic_weight=0.9,
    recency_weight=0.05,
    importance_weight=0.05,
    storage=LanceDBStorage(path=Path(__file__).parent / "output" / "memory_db"),  # a local folder
)
memory.reset()  # start clean so the demo is repeatable

# ---------------------------------------------------------------
# Part 1: Memory as a smart notebook
# ---------------------------------------------------------------
print("===== PART 1: remember and recall =====\n")
for fact in [
    "Our team stand-up is every weekday at 9:30 in room Orion.",
    "The production database is PostgreSQL 16, hosted in Frankfurt.",
    "Priya is the on-call engineer this week.",
]:
    memory.remember(fact)
memory.drain_writes()  # wait until all saves are finished

# Recall returns RANKED candidates (closest meaning first), not one "right answer".
# Crews pass the top few to the agent, and the LLM picks what's relevant.
for question in ["What time is the daily team meeting?", "Who should I call if the site goes down?", "Which database do we use?"]:
    print(f"Q: {question}")
    for rank, match in enumerate(memory.recall(question, limit=2), 1):
        print(f"   {rank}. {match.record.content}  (score {match.score:.2f})")
    print()
print(f"Auto-categories the LLM assigned: {memory.info().categories}\n")

# ---------------------------------------------------------------
# Part 2: Memory shared by crews
# ---------------------------------------------------------------
print("===== PART 2: run 1 learns, run 2 remembers =====\n")
memory.reset()


def assistant_crew(request: str) -> str:
    helper = Agent(role="Personal Assistant", goal="Help the user, using what you know about them", backstory="Attentive and personal.", llm=llm)
    task = Task(description=request, expected_output="A short, helpful reply.", agent=helper)
    return Crew(agents=[helper], tasks=[task], memory=memory).kickoff().raw.strip()


print("RUN 1 ->", assistant_crew("The user says: 'Hi, I'm Venkata. I'm vegetarian and allergic to peanuts.' Greet them and confirm."))
memory.drain_writes()
# Run 2 is NOT told the user's diet. It must come from memory. We only ask it to respect what it remembers.
print("\nRUN 2 ->", assistant_crew("Suggest one dinner recipe for the user tonight that respects everything you remember about them. Do not ask questions."))

memory.drain_writes()
records = memory.list_records()
print(f"\n===== WHAT THE CREWS SAVED: {len(records)} small facts. The ones about the user: =====\n")
for record in records:
    if "Venkata" in record.content:
        print(f"  • {record.content[:110]}")

# ---------------------------------------------------------------
# Takeaways
#   - Memory = remember() + recall() by meaning, backed by an embedder + a vector DB.
#   - Recall is only as good as the embedder: check that the right fact wins.
#   - Crew(memory=...) saves what it learns after tasks and recalls it before tasks.
#   - Share one Memory object between crews/runs for long-term "knowledge of the user".
#   - memory.reset() wipes it: do that between tests.

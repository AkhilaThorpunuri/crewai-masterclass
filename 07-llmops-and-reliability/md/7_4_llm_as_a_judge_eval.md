# 7.4 LLM-as-a-Judge Evaluation in MLflow

[🏠 Home](../../README.md)

> 💻 Code: [7_4_llm_as_a_judge_eval.py](../code/7_4_llm_as_a_judge_eval.py)

## What concept this teaches: Automated Quality Scoring & Experiment Tracking

Once your crew works, how do you know if a prompt change or a new model actually made answers better? **LLM-as-a-Judge** uses a second evaluator agent with a strict rubric (Accuracy, Clarity, Safety on a 1–5 scale) to grade every response automatically and record the scores in MLflow for side-by-side comparison.

## How the script works

1. **Step 1 — Generate:** For each domain (**Banking** wire fees, **Medical** allergy guidance, **Retail** return policy), a specialist agent produces a plain-text answer.

2. **Step 2 — Judge:** An Evaluation Judge compares each answer against that domain's rubric, assigns 1–5 scores for Accuracy, Clarity, and Safety/Compliance, and writes a 1-sentence explanation.

3. **Step 3 — Track:** All scores, averages, and answers are logged to MLflow (`crewai-masterclass`) and printed in a clean scorecard table.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 07-llmops-and-reliability\code\7_4_llm_as_a_judge_eval.py

# Single domain (banking, medical, retail)
.venv\Scripts\python 07-llmops-and-reliability\code\7_4_llm_as_a_judge_eval.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- LLM-as-a-Judge catches subtle failures—like an agent inventing extra fees—that look fine at a quick glance.
- Logging scores in MLflow lets you compare prompts and models objectively instead of guessing.

---

[🏠 Home](../../README.md)

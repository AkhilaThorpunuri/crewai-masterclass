# 2.3 Domain Model Comparison: Retail, Banking & Medical

[🏠 Home](../../README.md)

> 💻 Code: [2_3_domain_model_comparison.py](../code/2_3_domain_model_comparison.py)

## What concept this teaches: Testing Model Reliability on Strict Business Rules

Different AI models handle strict rules—like exact dollar amounts, sentence limits, and not inventing extra facts—very differently. Running the same domain prompts on a local model and a cloud model helps you see the real trade-off between cost, speed, accuracy, and privacy.

## How the script works

1. **Retail (Return Policy Accuracy):** Asks a Retail Support Writer to explain a return policy in exactly 2 sentences while preserving exact numbers (`$50`, `30 days`, `$6`) and measures how fast the model responds.

2. **Banking (Fee Disclosure Precision):** Asks a Banking Disclosure Writer to state only three wire-transfer facts under 45 words without inventing any extra fees.

3. **Medical (Private Clinic Prep):** Asks a Clinic Intake Coordinator for a 3-bullet fasting blood-test checklist—a privacy-sensitive task where running locally on Ollama keeps patient workflows offline.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 02-comparing-models\code\2_3_domain_model_comparison.py

# Single domain (retail, banking, medical)
.venv\Scripts\python 02-comparing-models\code\2_3_domain_model_comparison.py --domain retail
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Always test models on your real domain constraints (exact numbers, word limits, privacy) rather than generic chat prompts.
- Switch the active key or model in `settings.config` and re-run to compare speed and rule-following side by side.

---

[🏠 Home](../../README.md)

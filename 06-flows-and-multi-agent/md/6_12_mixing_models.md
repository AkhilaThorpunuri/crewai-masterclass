# 6.12 Mixing Models: Strong Cloud Planner + Local Worker

[🏠 Home](../../README.md)

> 💻 Code: [6_12_mixing_models.py](../code/6_12_mixing_models.py)

## What concept this teaches: Right-Sizing Models Within the Same Crew

Not every step in a crew needs the most expensive model. CrewAI lets you assign a **strong cloud model** to the strategist or planner who makes hard decisions, and a **free local Ollama model** to the writer who simply formats those decisions into a friendly customer message.

## How the script works

1. **Banking:** A Cloud Risk Planner analyzes income, credit score, and required documents for an auto loan; then a local Ollama Support Drafter rewrites those points into a friendly 3-sentence customer update.

2. **Medical:** A Cloud Clinical Planner outlines safe recovery steps and red-flag symptoms for a wrist sprain; then a local Ollama Patient Educator turns them into a calm plain-text summary.

3. **Retail:** A Cloud Merchandising Strategist chooses the best clearance offer for remaining winter coats; then a local Ollama Copywriter turns that offer into a 2-sentence promo banner.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 06-flows-and-multi-agent\code\6_12_mixing_models.py

# Single domain (banking, medical, retail)
.venv\Scripts\python 06-flows-and-multi-agent\code\6_12_mixing_models.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Mixing models cuts API cost while keeping high reasoning quality where it matters most.
- In MLflow Traces, you can see both models working together inside the same crew run.

---

[🏠 Home](../../README.md)

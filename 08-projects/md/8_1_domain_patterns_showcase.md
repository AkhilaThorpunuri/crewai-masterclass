# 8.1 Multi-Domain Pattern Showcase: Retail, Banking & Education

[🏠 Home](../../README.md)

> 💻 Code: [8_1_domain_patterns_showcase.py](../code/8_1_domain_patterns_showcase.py)

## What concept this teaches: Matching the Right CrewAI Pattern to the Right Problem

Knowing *which* pattern to pick is just as important as knowing how to build it. This showcase puts three everyday patterns—**Parallel**, **Relay**, and **Guardrail**—side by side on realistic business tasks.

## How the script works

1. **Retail (Parallel Pattern):** A Pricing Analyst and a Stock Analyst evaluate competitor pricing and remaining inventory at the same time, then a Merchandising Lead combines both signals into a Hold-or-Discount decision.

2. **Banking (Relay Pattern):** A Support Drafter writes a fee-waiver confirmation first, then a Compliance Editor polishes it for polite tone and brevity under 40 words.

3. **Education (Guardrail Pattern):** A Study Planner builds a 3-day Biology revision schedule, and a guardrail verifies the plan stays concise and realistic under 55 words.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 08-projects\code\8_1_domain_patterns_showcase.py

# Single domain (retail, banking, education)
.venv\Scripts\python 08-projects\code\8_1_domain_patterns_showcase.py --domain retail
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Pick **Parallel** for independent signals, **Relay** for draft-then-review workflows, and **Guardrails** for strict length or policy rules.
- Each run is traced in MLflow so you can compare all three execution shapes visually.

---

[🏠 Home](../../README.md)

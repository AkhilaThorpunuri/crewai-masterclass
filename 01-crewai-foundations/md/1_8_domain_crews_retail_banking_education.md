# 1.8 Domain Crews: Retail, Banking & Education

[🏠 Home](../../README.md)

> 💻 Code: [1_8_domain_crews_retail_banking_education.py](../code/1_8_domain_crews_retail_banking_education.py)

## What concept this teaches: Connecting Agents and Tasks into a Working Crew

A crew groups one or more specialists with clear tasks and a defined handoff between steps. Each agent focuses on one clear responsibility, and the output of step 1 automatically feeds into step 2 until the final deliverable is ready.

## How the script works

1. **Retail (Inventory Restock):** First, an Inventory Analyst reviews stock levels and weekly sales to flag urgent items. Second, a Purchasing Coordinator receives that analysis and writes a short supplier reorder memo for the urgent item only.

2. **Banking (Fraud Alert Brief):** A Fraud Operations Analyst reviews rapid ATM withdrawals in a new city and produces a sharp headline plus two immediate action steps for the shift lead.

3. **Education (Student Feedback):** First, a Math Reviewer identifies one strength and one skill gap from a student's quiz. Second, a Study Coach uses that note to design an encouraging 15-minute practice activity.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 01-crewai-foundations\code\1_8_domain_crews_retail_banking_education.py

# Single domain (retail, banking, education)
.venv\Scripts\python 01-crewai-foundations\code\1_8_domain_crews_retail_banking_education.py --domain retail
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Clear roles and specific expected outputs make every step predictable and easy to inspect.
- Chaining tasks lets each agent stay focused on one small job instead of juggling everything at once.

---

[🏠 Home](../../README.md)

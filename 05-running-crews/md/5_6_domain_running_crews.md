# 5.6 Domain Running Crews: Banking, Medical & Retail

[🏠 Home](../../README.md)

> 💻 Code: [5_6_domain_running_crews.py](../code/5_6_domain_running_crews.py)

## What concept this teaches: Choosing Parallel, Sequential, or Batch Execution

Not every workflow should run the same way. Independent checks can run **in parallel** to save time, dependent steps must run **in sequence**, and repeating the same job across many items is best handled as a **batch** run.

## How the script works

1. **Banking (Parallel Execution):** A Fraud Risk Analyst and a Credit Risk Analyst evaluate the same loan application at the exact same time. Once both finish, a Senior Loan Officer reads both reviews and gives a final Approve/Review/Decline recommendation.

2. **Medical (Sequential Execution):** A Triage Nurse first summarizes clinical care points for a mild ankle sprain. Only after that finishes does a Discharge Educator turn those notes into simple home-care instructions.

3. **Retail (Batch Execution):** A single Ticket Classifier crew processes three different customer support tickets in one batch run, assigning department, priority, and next action to each ticket.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 05-running-crews\code\5_6_domain_running_crews.py

# Single domain (banking, medical, retail)
.venv\Scripts\python 05-running-crews\code\5_6_domain_running_crews.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Use **parallel** execution when tasks don't depend on each other, **sequential** when step 2 needs step 1, and **batch** when applying one crew to many inputs.
- Open the MLflow Traces Timeline view to see the Banking fraud and credit checks overlapping side by side.

---

[🏠 Home](../../README.md)

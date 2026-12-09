# 6.10 Domain Flows & Routing: Banking, Medical & Retail

[🏠 Home](../../README.md)

> 💻 Code: [6_10_domain_flows_routing.py](../code/6_10_domain_flows_routing.py)

## What concept this teaches: Combining Deterministic Business Rules with AI Crews

Real-world applications rarely leave critical yes/no routing decisions to chance. A **Flow** uses plain, predictable rules to inspect data and choose a branch, and then hands off only the right branch to a specialized AI crew.

## How the script works

1. **Banking (Loan Routing Flow):** Checks the applicant's credit score and loan amount first. Qualifying applications route to an auto pre-approval crew; others route to a manual underwriting liaison crew.

2. **Medical (Patient Triage Flow):** Checks for urgent red flags (chest pain or high fever). Urgent cases immediately return an emergency-care alert without waiting on an AI model; routine cases route to a Clinic Nurse crew.

3. **Retail (Return Window Flow):** Checks days since delivery. Orders within 30 days route to an instant refund-label crew; late returns route to a Store Manager crew for store-credit review.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 06-flows-and-multi-agent\code\6_10_domain_flows_routing.py

# Single domain (banking, medical, retail)
.venv\Scripts\python 06-flows-and-multi-agent\code\6_10_domain_flows_routing.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Use deterministic rules for thresholds, safety red flags, and policy cutoffs; use AI crews for drafting and synthesis.
- Flows make branching explicit, auditable, and easy to trace in MLflow.

---

[🏠 Home](../../README.md)

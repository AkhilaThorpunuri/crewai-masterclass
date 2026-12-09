# 1.7 Domain Agents: Retail, Banking & Medical

[🏠 Home](../../README.md)

> 💻 Code: [1_7_domain_agents_retail_banking_medical.py](../code/1_7_domain_agents_retail_banking_medical.py)

## What concept this teaches: Tool-Using Agents in Real-World Jobs

An AI model on its own can only guess based on general knowledge. When you give an agent a focused job and a lookup tool, it checks real records first and bases its answer on facts instead of guessing. A loop limit ensures the agent finishes promptly instead of checking forever.

## How the script works

1. **Retail (Order Returns):** A Return Specialist receives a customer request about order `ORD-1042`, checks the order record to see when it was delivered and whether it falls inside the 30-day window, and writes a short, clear reply with the next step.

2. **Banking (Card Fraud Triage):** A Fraud Specialist receives an alert about unrecognized charge `TX-8821`, looks up the transaction details and risk level, and advises the cardholder on how to secure the card and dispute the charge.

3. **Medical (Medication Safety):** A Clinical Assistant checks whether taking warfarin and aspirin together is safe, reads the interaction severity from the lookup tool, and gives a clear warning to consult a doctor immediately.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 01-crewai-foundations\code\1_7_domain_agents_retail_banking_medical.py

# Single domain (retail, banking, medical)
.venv\Scripts\python 01-crewai-foundations\code\1_7_domain_agents_retail_banking_medical.py --domain retail
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- The exact same agent pattern works across completely different industries—only the role, goal, and tool change.
- Always verify facts with a tool before answering customers, patients, or cardholders.

---

[🏠 Home](../../README.md)

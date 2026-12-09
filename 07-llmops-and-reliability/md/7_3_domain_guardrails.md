# 7.3 Domain Guardrails: Banking, Medical & Retail

[🏠 Home](../../README.md)

> 💻 Code: [7_3_domain_guardrails.py](../code/7_3_domain_guardrails.py)

## What concept this teaches: Automatic Output Validation & Retry Loops

Prompt instructions are polite requests—models sometimes ignore them. **Guardrails** turn critical compliance, safety, and brand rules into hard checks: if an agent's answer breaks a rule, the guardrail sends back exact feedback and makes the agent fix it automatically before the user ever sees it.

## How the script works

1. **Banking (Compliance Guardrail):** Checks a personal-loan message to ensure it never promises 'guaranteed' approval and stays under 45 words; if it violates either rule, the agent retries with feedback.

2. **Medical (Clinical Safety Guardrail):** Checks general allergy tips to guarantee a clear reminder to consult a doctor or clinician is always present before accepting the answer.

3. **Retail (Brand Promo Guardrail):** Checks a sale banner to confirm the exact price (`$49`) is included and the copy stays at 25 words or fewer.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 07-llmops-and-reliability\code\7_3_domain_guardrails.py

# Single domain (banking, medical, retail)
.venv\Scripts\python 07-llmops-and-reliability\code\7_3_domain_guardrails.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Never rely on prompting alone for legal disclosures, medical disclaimers, or exact pricing rules.
- Guardrails catch mistakes automatically and show every retry attempt in MLflow Traces.

---

[🏠 Home](../../README.md)

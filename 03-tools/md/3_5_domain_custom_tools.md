# 3.5 Domain Custom Tools: Retail, Banking & Education

[🏠 Home](../../README.md)

> 💻 Code: [3_5_domain_custom_tools.py](../code/3_5_domain_custom_tools.py)

## What concept this teaches: Giving Agents Structured, Safe Custom Tools

Custom tools let agents connect to your own databases, internal APIs, or business records. By defining clear inputs and friendly 'not found' responses, the agent knows exactly what to ask for and can recover gracefully instead of crashing when a record is missing.

## How the script works

1. **Retail (Inventory Lookup):** A Store Associate uses a custom inventory tool with a product SKU (`SKU-101`) to retrieve exact stock count, warehouse location, and price before answering the customer.

2. **Banking (Account Limit Check):** A Banking Support Agent checks account `ACC-500` for balance and daily wire limit, compares it against a `$6,000` transfer request, and explains why it exceeds the daily cap.

3. **Education (Gradebook Lookup):** An Academic Advisor retrieves student `STU-204`'s GPA, math score, attendance, and missing assignments to write a supportive progress check-in.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 03-tools\code\3_5_domain_custom_tools.py

# Single domain (retail, banking, education)
.venv\Scripts\python 03-tools\code\3_5_domain_custom_tools.py --domain retail
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Well-described tools tell the agent *when* to call them and *what* input to pass.
- Returning clear plain-text messages (even for missing IDs) keeps the agent helpful and grounded.

---

[🏠 Home](../../README.md)

# 6.6 Domain Hierarchical Delegation: Banking, Medical & Education

[🏠 Home](../../README.md)

> 💻 Code: [6_6_domain_hierarchical_delegation.py](../code/6_6_domain_hierarchical_delegation.py)

## What concept this teaches: Manager-Led Delegation to Domain Specialists

In a hierarchical crew, you hand one combined goal to a **Manager** instead of assigning every sub-task manually. The manager decides which specialist handles each part of the request, collects their answers, and combines everything into one unified response.

## How the script works

1. **Banking (Branch Operations Manager):** Receives a lost-card + suspicious-charge incident, delegates account security to the Fraud Specialist and card reissue steps to the Card Services Specialist, and delivers one 2-section response.

2. **Medical (Patient Care Coordinator):** Receives a new specialist-visit request, delegates clinical prep to the Triage Nurse and coverage paperwork to the Insurance Navigator, and combines both checklists.

3. **Education (Academic Dean):** Receives a final-year student's request covering both upcoming exams and summer internships, delegating to a Study Coach and a Career Advisor before merging their advice.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 06-flows-and-multi-agent\code\6_6_domain_hierarchical_delegation.py

# Single domain (banking, medical, education)
.venv\Scripts\python 06-flows-and-multi-agent\code\6_6_domain_hierarchical_delegation.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Hierarchical coordination shines when incoming requests span multiple departments and need dynamic routing.
- Because the manager makes extra planning calls, use it when coordination is genuinely needed—otherwise sequential is faster and cheaper.

---

[🏠 Home](../../README.md)

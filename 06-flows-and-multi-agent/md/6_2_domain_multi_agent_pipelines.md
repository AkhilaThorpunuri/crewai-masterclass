# 6.2 Domain Multi-Agent Pipelines: Banking, Medical & Education

[🏠 Home](../../README.md)

> 💻 Code: [6_2_domain_multi_agent_pipelines.py](../code/6_2_domain_multi_agent_pipelines.py)

## What concept this teaches: Separation of Concerns Across Specialist Agents

When a job requires two very different mindsets—such as technical analysis followed by compliant, human-friendly communication—splitting the work across specialists produces clearer, safer results than asking one generalist to do everything at once.

## How the script works

1. **Banking (Loan Pre-Qualification Relay):** A Loan Analyst evaluates income, credit score, and payment history first; then a Compliance Reviewer converts those notes into a transparent customer pre-qualification summary.

2. **Medical (Intake to Patient Guidance):** A Clinical Note Summarizer extracts key symptoms and checks for red flags; then a Patient Communication Specialist writes a calm follow-up note with guidance on when to see a doctor.

3. **Education (Lesson Plan to Quiz):** A Curriculum Planner defines three Grade 5 fraction learning objectives; then an Assessment Designer writes two practice questions aligned directly to those objectives.

## How to run it

Works with any API key in `settings.config` (or free local Ollama). Run all 3 domains or pick one:

```powershell
# All 3 domains
.venv\Scripts\python 06-flows-and-multi-agent\code\6_2_domain_multi_agent_pipelines.py

# Single domain (banking, medical, education)
.venv\Scripts\python 06-flows-and-multi-agent\code\6_2_domain_multi_agent_pipelines.py --domain banking
```

*(If your local MLflow server is running at `http://localhost:5000/`, traces are saved automatically under the **`crewai-masterclass`** experiment.)*

## Key takeaways

- Each specialist stays focused on its own standards (accuracy vs. compliance vs. tone).
- You can inspect or improve any single stage without rewriting the whole pipeline.

---

[🏠 Home](../../README.md)

# ML & Agentic Model Lifecycle: MLflow vs. CrewAI

A **model lifecycle** is the set of steps a model goes through: from preparing data, to building the model, to running it in a real app and keeping an eye on it afterwards.

Two tools cover different parts of this journey:

* **MLflow** helps you **build and manage models**. It records your experiments, stores model versions, and helps you deploy them.
* **CrewAI** helps you **use models as agents**. It does not train models. Instead, it connects to a model (through an online API or one running on your own computer) and organizes several AI "agents" that work together on a task.

---

## 1. Traditional ML Lifecycle (MLflow / MLOps)

**MLOps** means the practices for taking a machine learning model from experiment to production. The usual stages are:

* **Data Ingestion & Preprocessing:** Collect raw data, clean it, and split it into training, validation, and test sets.
* **Feature Engineering / Feature Store:** Turn raw data into useful inputs ("features") for the model. A feature store saves them so they can be reused.
* **Experiment Tracking:** Record the settings, code version, and results of each training run so you can compare them later (*MLflow Tracking*).
* **Model Training & Tuning:** Teach the model using the data, then try different settings (hyperparameters) to make it better.
* **Model Evaluation & Validation:** Test the model on data it has never seen, using scores such as accuracy, F1, or RMSE.
* **Model Packaging:** Bundle the model with its code and dependencies so it runs the same everywhere (*MLflow Models*).
* **Model Registry:** A central place to keep model versions and label them, for example *Staging*, *Production*, or *Archived* (*MLflow Model Registry*).
* **Model Deployment / Serving:** Make the model available to apps, usually as a REST API or a batch job.
* **Model Monitoring & Observability:** Watch the live model for problems such as **data drift** (the incoming data changes) or **concept drift** (the real-world patterns change), plus slow responses and errors.
* **Model Retraining:** Train the model again when its performance drops.

---

## 2. LLM & CrewAI Lifecycle (LLMOps / AgentOps)

With large language models (LLMs) such as Claude or Llama, you almost never train a model from scratch. You start from a ready-made model and shape how it behaves. This is called **LLMOps**, and when agents are involved, **AgentOps**.

| Traditional MLOps (MLflow) | LLM / CrewAI Equivalent | What it means in plain words |
| :--- | :--- | :--- |
| **Model Training** | **Fine-Tuning / Alignment (RLHF, DPO)** | Adjusting an existing model with your own examples or human feedback. |
| **Feature Engineering** | **Prompt Engineering & Context Building** | Writing clear instructions, agent roles, and goals, and giving the model the right documents (RAG). |
| **Model Registry** | **Prompt & Agent Registry / Model Gateway** | Keeping versions of prompts and agent settings, and routing requests to the right model (e.g., LiteLLM, MLflow AI Gateway). |
| **Model Evaluation** | **LLM-as-a-Judge & Trajectory Evals** | Using another model to grade answers, and checking each step and tool an agent used. |
| **Model Serving** | **Inference & Orchestration** | Running the model (through an API or Ollama) while CrewAI hands out tasks, manages memory, and calls tools. |
| **Model Monitoring** | **Tracing & Guardrails** | Recording what every agent did (e.g., MLflow Tracing, LangSmith), and blocking unsafe inputs or outputs. |

---

## 3. How They Connect

In a full system, **MLflow** keeps track of things (experiments, model versions, and agent traces), while **CrewAI** does the work (it calls the models and coordinates the agents to complete tasks).

---

## 4. Learning Path: CrewAI with Claude or Ollama

Learn the topics below in order. Each one builds on the previous one.

### Choosing a model

| | **Ollama (local)** | **Claude (online API)** |
| :--- | :--- | :--- |
| **What it is** | Free software that runs open models (e.g., Qwen, Llama) on your own computer. | Anthropic's models, used over the internet. |
| **Cost** | Free | Pay per use (Haiku is the cheapest) |
| **Privacy** | Data stays on your machine | Data is sent to Anthropic |
| **Quality** | Good for practice; small models often struggle with tools and multi-step work | Much more reliable for tools, planning, and multiple agents |
| **Best for** | Learning the basics without spending money | Real projects and anything complex |

> **Important: about "Claude OAuth."** Logging in with a Claude Pro or Max subscription only works in Anthropic's own apps (claude.ai and Claude Code). It is **not allowed** in third-party frameworks like CrewAI. To use Claude with CrewAI, create an **API key** at console.anthropic.com. It is billed separately from your subscription.

**Tip:** Start with Ollama to learn for free, then switch to Claude and compare the results.

### Topic 1: Setup
* Install Python, the CrewAI command-line tool, and Ollama.
* Download one or two small local models with Ollama.

### Topic 2: Core building blocks
* **Agent:** a team member with a **role** (job title), a **goal** (what it wants to achieve), and a **backstory** (personality and expertise).
* **Task:** a piece of work with a **description**, an **expected output**, and the agent who does it.
* **Crew:** the team. It runs tasks **one after another (sequential)** or with a **manager agent that delegates (hierarchical)**.
* **LLM:** the model each agent uses for thinking (local Ollama or any cloud API: Gemini, Claude, OpenAI, Groq, OpenRouter, NVIDIA).

### Topic 3: Comparing models
* Run the same crew with a local **Ollama** model, then with a **Cloud LLM API** (Gemini, Claude, OpenAI, Groq, OpenRouter, or NVIDIA) — see [3.1 Local vs. Cloud Models](../02-comparing-models/md/2_1_local_vs_cloud_models.md).
* Notice the differences in answer quality, how well instructions are followed, and how reliably tools are used.
* Learn the trade-offs: cost vs. quality vs. privacy — see [3.2 Cost vs. Quality vs. Privacy](../02-comparing-models/md/2_2_cost_quality_privacy.md).

### Topic 4: Tools
* Tools let agents **do things**, not just talk: read files, search the web, or scrape a page.
* Use CrewAI's built-in tools first, then learn how to make a simple tool of your own.

### Topic 5: Knowledge, RAG, and memory
* **RAG (Retrieval-Augmented Generation):** give agents your own documents so their answers are based on your facts.
* **Embeddings:** turn text into numbers so related information can be found. Ollama can do this locally.
* **Memory:** lets agents remember earlier conversations and results.

### Topic 6: Flows and multi-agent patterns
* **Flows:** a step-by-step workflow you control, where each step can start a crew or run normal logic.
* **Hierarchical crews:** a manager agent plans the work and hands it to worker agents.
* **Mixing models:** a strong model (Claude) as the planner, and cheaper or local models as the workers.

### Topic 7: LLMOps (connects back to Sections 1–3)
* **Tracing:** use MLflow to record and view every step your agents took.
* **Evaluation:** use a model as a judge to score outputs, and track the scores in MLflow.
* **Guardrails:** check and validate outputs so they follow the required format and rules.

### Which model for what

| Goal | Suggested model |
| :--- | :--- |
| Learning and quick experiments | Ollama (Qwen 3 8B or Llama 3.1 8B) |
| Tool use, delegation, real projects | Claude Haiku 5.5; move to Claude Sonnet 5.5 if you need stronger reasoning |
| Privacy or working offline | Ollama |
| Judging and evaluating outputs | Claude Sonnet 5.5 |

### First practice project
Build a two-agent team: a **Researcher** collects facts about a topic, and a **Writer** turns them into a short summary. Build it with Ollama first, then switch it to a cloud API (Gemini, Claude, OpenAI, Groq, OpenRouter, or NVIDIA) and compare the results.

---

## 5. Tutorials & Practice: Topic List (MLflow + CrewAI)

Learn in this order. Each part ends with a practice exercise.

### Part 1: Foundations
1. Python environment setup (venv, pip, Jupyter)
2. What a model is: training vs. using (inference)
3. ML basics: data, features, labels, train/test split
4. LLM basics: tokens, prompts, context window, temperature
5. **Practice:** Load a small dataset and explore it with pandas

### Part 2: MLflow Basics (Experiment Tracking)
6. Installing MLflow and opening the MLflow UI
7. Runs and experiments
8. Logging parameters, metrics, and artifacts
9. Autologging with scikit-learn
10. Comparing runs in the UI
11. **Practice:** Train a simple classifier and track 3 runs with different settings

### Part 3: Training Management with MLflow
12. Hyperparameter tuning (grid search, Optuna) with tracked runs
13. Model evaluation (`mlflow.evaluate`, accuracy, F1, RMSE)
14. Saving and loading models (MLflow Models, flavors, signatures)
15. Model Registry: versions, aliases, and stages
16. Model serving as a REST API
17. Monitoring and retraining basics (data drift, scheduled retraining)
18. **Practice:** Train → tune → register → serve a model end to end

### Part 4: Working with LLMs
19. Running local models with Ollama
20. Calling Claude through the API (API key, model choice, cost)
21. Prompt engineering basics
22. Embeddings and vector search (intro to RAG)
23. **Practice:** Ask the same question to an Ollama model and to Claude, and compare

### Part 5: MLflow for LLMs (LLMOps)
24. Tracking prompts and LLM calls in MLflow
25. MLflow Prompt Registry (versioning prompts)
26. MLflow Tracing
27. Evaluating LLM outputs (LLM-as-a-Judge)
28. MLflow AI Gateway (routing to different models)
29. **Practice:** Version 2 prompts, run both, and compare the scores in MLflow

> **Prerequisite:** CrewAI basics and intermediate topics (agents, tasks, crews, YAML config, tools, RAG, memory) are covered in the separate CrewAI tutorials. Finish those before Part 6.

### Part 6: CrewAI Advanced
30. Hierarchical crews (manager agent)
31. Flows: state, steps, routing
32. Mixing models (strong planner, cheap workers)
33. Human-in-the-loop
34. **Practice:** A flow that runs two crews and picks a path based on the result

### Part 7: CrewAI Agents with MLflow Models
35. Loading a registered MLflow model by name and alias (`models:/name@champion`)
36. Wrapping an MLflow model as a CrewAI custom tool
37. Calling a served MLflow model (REST endpoint) from an agent tool
38. Building an agent that predicts with an ML model and explains the result
39. Swapping model versions with aliases (champion / challenger) without changing the crew
40. Using MLflow AI Gateway as the LLM for CrewAI agents
41. Packaging a whole crew as an MLflow model (pyfunc) and registering it
42. Serving the registered crew as a REST API
43. **Practice:** A "Prediction Analyst" crew: one agent calls your Part 3 model, another writes the report

### Part 8: Tracking & Evaluating Crews in MLflow
44. Tracing CrewAI runs with MLflow
45. Logging crew inputs, outputs, cost, and latency
46. Evaluating crew results with LLM-as-a-Judge
47. Versioning agent configs and prompts in MLflow
48. Comparing crews across models (Ollama vs. Claude Haiku vs. Sonnet)
49. **Practice:** Run one crew on 3 models and compare quality, cost, and speed in MLflow

### Part 9: Fine-Tuning (Optional, Advanced)
50. When to fine-tune vs. prompt vs. RAG
51. Preparing a fine-tuning dataset
52. LoRA fine-tuning of a small open model, tracked in MLflow
53. Registering the fine-tuned model in MLflow and running it with Ollama
54. Using the fine-tuned model as a CrewAI agent's LLM
55. **Practice:** Fine-tune a small model for one task and compare it with the base model inside a crew

### Part 10: Capstone Project
56. Plan: pick a use case and define success metrics
57. Build: train and register an ML model, then build a crew that uses it as a tool
58. Track, evaluate, and version the crew in MLflow
59. Register, serve, and monitor the final system

# Crew AI
> Venkata Bhattaram

![CrewAI banner](crewai-banner.png)

A progressive, beginner-to-advanced course on **CrewAI** structured around the learning path in [model-lifecycle/llm-model.md](model-lifecycle/llm-model.md). Each folder represents one level of mastery — starting from setup and pure CrewAI foundations, then progressing through model comparison, tools, RAG & memory, running crews, flows & multi-agent orchestration, LLMOps, and end-to-end projects — using real-world examples across **Retail**, **Banking**, **Medical**, and **Education**.

---

## Course Structure

```text
crew-ai-masterclass/
├── README.md                       ← you are here
├── settings.config                 ← your LLM API keys (git-ignored)
├── 00-getting-started/             ← Setup, API keys, Ollama, Glossary (md/ + code/)
├── 01-crewai-foundations/          ← Foundations ONLY: LLM, Agent, Task, First Crew (md/ + code/)
├── 02-comparing-models/            ← Local Ollama vs Cloud APIs, Cost/Quality/Privacy, Metrics (md/ + code/)
├── 03-tools/                       ← Built-in, Third-party & Custom BaseTool (md/ + code/)
├── 04-knowledge-rag-memory/        ← Memory, Embeddings & Local RAG with Qdrant/Ollama (md/ + code/)
├── 05-running-crews/               ← Sequential vs Hierarchical, Kickoff Types, Parallel, Async (md/ + code/)
├── 06-flows-and-multi-agent/       ← Multi-Agent Pipelines, Delegation, Flows, Routing, HITL (md/ + code/)
├── 07-llmops-and-reliability/      ← Structured Outputs, Guardrails, MLflow Tracing, Deployment (md/ + code/)
├── 08-projects/                    ← Multi-Domain Pattern Showcase & End-to-End Projects (md/ + code/)
├── common/                         ← Shared RAG helpers
├── model-lifecycle/                ← MLflow + CrewAI curriculum roadmap
└── tutorials/                      ← Standalone Multi-Agent MCP QA Tutorial (kept separate)
```

```mermaid
flowchart LR
    M0["00 Getting<br/>Started"] --> M1["01 CrewAI<br/>Foundations"] --> M2["02 Comparing<br/>Models"] --> M3["03 Tools"] --> M4["04 Knowledge,<br/>RAG &amp; Memory"]
    M4 --> M5["05 Running<br/>Crews"] --> M6["06 Flows &amp;<br/>Multi-Agent"] --> M7["07 LLMOps &amp;<br/>Reliability"] --> M8["08 Projects"]
```

---

## Table of Contents

### Module 0: Getting Started (`00-getting-started/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 0.1 | [Setup & LLM Keys](00-getting-started/md/0_1_setup_and_keys.md) | [0_1_check_setup.py](00-getting-started/code/0_1_check_setup.py) | Install Python, CrewAI, Ollama, add any API key, and verify setup |
| 0.2 | [Words You Need to Know](00-getting-started/md/0_2_words_you_need_to_know.md) | [0_2_glossary_in_code.py](00-getting-started/code/0_2_glossary_in_code.py) | Core CrewAI vocabulary mapped directly to a tiny runnable script |

### Module 1: CrewAI Foundations (`01-crewai-foundations/`)
*Pure foundations only — LLM, Agent, Task, and your first Crew (process types and memory are covered in later modules).*

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 1.1 | [What Is CrewAI?](01-crewai-foundations/md/1_1_what_is_crewai.md) | [1_1_what_is_crewai.py](01-crewai-foundations/code/1_1_what_is_crewai.py) | The smallest CrewAI program, line by line; CrewAI vs LangGraph/AutoGen |
| 1.2 | [LLM vs Agent](01-crewai-foundations/md/1_2_llm_vs_agent.md) | [1_2_llm_vs_agent.py](01-crewai-foundations/code/1_2_llm_vs_agent.py) | Why an agent with tools beats a plain LLM; levels of autonomy |
| 1.3 | [Components of Agents](01-crewai-foundations/md/1_3_agent_components.md) | [1_3_agent_components.py](01-crewai-foundations/code/1_3_agent_components.py) | Brain (`llm`), identity (`role`/`goal`/`backstory`), tools, and the hidden prompt |
| 1.4 | [Characteristics of Agents](01-crewai-foundations/md/1_4_agent_characteristics.md) | [1_4_agent_characteristics.py](01-crewai-foundations/code/1_4_agent_characteristics.py) | Think → act → observe ReAct loop, scratchpad, and `max_iter` |
| 1.5 | [Agent Design Philosophy](01-crewai-foundations/md/1_5_agent_design_philosophy.md) | [1_5_agent_design_philosophy.py](01-crewai-foundations/code/1_5_agent_design_philosophy.py) | Modeling your AI team like a real company: vague vs sharp agents |
| 1.6 | [Tasks & Crew Basics](01-crewai-foundations/md/1_6_tasks_and_crew_basics.md) | [1_6_tasks_and_crew_basics.py](01-crewai-foundations/code/1_6_tasks_and_crew_basics.py) | Tasks, `expected_output`, `context`, and inspecting `CrewOutput` |
| 1.7 | [Domain Agents: Retail, Banking & Medical](01-crewai-foundations/md/1_7_domain_agents_retail_banking_medical.md) | [1_7_domain_agents_retail_banking_medical.py](01-crewai-foundations/code/1_7_domain_agents_retail_banking_medical.py) | Tool-using agents solving real Retail returns, Banking fraud, and Medical safety tasks |
| 1.8 | [Domain Crews: Retail, Banking & Education](01-crewai-foundations/md/1_8_domain_crews_retail_banking_education.md) | [1_8_domain_crews_retail_banking_education.py](01-crewai-foundations/code/1_8_domain_crews_retail_banking_education.py) | Core CrewAI building blocks applied to Retail restock, Banking alerts, and Education feedback |
| Ref | [Foundations](01-crewai-foundations/md/ref_foundations.md) · [Agents](01-crewai-foundations/md/ref_agents.md) · [Tasks](01-crewai-foundations/md/ref_tasks.md) | — | Deep-dive reference guides for Foundations, Agents, and Tasks |

### Module 2: Comparing Models (`02-comparing-models/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 2.1 | [Local (Ollama) vs. Cloud APIs](02-comparing-models/md/2_1_local_vs_cloud_models.md) | [2_1_local_vs_cloud_models.py](02-comparing-models/code/2_1_local_vs_cloud_models.py) | Run the exact same crew on Ollama & any Cloud API (Gemini, Claude, OpenAI, Groq, OpenRouter, NVIDIA) |
| 2.2 | [Cost vs. Quality vs. Privacy](02-comparing-models/md/2_2_cost_quality_privacy.md) | [2_1_local_vs_cloud_models.py](02-comparing-models/code/2_1_local_vs_cloud_models.py) | Trade-offs between local models and hosted APIs; when to pick which |
| 2.3 | [Domain Model Comparison](02-comparing-models/md/2_3_domain_model_comparison.md) | [2_3_domain_model_comparison.py](02-comparing-models/code/2_3_domain_model_comparison.py) | Testing strict formatting & accuracy across Retail, Banking, and Medical prompts |
| 2.4 | [LLM Metrics & Integration](02-comparing-models/md/ref_llm_integration.md) | [2_4_llm_metrics.py](02-comparing-models/code/2_4_llm_metrics.py) | Measure latency, read time, token speed, and provider wiring |

### Module 3: Tools (`03-tools/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 3.1 | [Types of Tools](03-tools/md/3_1_types_of_tools.md) | [3_1_types_of_tools.py](03-tools/code/3_1_types_of_tools.py) | Out-of-the-box, third-party, and custom; agent-level vs task-level |
| 3.2 | [Out-of-the-box Tools](03-tools/md/3_2_out_of_the_box_tools.md) | [3_2_out_of_the_box_tools.py](03-tools/code/3_2_out_of_the_box_tools.py) | Using `crewai-tools` for files, web, and search |
| 3.3 | [Third-party Tools](03-tools/md/3_3_third_party_tools.md) | [3_3_third_party_tools.py](03-tools/code/3_3_third_party_tools.py) | LangChain tools and MCP servers |
| 3.4 | [Building Custom Tools](03-tools/md/3_4_custom_tools.md) | [3_4_custom_tools.py](03-tools/code/3_4_custom_tools.py) | `@tool`, `BaseTool` + Pydantic schemas, errors, and caching |
| 3.5 | [Domain Custom Tools (Retail, Banking, Education)](03-tools/md/3_5_domain_custom_tools.md) | [3_5_domain_custom_tools.py](03-tools/code/3_5_domain_custom_tools.py) | Typed `InventoryLookupTool`, `AccountLimitTool`, and `GradebookLookupTool` |
| Ref | [Tools Reference](03-tools/md/ref_tools.md) | — | Deep-dive reference on tool design & error handling |

### Module 4: Knowledge, RAG & Memory (`04-knowledge-rag-memory/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 4.1 | [Memory in CrewAI](04-knowledge-rag-memory/md/4_1_memory_in_crewai.md) | [4_1_memory_in_crewai.py](04-knowledge-rag-memory/code/4_1_memory_in_crewai.py) | Remember and recall by meaning across Crew runs using embeddings + LanceDB |
| 4.2 | [RAG with CrewAI (Postgres + Qdrant + Ollama)](04-knowledge-rag-memory/md/4_2_rag_with_crewai.md) | [4_2_build_rag.py](04-knowledge-rag-memory/code/4_2_build_rag.py) · [4_3_query_rag.py](04-knowledge-rag-memory/code/4_3_query_rag.py) · [4_4_chat_with_rag.py](04-knowledge-rag-memory/code/4_4_chat_with_rag.py) | Build embeddings, query Qdrant with token sizing, and ground a CrewAI agent |
| Ref | [Memory & Knowledge Reference](04-knowledge-rag-memory/md/ref_memory_knowledge.md) | — | Deep-dive reference on short-term, long-term, entity memory & knowledge sources |

### Module 5: Running Crews (`05-running-crews/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 5.1 | [CrewAI Process Types (Sequential vs. Hierarchical)](05-running-crews/md/5_1_process_types.md) | [5_1_process_types.py](05-running-crews/code/5_1_process_types.py) | Compare `Process.sequential` vs. `Process.hierarchical` side by side |
| 5.2 | [Types of Kickoff](05-running-crews/md/5_2_kickoff_types.md) | [5_2_kickoff_types.py](05-running-crews/code/5_2_kickoff_types.py) | `kickoff`, `kickoff_for_each`, `kickoff_async`, `kickoff_for_each_async` |
| 5.3 | [Agents in Sequence](05-running-crews/md/5_3_agents_in_sequence.md) | [5_3_agents_in_sequence.py](05-running-crews/code/5_3_agents_in_sequence.py) | Step-by-step sequential run with a live timeline |
| 5.4 | [Agents in Parallel](05-running-crews/md/5_4_agents_in_parallel.md) | [5_4_agents_in_parallel.py](05-running-crews/code/5_4_agents_in_parallel.py) | `async_execution=True` and joining parallel outputs with `context` |
| 5.5 | [Async Crews](05-running-crews/md/5_5_async_crews.md) | [5_5_async_crews.py](05-running-crews/code/5_5_async_crews.py) | Running whole crews concurrently with `asyncio.gather` |
| 5.6 | [Domain Running Crews (Banking, Medical, Retail)](05-running-crews/md/5_6_domain_running_crews.md) | [5_6_domain_running_crews.py](05-running-crews/code/5_6_domain_running_crews.py) | Parallel Banking risk checks, Sequential Medical triage, and Batch Retail ticket routing |
| Ref | [Crews & Process Reference](05-running-crews/md/ref_crews_process.md) | — | Deep-dive reference on process orchestration and callbacks |

### Module 6: Flows & Multi-Agent Patterns (`06-flows-and-multi-agent/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 6.1 | [Why Multi-Agent Systems?](06-flows-and-multi-agent/md/6_1_why_multi_agent.md) | [6_1_why_multi_agent.py](06-flows-and-multi-agent/code/6_1_why_multi_agent.py) | One generalist vs. three specialists: quality vs. cost |
| 6.2 | [Domain Multi-Agent Pipelines (Banking, Medical, Education)](06-flows-and-multi-agent/md/6_2_domain_multi_agent_pipelines.md) | [6_2_domain_multi_agent_pipelines.py](06-flows-and-multi-agent/code/6_2_domain_multi_agent_pipelines.py) | Real specialist relays for Loan pre-qualification, Clinical intake, and Lesson-to-Quiz |
| 6.3 | [Design Question: Agent Overkill](06-flows-and-multi-agent/md/6_3_agent_overkill.md) | [6_3_agent_overkill.py](06-flows-and-multi-agent/code/6_3_agent_overkill.py) | When plain code or one LLM call beats a crew |
| 6.4 | [CrewAI vs Chatbots](06-flows-and-multi-agent/md/6_4_crewai_vs_chatbots.md) | [6_4_crewai_vs_chatbots.py](06-flows-and-multi-agent/code/6_4_crewai_vs_chatbots.py) | Conversations vs. autonomous deliverable jobs |
| 6.5 | [Hierarchical Process](06-flows-and-multi-agent/md/6_5_hierarchical_process.md) | [6_5_hierarchical_process.py](06-flows-and-multi-agent/code/6_5_hierarchical_process.py) | Custom `manager_agent` delegating work with a delegation log |
| 6.6 | [Domain Hierarchical Delegation (Banking, Medical, Education)](06-flows-and-multi-agent/md/6_6_domain_hierarchical_delegation.md) | [6_6_domain_hierarchical_delegation.py](06-flows-and-multi-agent/code/6_6_domain_hierarchical_delegation.py) | Branch Manager, Care Coordinator, and Academic Dean coordinating domain specialists |
| 6.7 | [Flows in CrewAI](06-flows-and-multi-agent/md/6_7_flows_intro.md) | [6_7_flows_intro.py](06-flows-and-multi-agent/code/6_7_flows_intro.py) | `@start` / `@listen` event-driven orchestration |
| 6.8 | [Routing & State](06-flows-and-multi-agent/md/6_8_routing_and_state.md) | [6_8_routing_and_state.py](06-flows-and-multi-agent/code/6_8_routing_and_state.py) | `@router`, typed Pydantic state, and `or_` listeners |
| 6.9 | [Crews inside Flows](06-flows-and-multi-agent/md/6_9_crews_inside_flows.md) | [6_9_crews_inside_flows.py](06-flows-and-multi-agent/code/6_9_crews_inside_flows.py) | Crews as steps + a deterministic code quality gate that loops |
| 6.10 | [Domain Flows & Routing (Banking, Medical, Retail)](06-flows-and-multi-agent/md/6_10_domain_flows_routing.md) | [6_10_domain_flows_routing.py](06-flows-and-multi-agent/code/6_10_domain_flows_routing.py) | Loan approval routing, Patient urgency triage, and Retail return window routing |
| 6.11 | [Human in the Loop (HITL)](06-flows-and-multi-agent/md/6_11_human_in_the_loop.md) | [6_11_human_in_the_loop.py](06-flows-and-multi-agent/code/6_11_human_in_the_loop.py) | Pause for human approval before finalizing output |
| 6.12 | [Mixing Models (Cloud Planner + Local Worker)](06-flows-and-multi-agent/md/6_12_mixing_models.md) | [6_12_mixing_models.py](06-flows-and-multi-agent/code/6_12_mixing_models.py) | Strong cloud LLM plans + local Ollama drafts across Banking, Medical, and Retail |
| Ref | [Flows Reference](06-flows-and-multi-agent/md/ref_flows.md) | — | Deep-dive reference on Flow state and composition |

### Module 7: LLMOps & Reliability (`07-llmops-and-reliability/`)

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 7.1 | [Structured Outputs with Pydantic](07-llmops-and-reliability/md/7_1_structured_outputs.md) | [7_1_structured_outputs.py](07-llmops-and-reliability/code/7_1_structured_outputs.py) | Turn AI text into validated Python objects |
| 7.2 | [Guardrails](07-llmops-and-reliability/md/7_2_guardrails.md) | [7_2_guardrails.py](07-llmops-and-reliability/code/7_2_guardrails.py) | Validate outputs with Python rules and auto-retry with feedback |
| 7.3 | [Domain Guardrails (Banking, Medical, Retail)](07-llmops-and-reliability/md/7_3_domain_guardrails.md) | [7_3_domain_guardrails.py](07-llmops-and-reliability/code/7_3_domain_guardrails.py) | Banking compliance, mandatory Medical clinician disclaimer, and Retail price/word caps |
| 7.4 | [LLM-as-a-Judge Evaluation (MLflow)](07-llmops-and-reliability/md/7_4_llm_as_a_judge_eval.md) | [7_4_llm_as_a_judge_eval.py](07-llmops-and-reliability/code/7_4_llm_as_a_judge_eval.py) | Grade Banking, Medical, and Retail answers (1–5 rubric) and log scores in MLflow |
| Ref | [Testing & Observability](07-llmops-and-reliability/md/ref_testing_observability.md) · [Deployment](07-llmops-and-reliability/md/ref_deployment.md) | — | Production testing, MLflow observability, rate limits, and FastAPI/CLI deployment |

### Module 8: Projects (`08-projects/`)

| # | Project | Code | What it builds |
|---|---|---|---|
| 8.1 | [Multi-Domain Pattern Showcase (Retail, Banking, Education)](08-projects/md/8_1_domain_patterns_showcase.md) | [8_1_domain_patterns_showcase.py](08-projects/code/8_1_domain_patterns_showcase.py) | Parallel Retail pricing/stock verdict, Banking compliance relay, and Guardrailed Education study plan |
| 8.2 | [Newsletter Pipeline](08-projects/md/8_2_newsletter_pipeline.md) | [8_2_newsletter_pipeline.py](08-projects/code/8_2_newsletter_pipeline.py) | End-to-end 3-agent Research → Write → Edit Markdown generator |
| 8.3 | [Country Research Crew](08-projects/md/8_3_country_research_crew.md) | [country-research-crew/](08-projects/code/country-research-crew/main.py) | Multi-file CrewAI app (`agent.py`, `llm.py`, `tasks.py`, `tools.py`, `main.py`) generating country fact sheets |
| Ref | [Applied Projects Guide](08-projects/md/ref_applied_projects.md) | — | Ideas and architecture notes for production CrewAI projects |

---

## Quick Start

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Add **any** supported API key to `settings.config` in the repo root (git-ignored) — or run completely free with local **Ollama** (`ollama pull llama3.2:3b`):

```text
# Add any one of these (first valid key wins; falls back to local Ollama if unset):
GEMINI_API_KEY='...'
# OPENAI_API_KEY='sk-...'
# ANTHROPIC_API_KEY='sk-ant-...'
# GROQ_API_KEY='gsk_...'
# OPENROUTER_API_KEY='sk-or-...'
# NVIDIA_API_KEY='nvapi-...'
```

Then run the setup check:

```powershell
.\.venv\Scripts\python.exe 00-getting-started\code\0_1_check_setup.py
```

---

## MLflow Tracing (Observability)

All multi-step, tool-using, parallel, hierarchical, Flow, guardrail, memory, and multi-domain scripts include self-contained **MLflow Tracing** (`mlflow.crewai.autolog()`) pre-configured for:

- **Tracking URI:** `http://localhost:5000/`
- **Experiment:** `crewai-masterclass`

### 1. Start the local MLflow server
```powershell
.\.venv\Scripts\mlflow.exe server --host 127.0.0.1 --port 5000
```
*(If the server isn't running, scripts immediately print a warning with this command and continue running without hanging.)*

### 2. Run any traced script & open the UI
```powershell
.\.venv\Scripts\python.exe 05-running-crews\code\5_6_domain_running_crews.py --domain banking
.\.venv\Scripts\python.exe 06-flows-and-multi-agent\code\6_10_domain_flows_routing.py
```
Open **[http://localhost:5000/](http://localhost:5000/)** → select **`crewai-masterclass`** → click **Traces** to inspect the span tree (`Flow` / `Crew` / `Task` / `Agent` / `LLM` / `Tool`), exact prompts, tool arguments, token counts, and Gantt timeline.

---

## Standalone Tutorial & Roadmap

| Where | What |
|---|---|
| [tutorials/](tutorials/README.md) | Standalone 5-agent CrewAI + MCP Question-Answering project (PostgreSQL, Websites, PDFs, MinIO, Elasticsearch) with its own MLflow experiment (`Tinitiate-MCP-PostgreSQL-MinIO-QA`) |
| [model-lifecycle/llm-model.md](model-lifecycle/llm-model.md) | Complete ML & Agentic Model Lifecycle roadmap (MLflow + CrewAI) |
| [crew-ai.md](crew-ai.md) | Installation notes and topic checklist |

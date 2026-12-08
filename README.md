# Crew AI
> Venkata Bhattaram

![CrewAI banner](crewai-banner.png)

A beginner-friendly course on **CrewAI**. You don't need any background in AI agents. Every topic has an **explanation page** (plain English + diagrams) and a **runnable script** (one idea, fully commented, with real output).

---

## How this course works

```mermaid
flowchart LR
    MD["📖 &lt;module&gt;/md/topic.md<br/>read: the idea, diagrams,<br/>sample output"] --> PY["💻 &lt;module&gt;/code/topic.py<br/>run: one self-contained<br/>script per topic"] --> TRY["🧪 'Try it yourself'<br/>change one thing,<br/>run again"]
```

- **Read** the topic page in `<module>/md/`, then **run** its matching script in `<module>/code/`.
- Every script is **self-contained**: it reads the LLM key from `settings.config` and runs on its own.
- Every page has **🏠 Home · ⬅ Previous · Next ➡** links at the top and bottom.
- Start with **Module 0** to set up, then go in order. Each topic builds on the last.

```text
crew-ai-masterclass/
├── README.md                  ← you are here
├── settings.config            ← your LLM key (git-ignored)
├── 00-getting-started/        ← topic folder
│   ├── md/                    ← explanation pages
│   └── code/                  ← runnable scripts
├── 01-agent-fundamentals/
│   ├── md/
│   └── code/
├── ...
└── 10-simple-patterns/
    ├── md/
    └── code/
```

## Learning path

```mermaid
flowchart LR
    M0["0️⃣ Getting<br/>Started"] --> M1["1️⃣ Agent<br/>Fundamentals"] --> M2["2️⃣ Multi-Agent<br/>Thinking"] --> M3["3️⃣ CrewAI<br/>Basics"] --> M4["4️⃣ Running<br/>Crews"]
    M4 --> M5["5️⃣ Tools"] --> M6["6️⃣ Reliable<br/>Outputs"] --> M7["7️⃣ Advanced<br/>Crews"] --> M8["8️⃣ Flows"] --> M9["9️⃣ Simple<br/>Patterns"]
    M3 -. "short on time? jump to" .-> M9
```

> **In a hurry?** After Module 3, try **[Module 9: Simple Patterns](#module-9-simple-patterns-problems--solutions)**: five tiny problem → solution examples (single agent, multi agent, parallel, human-in-the-loop, guardrails).

---

## Table of Contents

### Module 0: Getting Started

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 0.1 | [Setup & LLM Keys](00-getting-started/md/0_1_setup_and_keys.md) | [0_1_check_setup.py](00-getting-started/code/0_1_check_setup.py) | Install CrewAI, add your key, check everything works |
| 0.2 | [Words You Need to Know](00-getting-started/md/0_2_words_you_need_to_know.md) | [0_2_glossary_in_code.py](00-getting-started/code/0_2_glossary_in_code.py) | The 10 words CrewAI uses everywhere, in real code |

### Module 1: Agent Fundamentals

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 1.1 | [LLM vs Agent](01-agent-fundamentals/md/1_1_llm_vs_agent.md) | [1_1_llm_vs_agent.py](01-agent-fundamentals/code/1_1_llm_vs_agent.py) | Why an agent with tools beats a plain LLM; levels of autonomy |
| 1.2 | [Components of Agents](01-agent-fundamentals/md/1_2_components_of_agents.md) | [1_2_components_of_agents.py](01-agent-fundamentals/code/1_2_components_of_agents.py) | Brain, identity, tools, limits, and the hidden prompt they become |
| 1.3 | [Characteristics of Agents](01-agent-fundamentals/md/1_3_characteristics_of_agents.md) | [1_3_characteristics_of_agents.py](01-agent-fundamentals/code/1_3_characteristics_of_agents.py) | The think → act → observe loop, the scratchpad, and `max_iter` |

### Module 2: Thinking in Multi-Agent Systems

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 2.1 | [Why Multi-Agent Systems?](02-multi-agent-thinking/md/2_1_why_multi_agent.md) | [2_1_why_multi_agent.py](02-multi-agent-thinking/code/2_1_why_multi_agent.py) | One generalist vs three specialists: quality vs cost |
| 2.2 | [Newsletter Pipeline Example](02-multi-agent-thinking/md/2_2_newsletter_pipeline.md) | [2_2_newsletter_pipeline.py](02-multi-agent-thinking/code/2_2_newsletter_pipeline.py) | Designing a real pipeline: steps, owners, handoffs |
| 2.3 | [Design Question: Agent Overkill](02-multi-agent-thinking/md/2_3_agent_overkill.md) | [2_3_agent_overkill.py](02-multi-agent-thinking/code/2_3_agent_overkill.py) | When plain code or one LLM call beats a crew |
| 2.4 | [CrewAI vs Chatbots](02-multi-agent-thinking/md/2_4_crewai_vs_chatbots.md) | [2_4_crewai_vs_chatbots.py](02-multi-agent-thinking/code/2_4_crewai_vs_chatbots.py) | Conversations vs jobs |

### Module 3: Comparing Models

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 3.1 | [Ollama vs. Claude](03-comparing-models/md/3_1_ollama_vs_claude.md) | [3_1_ollama_vs_claude.py](03-comparing-models/code/3_1_ollama_vs_claude.py) | Run the same crew on Ollama & Claude; compare quality, instructions, and tool reliability |
| 3.2 | [Cost vs. Quality vs. Privacy](03-comparing-models/md/3_2_cost_quality_privacy.md) | [3_1_ollama_vs_claude.py](03-comparing-models/code/3_1_ollama_vs_claude.py) | Trade-offs between local Ollama and Claude API; when to use which model |

### Module 4: CrewAI Basics

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 4.1 | [CrewAI: What Is It?](04-crewai-basics/md/3_1_what_is_crewai.md) | [3_1_what_is_crewai.py](04-crewai-basics/code/3_1_what_is_crewai.py) | The smallest CrewAI program, line by line; CrewAI vs other frameworks |
| 4.2 | [CrewAI Philosophy](04-crewai-basics/md/3_2_crewai_philosophy.md) | [3_2_crewai_philosophy.py](04-crewai-basics/code/3_2_crewai_philosophy.py) | Model your team like a real company: vague vs sharp agents |
| 4.3 | [CrewAI Components](04-crewai-basics/md/3_3_crewai_components.md) | [3_3_crewai_components.py](04-crewai-basics/code/3_3_crewai_components.py) | Every component in one program, and the CrewOutput object |
| 4.4 | [CrewAI Process Types](04-crewai-basics/md/3_4_process_types.md) | [3_4_process_types.py](04-crewai-basics/code/3_4_process_types.py) | Sequential vs hierarchical, side by side |

### Module 5: Running Crews

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 5.1 | [Types of Kickoff](05-running-crews/md/4_1_kickoff_types.md) | [4_1_kickoff_types.py](05-running-crews/code/4_1_kickoff_types.py) | `kickoff`, `kickoff_for_each`, `kickoff_async`, `kickoff_for_each_async`, and when to use each |
| 5.2 | [Agents in Sequence](05-running-crews/md/4_2_agents_in_sequence.md) | [4_2_agents_in_sequence.py](05-running-crews/code/4_2_agents_in_sequence.py) | One full run step by step, with a live timeline |
| 5.3 | [Agents in Parallel](05-running-crews/md/4_3_agents_in_parallel.md) | [4_3_agents_in_parallel.py](05-running-crews/code/4_3_agents_in_parallel.py) | `async_execution=True` and joining results with `context` |
| 5.4 | [Async Crews](05-running-crews/md/4_4_async_crews.md) | [4_4_async_crews.py](05-running-crews/code/4_4_async_crews.py) | Whole crews at once with `asyncio.gather` |

### Module 6: Tools

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 6.1 | [Types of Tools](06-tools/md/5_1_types_of_tools.md) | [5_1_types_of_tools.py](06-tools/code/5_1_types_of_tools.py) | Out-of-the-box, third-party and custom; agent-level vs task-level |
| 6.2 | [Out-of-the-box Tools](06-tools/md/5_2_out_of_the_box_tools.md) | [5_2_out_of_the_box_tools.py](06-tools/code/5_2_out_of_the_box_tools.py) | The `crewai-tools` package: files, web, search |
| 6.3 | [Third-party Tools](06-tools/md/5_3_third_party_tools.md) | [5_3_third_party_tools.py](06-tools/code/5_3_third_party_tools.py) | LangChain tools and MCP servers |
| 6.4 | [Building Custom Tools](06-tools/md/5_4_custom_tools.md) | [5_4_custom_tools.py](06-tools/code/5_4_custom_tools.py) | `@tool`, `BaseTool` + schema, errors, caching |

### Module 7: Reliable Outputs

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 7.1 | [Structured Outputs with Pydantic](07-reliable-outputs/md/6_1_structured_outputs.md) | [6_1_structured_outputs.py](07-reliable-outputs/code/6_1_structured_outputs.py) | Turn AI text into typed Python objects |
| 7.2 | [Guardrails](07-reliable-outputs/md/6_2_guardrails.md) | [6_2_guardrails.py](07-reliable-outputs/code/6_2_guardrails.py) | Check outputs with code and make the agent retry |

### Module 8: Advanced Crews

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 8.1 | [Hierarchical Process](08-advanced-crews/md/7_1_hierarchical_process.md) | [7_1_hierarchical_process.py](08-advanced-crews/code/7_1_hierarchical_process.py) | A custom manager that delegates, with a delegation log |
| 8.2 | [Memory in CrewAI](08-advanced-crews/md/7_2_memory.md) | [7_2_memory.py](08-advanced-crews/code/7_2_memory.py) | Remember and recall by meaning; crews that remember you |

### Module 9: Flows

| # | Topic | Code | You'll learn |
|---|---|---|---|
| 9.1 | [Flows in CrewAI](09-flows/md/8_1_flows_intro.md) | [8_1_flows_intro.py](09-flows/code/8_1_flows_intro.py) | `@start` / `@listen`; Crew vs Flow |
| 9.2 | [Routing & State](09-flows/md/8_2_routing_and_state.md) | [8_2_routing_and_state.py](09-flows/code/8_2_routing_and_state.py) | `@router`, typed state, `or_` |
| 9.3 | [Crews inside Flows](09-flows/md/8_3_crews_inside_flows.md) | [8_3_crews_inside_flows.py](09-flows/code/8_3_crews_inside_flows.py) | Crews as steps + a quality gate that loops |

### Module 10: Simple Patterns (problems & solutions)

Small, everyday problems, each solved with one pattern. Short scripts, no extras.

| # | Pattern | Code | The problem it solves |
|---|---|---|---|
| 9.1 | [Single Agent](10-simple-patterns/md/9_1_single_agent.md) | [9_1_single_agent.py](10-simple-patterns/code/9_1_single_agent.py) | Reply politely to an angry customer review |
| 9.2 | [Multi Agent (a relay)](10-simple-patterns/md/9_2_multi_agent.md) | [9_2_multi_agent.py](10-simple-patterns/code/9_2_multi_agent.py) | Turn messy meeting notes into a clean team email |
| 9.3 | [Parallel Agents](10-simple-patterns/md/9_3_parallel_agents.md) | [9_3_parallel_agents.py](10-simple-patterns/code/9_3_parallel_agents.py) | Get 3 expert opinions at once, then a go / no-go |
| 9.4 | [Human in the Loop (HITL)](10-simple-patterns/md/9_4_human_in_the_loop.md) | [9_4_human_in_the_loop.py](10-simple-patterns/code/9_4_human_in_the_loop.py) | Don't send a customer email until a person approves it |
| 9.5 | [Guardrails](10-simple-patterns/md/9_5_guardrails.md) | [9_5_guardrails.py](10-simple-patterns/code/9_5_guardrails.py) | Make sure a product description is short and shows the price |

```mermaid
flowchart LR
    Q{"What does<br/>your job need?"} -- "one skill" --> P1["9.1 Single agent"]
    Q -- "several skills, in order" --> P2["9.2 Multi agent"]
    Q -- "independent opinions" --> P3["9.3 Parallel agents"]
    Q -- "a person must approve" --> P4["9.4 Human in the loop"]
    Q -- "rules code can check" --> P5["9.5 Guardrails"]
```

---

## Quick start

```powershell
pip install uv
uv venv --python 3.13 .venv
uv pip install --python .venv\Scripts\python.exe crewai crewai-tools langchain-community wikipedia requests mlflow
```

Then add your key to `settings.config` in the repo root and run the check:

```text
NVDIA_API_KEY='nvapi-...'
```

```powershell
.venv\Scripts\python 00-getting-started\code\0_1_check_setup.py
```

Full details: [0.1 Setup & LLM Keys](00-getting-started/md/0_1_setup_and_keys.md).

---

## MLflow Tracing (Observability)

All **29 high- and medium-priority scripts** in this repo include their own self-contained **MLflow Tracing** block (`mlflow.crewai.autolog()`), pre-configured to log to:

- **Tracking URI:** `http://localhost:5000/`
- **Experiment:** `crewai-masterclass`

Every time you run one of those scripts, MLflow automatically records the full execution tree (agents, tasks, prompts, tool calls, retries, delegation, and timing).

### 1. Start the local MLflow server

In a separate terminal (from the repo root), start MLflow on port `5000`:

```powershell
.venv\Scripts\mlflow server --host 127.0.0.1 --port 5000
```

Leave it running while you execute scripts.

### 2. Run any traced script

Run any of the instrumented scripts as usual—no extra flags required. Great ones to try first:

```powershell
# Flow + routing loop + nested Crews
.venv\Scripts\python 09-flows\code\8_3_crews_inside_flows.py "Python tips"

# Hierarchical manager delegating to 3 specialists
.venv\Scripts\python 08-advanced-crews\code\7_1_hierarchical_process.py

# Parallel tasks overlapping on a Gantt timeline
.venv\Scripts\python 05-running-crews\code\4_3_agents_in_parallel.py "electric cars"

# Guardrail failures + automatic retry with feedback
.venv\Scripts\python 07-reliable-outputs\code\6_2_guardrails.py

# Memory remember/recall across two Crew runs
.venv\Scripts\python 08-advanced-crews\code\7_2_memory.py

# RAG tool-calling agent (local Ollama + Qdrant)
.venv\Scripts\python 11-rag-with-crewai\code\03_chat_with_rag.py --question "What laptops do you have in stock?"
```

<details>
<summary><strong>Full list of all 29 traced scripts (High &amp; Medium priority)</strong></summary>

**High priority (14 scripts — Flows, delegation, memory, guardrails, parallelism, RAG):**
- `09-flows/code/8_2_routing_and_state.py`, `09-flows/code/8_3_crews_inside_flows.py`, `12-basic-examples/code/10_flow.py`
- `04-crewai-basics/code/3_4_process_types.py`, `08-advanced-crews/code/7_1_hierarchical_process.py`, `12-basic-examples/code/07_hierarchical.py`
- `08-advanced-crews/code/7_2_memory.py`
- `07-reliable-outputs/code/6_2_guardrails.py`, `10-simple-patterns/code/9_5_guardrails.py`, `12-basic-examples/code/06_guardrail.py`
- `05-running-crews/code/4_3_agents_in_parallel.py`, `05-running-crews/code/4_4_async_crews.py`, `10-simple-patterns/code/9_3_parallel_agents.py`
- `11-rag-with-crewai/code/03_chat_with_rag.py`

**Medium priority (15 scripts — multi-agent relays, tools, batch kickoffs, HITL, metrics):**
- `02-multi-agent-thinking/code/2_1_why_multi_agent.py`, `02-multi-agent-thinking/code/2_2_newsletter_pipeline.py`, `05-running-crews/code/4_2_agents_in_sequence.py`, `10-simple-patterns/code/9_2_multi_agent.py`
- `04-crewai-basics/code/3_3_crewai_components.py`, `06-tools/code/5_1_types_of_tools.py`, `06-tools/code/5_2_out_of_the_box_tools.py`, `06-tools/code/5_3_third_party_tools.py`, `06-tools/code/5_4_custom_tools.py`, `12-basic-examples/code/04_custom_tool.py`, `13-simple-crew-agent/code/main.py`
- `05-running-crews/code/4_1_kickoff_types.py`, `12-basic-examples/code/09_kickoff_for_each.py`, `10-simple-patterns/code/9_4_human_in_the_loop.py`, `12-basic-examples/code/08_llm_metrics.py`

</details>

### 3. Open the Traces UI

1. Open **[http://localhost:5000/](http://localhost:5000/)** in your browser.
2. Click the **`crewai-masterclass`** experiment in the left sidebar.
3. Switch to the **Traces** tab.
4. Click any row (trace) to open the **Trace Tree**, **Timeline (Gantt)**, and **Inputs / Outputs** inspector.

### 4. What's inside a trace & how to read it

Each trace is a **tree of spans**—every span is one step in your program's run:

| Span / Field | What it represents | What to check |
|---|---|---|
| **Root (`Flow` / `Crew.kickoff`)** | The entire run from start to finish | Total wall-clock time, final status (`OK` vs `ERROR`), overall inputs and final output |
| **`Task` spans** | Each CrewAI `Task` executed | Order of execution, how prior task output (`context=[...]`) was injected into the next task |
| **`Agent` spans** | One agent's work on a task | Which role ran, how many think/act iterations it took |
| **`LLM` spans** | Every individual model call | Exact **system + user prompt** CrewAI built, raw model response, **latency**, and **token counts** (prompt / completion / total) |
| **`Tool` spans** | Every tool invocation (`@tool`, `BaseTool`, or built-in delegation tools) | Exact **arguments** the agent chose to pass and the **result** returned back to the agent |
| **Timeline / Gantt view** | Horizontal bars showing start and end times | Spot bottlenecks (slowest LLM call) and confirm parallel tasks (`4_3`, `9_3`, `4_4`) actually overlap |

#### What to look for in specific patterns
- **Flows & routing (`8_2`, `8_3`, `10_flow`):** Expand the root Flow span to see each `@start` / `@router` / `@listen` step and how many times a `"revise"` loop re-ran the writing Crew.
- **Hierarchical crews (`3_4`, `7_1`, `07_hierarchical`):** Look for `"Delegate work to coworker"` tool spans under the manager agent—you can see how the manager broke down the brief and how many extra LLM calls coordination cost.
- **Guardrails (`6_2`, `9_5`, `06_guardrail`):** You'll see multiple `LLM` spans inside the same `Task`—inspect the prompt of attempt #2 to see the exact guardrail feedback CrewAI injected.
- **Parallel & async (`4_3`, `4_4`, `9_3`):** Switch to the **Timeline** view to see `async_execution=True` tasks running side by side and the final judge/summary task starting only after both finish.
- **Memory (`7_2`):** Notice the extra hidden LLM/memory spans before and after each task where CrewAI extracts facts, saves them, and recalls them into Run 2's prompt.
- **RAG (`03_chat_with_rag.py`):** Open the `product_catalog_search` **Tool** span to see the exact query sent to Qdrant and the retrieved product chunks, then compare them with the following **LLM** span to verify the answer is grounded in retrieved data.

---

## More in this repo

| Where | What |
|---|---|
| [12-basic-examples/code/](12-basic-examples/md/basic-examples.md) | 10 quick single-file examples, including an **LLM metrics** script (tokens, timing, speed) |
| [13-simple-crew-agent/code/](13-simple-crew-agent/md/simple-crew-agent.md) | A complete small project: an agent that researches a country and writes a Markdown fact sheet |
| [crew-ai.md](crew-ai.md) | Installation notes and the topic checklist |
| [11-rag-with-crewai/](11-rag-with-crewai/md/rag-building.md) | Build a RAG pipeline (Postgres + Qdrant + local Ollama), with scripts in [11-rag-with-crewai/code/](11-rag-with-crewai/code/) |
| [tutorials/](tutorials/README.md) | Multi-agent CrewAI + MCP Question-Answering project (PostgreSQL, Websites, PDFs, MinIO, Elasticsearch) with its own MLflow experiment (`Tinitiate-MCP-PostgreSQL-MinIO-QA`) |

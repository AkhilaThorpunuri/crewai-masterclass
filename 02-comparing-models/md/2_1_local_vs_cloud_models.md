# 3.1 Comparing Models: Local (Ollama) vs. Cloud APIs

[🏠 Home](../../README.md) · [⬅ 2.4 CrewAI vs Chatbots](../../06-flows-and-multi-agent/md/6_4_crewai_vs_chatbots.md) · [3.2 Cost vs. Quality vs. Privacy ➡](../../02-comparing-models/md/2_2_cost_quality_privacy.md)

> **Module 3 · Comparing Models** · 💻 Code: [3_1_local_vs_cloud_models.py](../../02-comparing-models/code/2_1_local_vs_cloud_models.py)

## In one sentence

Run the **exact same crew** on a free local **Ollama** model and then on **any Cloud LLM API** (Gemini, Claude, OpenAI, Groq, OpenRouter, or NVIDIA), and compare how reliably each one calls tools and follows strict instructions.

## Why compare models on the same crew?

Switching the LLM in CrewAI is a one-line change, but the difference in agent behavior can be huge:

```mermaid
flowchart LR
    C["🤖 Same Crew<br/>Researcher + Tool -> Writer"] --> O["🏠 Ollama (local)<br/>Free · Private · Offline"]
    C --> CL["☁️ Cloud LLM API<br/>Gemini · Claude · OpenAI · Groq · OpenRouter · NVIDIA"]
    O --> S["📊 Side-by-side scorecard<br/>Tool called? · Format followed? · Quality · Time"]
    CL --> S
```

In [3_1_local_vs_cloud_models.py](../../02-comparing-models/code/2_1_local_vs_cloud_models.py), both models run the **exact same 2-agent crew**:

1. **Policy Researcher** — must call the `Shipping Policy Lookup` tool to get exact figures (`$75`, `3-5` business days, `30 days`).
2. **Customer Support Writer** — must reply in **exact format**:
   - **Exactly 3 bullets** starting with `- `
   - Include all 3 exact facts (`$75`, `3-5`, `30`)
   - Stay **under 60 words**

## Supported Cloud API keys

The script automatically picks the first real API key found in `settings.config` (or environment variables):

| Provider | Key name(s) | Default model |
|---|---|---|
| **Claude (Anthropic)** | `ANTHROPIC_API_KEY` | `anthropic/claude-haiku-4-5` |
| **OpenAI** | `OPENAI_API_KEY` | `gpt-4o-mini` |
| **Google Gemini** | `GEMINI_API_KEY` / `GOOGLE_API_KEY` | `gemini/gemini-3.5-flash-lite` |
| **Groq** | `GROQ_API_KEY` | `llama-3.3-70b-versatile` |
| **OpenRouter** | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct:free` |
| **NVIDIA NIM** | `NVIDIA_API_KEY` / `NVDIA_API_KEY` | `nvidia/nemotron-3.5-super-vl-120b-a12b` |

## What to watch for

| Check | Small local Ollama model (e.g. `llama3.2:3b`) | Cloud API model (Gemini, Claude, OpenAI, etc.) |
|---|---|---|
| **Tool reliability** | Sometimes skips the tool, passes malformed args, or adds unrequested details | Calls the tool cleanly on the first try |
| **Instruction following** | May output extra bullets, add quotes/intros, or exceed the word cap | Consistently hits exact bullet count and word limit |
| **Speed & quality** | Runs on your local CPU/GPU (typically slower on laptops) | Fast hosted inference with crisp, grounded answers |

## Run it

1. Make sure Ollama is running locally with a small model pulled:
   ```powershell
   ollama pull llama3.2:3b
   ```
2. Add any real cloud API key to `settings.config` in the repo root (for example, Gemini, Claude, OpenAI, Groq, OpenRouter, or NVIDIA):
   ```text
   GEMINI_API_KEY='your-key-here'
   # or ANTHROPIC_API_KEY / OPENAI_API_KEY / GROQ_API_KEY / OPENROUTER_API_KEY / NVIDIA_API_KEY
   ```
   > **Note for Claude users:** Claude Pro / Max web logins ("Claude OAuth") do not work in CrewAI—you need an API key from `console.anthropic.com`.
3. Run the comparison script:
   ```powershell
   .venv\Scripts\python 03-comparing-models\basic\code\3_1_local_vs_cloud_models.py
   ```

## Sample scorecard output

```text
===== SIDE-BY-SIDE COMPARISON =====

Provider           Time  Tool used?   3 bullets?   <60 words?   Exact facts?
----------------------------------------------------------------------------
Ollama (local)    14.5s  PASS (yes)   PASS (3)     PASS (49)    PASS (yes)
Gemini (API)       2.4s  PASS (yes)   PASS (3)     PASS (38)    PASS (yes)
```

*(If your local MLflow server is running at `http://localhost:5000/`, both runs are also traced under the **`crewai-masterclass`** experiment so you can inspect the exact tool calls and prompts side by side. If the MLflow server isn't running, the script prints a warning with the start command and continues normally.)*

## Try it yourself

- Swap `OLLAMA_MODEL='llama3.1:latest'` in `settings.config` and re-run—does the larger 8B local model follow the 3-bullet rule better than `llama3.2:3b`?
- Swap between two cloud providers (e.g., Gemini vs. Groq or Claude) in `settings.config` and compare speed and wording.

---

[🏠 Home](../../README.md) · [⬅ 2.4 CrewAI vs Chatbots](../../06-flows-and-multi-agent/md/6_4_crewai_vs_chatbots.md) · [3.2 Cost vs. Quality vs. Privacy ➡](../../02-comparing-models/md/2_2_cost_quality_privacy.md)

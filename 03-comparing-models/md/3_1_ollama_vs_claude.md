# 3.1 Comparing Models: Ollama vs. Claude

[🏠 Home](../../README.md) · [⬅ 2.4 CrewAI vs Chatbots](../../02-multi-agent-thinking/md/2_4_crewai_vs_chatbots.md) · [3.2 Cost vs. Quality vs. Privacy ➡](3_2_cost_quality_privacy.md)

> **Module 3 · Comparing Models** · 💻 Code: [3_1_ollama_vs_claude.py](../code/3_1_ollama_vs_claude.py)

## In one sentence

Run the **exact same crew** on a free local **Ollama** model and then on **Claude**, and compare how reliably each one calls tools and follows strict instructions.

## Why compare models on the same crew?

Switching the LLM in CrewAI is a one-line change, but the difference in agent behavior can be huge:

```mermaid
flowchart LR
    C["🤖 Same Crew<br/>Researcher + Tool -> Writer"] --> O["🏠 Ollama (local)<br/>Free · Private · Faster setup"]
    C --> CL["☁️ Claude (API)<br/>Paid · Reliable tools · Strict formatting"]
    O --> S["📊 Side-by-side scorecard<br/>Tool called? · Format followed? · Quality · Time"]
    CL --> S
```

In [3_1_ollama_vs_claude.py](../code/3_1_ollama_vs_claude.py), both models run the **exact same 2-agent crew**:

1. **Policy Researcher** — must call the `Shipping Policy Lookup` tool to get exact figures (`$75`, `3-5` business days, `30 days`).
2. **Customer Support Writer** — must reply in **exact format**:
   - **Exactly 3 bullets** starting with `- `
   - Include all 3 exact facts (`$75`, `3-5`, `30`)
   - Stay **under 60 words**

## What to watch for

| Check | Small local Ollama model (e.g. `llama3.2:3b`) | Claude (e.g. Haiku / Sonnet) |
|---|---|---|
| **Tool reliability** | Sometimes skips the tool, passes malformed args, or hallucinates figures | Calls the tool cleanly on the first try |
| **Instruction following** | May output 4 bullets, add an intro paragraph, or exceed the word cap | Consistently hits exact bullet count and word limit |
| **Answer quality** | Good for simple tasks; can wobble on multi-step prompts | Crisp, accurate, and follows constraints tightly |

## Run it

1. Make sure Ollama is running locally with a small model pulled:
   ```powershell
   ollama pull llama3.2:3b
   ```
2. *(Optional, for the Claude comparison)* Add your Anthropic API key to `settings.config` in the repo root (get one at <https://console.anthropic.com>):
   ```text
   ANTHROPIC_API_KEY='sk-ant-...'
   ```
   > **Note:** Claude Pro / Max web logins ("Claude OAuth") do not work in CrewAI—you need an API key from `console.anthropic.com`.
3. Run the comparison script:
   ```powershell
   .venv\Scripts\python 03-comparing-models\code\3_1_ollama_vs_claude.py
   ```

## Sample scorecard output

```text
===== SIDE-BY-SIDE COMPARISON =====

Provider           Time  Tool used?   3 bullets?   <60 words?   Exact facts?
----------------------------------------------------------------------------
Ollama (local)    14.5s  PASS (yes)   PASS (3)     PASS (49)    PASS (yes)
Claude (API)       1.9s  PASS (yes)   PASS (3)     PASS (38)    PASS (yes)
```

*(If your local MLflow server is running at `http://localhost:5000/`, both runs are also traced under the `crewai-masterclass` experiment so you can inspect the exact tool calls and prompts side by side.)*

## Wait — did we train Ollama to know our shipping policy?

**No.** Running this script only performs **inference** (using an already-trained model), never training:

1. **Pre-trained weights (done once by Meta):** When you pulled `llama3.2:3b` with Ollama, you downloaded a finished ~2 GB model that already understands English and instructions. No training happens on your machine.
2. **Where the exact numbers (`$75`, `3-5 business days`, `30 days`) came from:** The model did **not** memorize them during training. Agent 1 (**Policy Researcher**) called the Python tool `lookup_shipping_policy`, got those exact figures at runtime, and CrewAI passed them into Agent 2's prompt via `context=[research_task]`. Ollama simply read the facts from the prompt and formatted them into 3 bullets.
3. **Watch for small extrapolations (hallucinations):** A small local model like `llama3.2:3b` may occasionally add extra details that were *not* in the tool output (for example, *"provided the item is in its original condition"*) using its general pre-trained knowledge of typical store policies. Comparing outputs against the tool's exact response is a great way to spot how closely each model sticks to the provided facts.

## Try it yourself

- Swap `OLLAMA_MODEL='llama3.1:latest'` in `settings.config` and re-run—does the larger 8B local model follow the 3-bullet rule better than `llama3.2:3b`?
- Try `CLAUDE_MODEL='anthropic/claude-sonnet-4-5'` vs `anthropic/claude-haiku-4-5` and compare speed vs. quality.

---

[🏠 Home](../../README.md) · [⬅ 2.4 CrewAI vs Chatbots](../../02-multi-agent-thinking/md/2_4_crewai_vs_chatbots.md) · [3.2 Cost vs. Quality vs. Privacy ➡](3_2_cost_quality_privacy.md)

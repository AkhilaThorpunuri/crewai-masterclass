# 3.2 Trade-offs: Cost vs. Quality vs. Privacy

[🏠 Home](../../README.md) · [⬅ 3.1 Local vs. Cloud Models](../../02-comparing-models/md/2_1_local_vs_cloud_models.md) · [4.1 CrewAI: What Is It? ➡](../../01-crewai-foundations/md/1_1_what_is_crewai.md)

> **Module 3 · Comparing Models** · 💻 Code: [3_1_local_vs_cloud_models.py](../../02-comparing-models/code/2_1_local_vs_cloud_models.py)

## In one sentence

Every model choice is a balance between **cost**, **quality (especially tool & multi-step reliability)**, and **privacy**—there is no single "best" model for every job.

## Ollama (local) vs. Claude (cloud API)

| Dimension | **Ollama (local)** | **Claude (online API)** |
|---|---|---|
| **What it is** | Free open-weight models (`llama3.2:3b`, `llama3.1`, `qwen3`) running on your own machine | Anthropic's hosted models (`Haiku`, `Sonnet`) accessed over HTTPS |
| **Cost** | **\$0** (uses your local CPU/GPU) | **Pay per token** (Haiku is cheapest; Sonnet costs more for deeper reasoning) |
| **Privacy** | **100% private** — prompts and company data never leave your machine | Data is sent to Anthropic's API servers |
| **Tool & multi-agent quality** | Great for learning and simple tasks; smaller models can struggle with complex tools or strict formatting | Very reliable at tool calling, planning, delegation, and strict instructions |
| **Offline support** | Works completely offline | Requires internet access |

## The 3-way trade-off

```mermaid
flowchart TD
    Q{"What matters most<br/>for this crew?"}
    Q -- "Zero cost / learning /<br/>strict data privacy" --> O["🏠 Ollama (local)<br/>e.g. llama3.2:3b, llama3.1"]
    Q -- "Fast, cheap production<br/>with reliable tools" --> H["⚡ Claude Haiku<br/>Best speed-to-cost ratio"]
    Q -- "Complex planning,<br/>delegation, or judging" --> S["🧠 Claude Sonnet<br/>Highest reasoning quality"]
```

## Which model for what?

| Goal | Recommended choice |
|---|---|
| Learning CrewAI & experimenting for free | **Ollama** (`llama3.2:3b` or `llama3.1`) |
| Sensitive / private local data or offline apps | **Ollama** (see [11-rag-with-crewai](../../04-knowledge-rag-memory/md/4_2_rag_with_crewai.md)) |
| Reliable tool use, structured outputs, everyday apps | **Claude Haiku** |
| Hard reasoning, hierarchical manager agents, or LLM-as-a-Judge | **Claude Sonnet** |

> **Important: Claude OAuth vs. API keys**
> Logging in with a Claude Pro or Max subscription only works in Anthropic's own apps (`claude.ai` and Claude Code). It cannot be used inside CrewAI. To call Claude from CrewAI, generate an **API key** at <https://console.anthropic.com> (billed separately per token).

## Key takeaways

- **Start local with Ollama** while learning and iterating—it's free and private.
- **Test on Claude** when your crew relies heavily on tools, strict formats, or multi-agent delegation.
- CrewAI lets you assign **different LLMs to different agents** in the same crew (e.g., a stronger model for planning and a cheaper/local model for simple drafting).

---

[🏠 Home](../../README.md) · [⬅ 3.1 Local vs. Cloud Models](../../02-comparing-models/md/2_1_local_vs_cloud_models.md) · [4.1 CrewAI: What Is It? ➡](../../01-crewai-foundations/md/1_1_what_is_crewai.md)

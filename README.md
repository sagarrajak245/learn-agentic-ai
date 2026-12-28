<div align="center">

# 🧭 Learn Agentic AI

*From your first LangGraph node to a production-grade agent, one small runnable file at a time.*

**An open, chapter-by-chapter course on building AI agents that survive the real world.**

Short theory, tiny commented scripts, things to break on purpose, and one mini-project per chapter.
The scripts run without an API key.

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-1C3C3C)
![Chapters](https://img.shields.io/badge/chapters-17%20of%2018%20ready-orange)
![API key](https://img.shields.io/badge/API%20key-optional-brightgreen)

[**Start in 5 minutes →**](#quick-start) · [Chapters](#chapters) · [How to study](#how-to-study) · [Contributing](#contributing)

</div>

## 💡 Why this repo

Getting an agent to work once is easy. The harder questions come later:

- What happens when a node fails halfway, the server restarts, or the user comes back tomorrow?
- What stops a confused supervisor from looping, and billing you, forever?
- Did that prompt change make the agent better or worse?
- What is this agent *allowed* to do, and on whose behalf?

This course works through those questions in order. Each idea gets the smallest piece of code that shows it,
then a mini-project that combines the ideas.

**Who it is for:** developers who know basic Python and have called an LLM at least once. If you already build agents,
use it as a structured refresher.

## 🚦 Project status

This is a work in progress. **Chapters 1 to 17 are complete.** Chapter 18 has an outline of sub-topics, but no theory or
code yet. The [chapter table](#chapters) shows what is ready.

<a id="quick-start"></a>

## 🚀 Quick start

You need [Python 3.11](https://www.python.org/downloads/) and [Git](https://git-scm.com/).

**1. Get the code**

```bash
git clone https://github.com/sagarrajak245/learn-agentic-ai.git
cd learn-agentic-ai
```

**2. Create a virtual environment and install**

macOS / Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**3. Run your first graph**

```bash
python chapters/01-langgraph-fundamentals/topics/01_state_and_nodes.py
```

You should see:

```text
{'name': 'Sagar', 'greeting': 'Hello, Sagar!'}
```

**4. (Optional) Use a real model**

Without a key, scripts use canned replies, so you can still follow the flow. To get real answers, create a key in the
[Groq console](https://console.groq.com/keys), copy `.env.example` to `.env`, and fill in one line:

```bash
GROQ_API_KEY=your-key-here
```

The default model is `openai/gpt-oss-120b`; change `LLM_MODEL` to use another Groq model. The other keys in
`.env.example` are placeholders and are not used yet. `.env` is gitignored: never commit it.

<a id="chapters"></a>

## 📚 Chapters

Follow them in order; later chapters build on earlier ones. ✅ ready · 📝 outline only

| # | Chapter | What you will learn | Mini-project | Status |
|---|---|---|---|---|
| | **Foundations** | | | |
| 1 | [LangGraph fundamentals](chapters/01-langgraph-fundamentals/README.md) | State, nodes, edges, routing, reducers, loops | [Support-ticket triage](chapters/01-langgraph-fundamentals/project/ticket_triage.py) | ✅ |
| 2 | [Orchestration patterns](chapters/02-orchestration-patterns/README.md) | Router, parallel, supervisor, evaluator-optimizer, planner, subgraphs, streaming | [Research brief](chapters/02-orchestration-patterns/project/research_brief.py) | ✅ |
| 3 | [Persistence and human-in-the-loop](chapters/03-persistence-and-human-in-the-loop/README.md) | Checkpoints, interrupts, approval, resuming after a crash | [Crash-proof refund agent](chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py) | ✅ |
| | **Context, memory and tools** | | | |
| 4 | [Context engineering](chapters/04-context-engineering/README.md) | Context windows, summarization, token budgets | [Long support chat, three strategies compared](chapters/04-context-engineering/project/long_support_chat.py) | ✅ |
| 5 | [Memory systems](chapters/05-memory-systems/README.md) | Short-term, long-term, episodic, semantic and procedural memory | [Support agent that remembers customers](chapters/05-memory-systems/project/support_agent.py) | ✅ |
| 6 | [Tool calling and MCP](chapters/06-tool-calling-and-mcp/README.md) | Schemas, validation, permissions, MCP clients and servers | [Shop agent with its own MCP server](chapters/06-tool-calling-and-mcp/project/agent.py) | ✅ |
| 7 | [Multi-agent systems](chapters/07-multi-agent-systems/README.md) | Handoffs, shared state vs messages, A2A vs MCP | [Claims team with contracts, one budget and one trace](chapters/07-multi-agent-systems/project/claims_team.py) | ✅ |
| | **Measuring agents** | | | |
| 8 | [Evaluation](chapters/08-evaluation/README.md) | Golden datasets, regression tests, LLM-as-a-judge | [Eval harness with a release gate](chapters/08-evaluation/project/run_evals.py) | ✅ |
| 9 | [Monitoring](chapters/09-monitoring/README.md) | P50/P95/P99 latency, cost per task, failure rates | [Agent recorder, dashboard and alerts](chapters/09-monitoring/project/dashboard.py) | ✅ |
| 10 | [Observability and tracing](chapters/10-observability-tracing/README.md) | Traces, runs, token usage, Langfuse | [Tracer and trace viewer for a buggy agent](chapters/10-observability-tracing/project/trace_viewer.py) | ✅ |
| | **Securing agents** | | | |
| 11 | [Security and guardrails](chapters/11-security-guardrails/README.md) | Prompt injection, data exfiltration, PII, honeytokens | [Attack lab for your own agent](chapters/11-security-guardrails/project/attack_lab.py) | ✅ |
| 12 | [Identity, authorization and governance](chapters/12-identity-authz-governance/README.md) | Delegation, least privilege, audit, kill switch | [Control centre with a kill switch](chapters/12-identity-authz-governance/project/control.py) | ✅ |
| | **Running in production** | | | |
| 13 | [Token economics](chapters/13-token-economics/README.md) | Where tokens go, caching, model routing, budgets | [Cost lab with a budget](chapters/13-token-economics/project/cost_lab.py) | ✅ |
| 14 | [Reliable execution](chapters/14-reliable-execution/README.md) | Idempotency, retries, queues, outbox, saga | [Refund jobs that survive a crash](chapters/14-reliable-execution/project/demo.py) | ✅ |
| 15 | [LLMOps](chapters/15-llmops-release-and-resilience/README.md) | Prompt versioning, eval-gated CI, rollback, failover | [Release pipeline with a canary](chapters/15-llmops-release-and-resilience/project/pipeline.py) | ✅ |
| 16 | [Docker, CI/CD and deployment](chapters/16-docker-ci-cd-deployment/README.md) | Images, compose, pipelines, safe deploys | [A deployment that survives accidents](chapters/16-docker-ci-cd-deployment/project/demo.py) | ✅ |
| | **Capstones** | | | |
| 17 | [Build your own harness](chapters/17-build-your-harness/README.md) | Agent loop, tool registry, permissions, context, hooks, resume | [Your own harness, and what breaks without each part](chapters/17-build-your-harness/project/evals.py) | ✅ |
| 18 | [Recursive loop agent](chapters/18-recursive-loop-agent/README.md) | Self-critique, re-planning, loop safety | | 📝 |

## 🔍 A taste: the chapter 2 project

`research_brief.py` combines five orchestration patterns in one graph:

```mermaid
flowchart LR
    S([START]) --> P[planner]
    P -->|Send| R1[researcher 1]
    P -->|Send| R2[researcher 2]
    P -->|Send| R3[researcher 3]
    R1 --> W[writer]
    R2 --> W
    R3 --> W
    W --> E{evaluator}
    E -->|fail: retry with feedback| W
    E -->|pass, or out of retries| F([END])
```

```bash
python chapters/02-orchestration-patterns/project/research_brief.py
```

The first draft normally fails the check on purpose, so you can watch the feedback loop repair it.

<a id="how-to-study"></a>

## 🧠 How to study a chapter

Every finished chapter has the same shape:

```text
chapters/02-orchestration-patterns/
├── README.md     1. theory, when to use what, sourced examples, links, self-check
├── topics/       2. one small script per concept, numbered in reading order
└── project/      3. one mini-project that combines them
```

1. **Read the chapter README** (about 10 minutes).
2. **Run each file in `topics/`, then read it.** Each opens with a `FUNDAMENTALS` comment: the concept, why it matters
   and what to read next.
3. **Do the `BREAK IT` experiment** at the bottom of each topic file. Predict the result first, then run it. This is
   where most of the learning happens. Use `git restore <file>` to undo your changes.
4. **Run the project** and try its `EXTENSIONS`.
5. **Answer the self-check questions** without looking back.

## 📏 What to expect from the content

- **Runnable.** Scripts for finished chapters are run before they are merged, and work offline with fake replies.
- **Sourced.** Claims about how companies use a pattern link to a source. When none was found, the chapter says so.
- **Plain language.** Comments explain the reason, not only the syntax.
- **Not a library.** The code is written to be read. Take the ideas, not the files, into production.

## 🗺️ Roadmap

- **Now:** Level 1, the 18 chapters above.
- **Next:** Level 2, intermediate exercises on a production-style FastAPI backend.

## 🩺 Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'langgraph'` | The virtual environment is not active. Repeat the activate command from step 2. |
| Replies look like `[fake-llm reply to: ...]` | No `GROQ_API_KEY` was found. Put `.env` in the repo root, next to this README. |
| PowerShell refuses to run `Activate.ps1` | Skip activation and call `.venv\Scripts\python.exe <file>` directly. |
| Groq returns a 429 error | You hit a rate limit, per minute or per day. Wait and retry, or run offline: leave `GROQ_API_KEY=` empty in `.env`. |

<a id="contributing"></a>

## 🤝 Contributing

Corrections, clearer explanations and better sources are welcome. Open an issue first for anything large, such as a new chapter.

1. Fork the repo and branch from `development`: `git checkout -b feature/short-name development`
2. Keep to the chapter format above. New scripts must run without an API key.
3. Run every script you touched, and never commit `.env`.
4. Open a pull request into `development`.

`main` holds released chapters. Work flows `feature/*` → `development` → `main`.

## 📄 License

[MIT](LICENSE). Use it, share it, teach with it.

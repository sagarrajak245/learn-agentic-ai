# Chapter 2 - Orchestration patterns

**Goal:** know the standard ways to arrange LLM steps (router, supervisor, parallel, evaluator-optimizer,
planner-executor), when each one is worth its cost, and how subgraphs and streaming make them manageable.

## How to use this chapter (about 50 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..07` in order. Each file: FUNDAMENTALS comment -> tiny commented code -> **BREAK IT**.
3. Run `project/research_brief.py` (it uses five of the patterns together) and watch the progress events.
4. Answer the self-check questions.

Run from the level-1 folder: `.venv\Scripts\python.exe chapters\02-orchestration-patterns\topics\01_router_command.py`
Everything runs offline with fake replies if `GROQ_API_KEY` is empty; with a key it uses `openai/gpt-oss-120b` on Groq.

## Theory

### The pattern menu (pick the simplest that fits)
| Pattern | One-line idea | Use when | Cost / risk |
|---|---|---|---|
| Sequential (ch 1) | fixed steps, each feeds the next | task splits cleanly | lowest; no flexibility |
| **Router** | classify, then send to the right specialist/model | inputs differ a lot; cheap-vs-strong model split | one extra cheap call; misroutes |
| **Parallel** | independent work at the same time, then merge | subtasks do not depend on each other | cost x N; rate limits; random order |
| **Orchestrator-worker** (`Send`) | planner decides subtasks at run time, workers do them | you cannot list the subtasks in advance | planner quality decides everything |
| **Supervisor** | one coordinator picks who works next, loops | several specialists, order depends on results | extra call per hop; needs a step cap |
| **Evaluator-optimizer** | generate -> judge -> retry with feedback | clear acceptance criteria, quality improves with a second look | multiplies calls; cap attempts |
| **Planner-executor** | plan first, then run steps one by one | long tasks; you want a visible, approvable plan | bad plan wastes the run |

Anthropic's guidance still applies: **start with the simplest workflow, add structure only when it measurably helps.**
Each extra agent or loop adds latency, tokens and new ways to fail.

### Two ways to route
- **Conditional edge + router function** (chapter 1): decision lives outside the node.
- **`Command(update=..., goto=...)`**: the node updates state and picks the next node in one return.
- **`Send`**: fan out to MANY workers in parallel, each with its own input.

### Subgraphs
A compiled graph used as a node. Gives reuse and isolation. Shared key names between parent and child state flow
automatically; different schemas need a small wrapper node. Stream with `subgraphs=True` to see inside.

### Streaming
`values` (full state), `updates` (per-node changes), `custom` (your own events via `get_stream_writer`),
`messages` (LLM tokens). Request several at once as a list.

### In production (sourced)
- **Anthropic's multi-agent research system** is an orchestrator-worker design: workers with separate context windows
  explore in parallel. Anthropic reports it helps on complex research tasks, at a higher token cost - the trade-off in the table above.
- **LinkedIn's AI recruiter** is described by LangChain as a hierarchical multi-agent system on LangGraph (supervisor-style layering).
- **Microsoft** documents sequential, concurrent (fan-out/fan-in), handoff, group-chat and manager ("Magentic") orchestrations
  as standard patterns in its Agent Framework.
I only cite what these pages state; I did not find a primary source for Spotify or GitHub agent internals.

## Resources
**Official docs**
- Workflows and agents (all five patterns in LangGraph) - https://docs.langchain.com/oss/python/langgraph/workflows-agents
- Graph API overview - https://docs.langchain.com/oss/python/langgraph/graph-api
- Subgraphs - https://docs.langchain.com/oss/python/langgraph/use-subgraphs
- Streaming - https://docs.langchain.com/oss/python/langgraph/streaming
- LangChain multi-agent router - https://docs.langchain.com/oss/python/langchain/multi-agent/router

**Concepts and architecture**
- Anthropic, *Building effective agents* - https://www.anthropic.com/engineering/building-effective-agents
- Anthropic, *How we built our multi-agent research system* - https://www.anthropic.com/research/multi-agent-research-system
- Microsoft, *AI agent orchestration patterns* - https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns
- Microsoft Agent Framework, workflow orchestrations - https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/

## Files
| File | Pattern |
|---|---|
| `topics/01_router_command.py` | router via `Command` (cheap vs strong model) |
| `topics/02_parallel_fanout.py` | static fan-out/fan-in and dynamic `Send` map-reduce |
| `topics/03_supervisor.py` | supervisor + workers, allow-list, step cap |
| `topics/04_evaluator_optimizer.py` | generate -> judge -> retry |
| `topics/05_planner_executor.py` | plan, execute step by step, finalize |
| `topics/06_subgraphs.py` | graph-as-node, shared vs private keys, `subgraphs=True` |
| `topics/07_streaming_modes.py` | values / updates / custom / messages |
| `project/research_brief.py` | planner + parallel researchers + evaluator loop + progress stream |

## Findings from building this chapter (verified by running)
- A `Command(goto="missing_node")` does NOT raise: LangGraph logs a warning and the run ends early. Test every branch.
- Parallel `Send` workers writing one key without a reducer raise `InvalidUpdateError` - a good, loud failure.
- Reasoning models (gpt-oss) stream many empty `messages` chunks before the answer; filter empty ones in a UI.

## Self-check
1. When do you need `Send` instead of two plain edges out of `START`?
2. Why must a supervisor have a step cap and an allow-list for the LLM's answer?
3. A loop ends after 3 attempts. How does the caller know whether the answer actually passed?
4. Parent and child graph share no state keys. What do you have to write?

## Status
Done: theory, 7 topic scripts, 1 project. All run offline; routing, supervisor, evaluator, planner, streaming and the project also verified live on Groq.

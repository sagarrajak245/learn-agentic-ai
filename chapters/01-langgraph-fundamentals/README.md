# Chapter 1 - LangGraph fundamentals

**Goal:** understand what a LangGraph graph is made of (state, nodes, edges, routing, reducers, loops), why you
would pick it over plain LangChain, and be able to build a small looping, routing workflow yourself.

## How to use this chapter (about 40 min)
1. Read the theory below (10 min) and skim 1-2 linked resources.
2. Run and read the files in `topics/` in order. Each starts with a "FUNDAMENTALS" comment, then tiny commented code.
   Do the **BREAK IT** line at the bottom of every file - that is where the learning sticks.
3. Read and run `project/ticket_triage.py`, then try its EXTENSIONS.
4. Answer the self-check questions without looking.

Run from the level-1 folder with the venv: `.venv\Scripts\python.exe chapters\01-langgraph-fundamentals\topics\01_state_and_nodes.py`
Scripts run offline with fake replies if `GROQ_API_KEY` is empty; with a key they call `openai/gpt-oss-120b` on Groq.

## Theory

### What is LangGraph?
A runtime for **stateful, multi-step, looping** LLM workflows, modelled as a graph. You describe:
- **State** - a typed shared notebook (TypedDict / dataclass / Pydantic).
- **Nodes** - functions that read state and return a *partial update*.
- **Edges** - which node runs next. *Plain* edges always fire; *conditional* edges call a router function.
- **Reducers** - per-key merge rules (overwrite by default; append, max, etc. when you say so).

### LangChain vs LangGraph
| | LangChain | LangGraph |
|---|---|---|
| Think of it as | building blocks: models, prompts, tools, simple chains/agents | the engine that runs stateful workflows |
| Good for | straight pipelines, quick agents | loops, branching, human approval, long-running, resumable runs |
| Relationship | `create_agent` in LangChain v1 runs on LangGraph underneath | can be used alone, with or without LangChain parts |

Rule of thumb: pipelines -> LangChain; loops, branches, pause/resume, durability -> LangGraph.
Anthropic's advice applies too: use the **simplest thing that works**. A single well-prompted LLM call, or a fixed
workflow, beats a free-roaming agent when the task is predictable.

### Workflow vs agent (Anthropic's definition)
- **Workflow:** LLMs and tools orchestrated along *code-defined* paths. Predictable, auditable.
- **Agent:** the LLM decides its own steps and tool use, in a loop. Flexible, costlier, harder to test.
LangGraph can express both; most production systems are a workflow with small "agentic" pockets.

### Why graphs help in production (preview of chapters 2-3)
Because the structure is explicit, the runtime can **checkpoint** state after each step, **pause** for human approval,
**resume** after a crash, **stream** progress, and let you **trace** which node did what.

### In production (sourced)
LangChain's own case-study pages list these LangGraph users; details below are what those pages say, not independent audits:
- **Uber** - integrated LangGraph for large-scale code migrations in its developer platform.
- **LinkedIn** - a hierarchical multi-agent AI recruiter, and an internal SQL Bot that turns natural language into SQL.
- **Klarna** - a customer-support assistant built with LangGraph and LangSmith.
Treat extra numbers you see in blog posts (hours saved, share of chats handled) as unverified unless they link to a primary source.
I did not find a reliable primary source for a Spotify LangGraph agent, so none is claimed here.

## Resources
**Official docs**
- Graph API overview - https://docs.langchain.com/oss/python/langgraph/graph-api
- Define and update state (reducers) - https://docs.langchain.com/oss/python/langgraph/graph-api-state
- Sequences, branches, loops - https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow
- Runtime (supersteps, recursion limit) - https://docs.langchain.com/oss/python/langgraph/pregel
- Case studies - https://docs.langchain.com/oss/python/langgraph/case-studies

**Concepts**
- Anthropic, *Building effective agents* - https://www.anthropic.com/engineering/building-effective-agents
- Anthropic, *Effective context engineering for AI agents* (used again in Ch 4) - https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
- Microsoft, *AI agent orchestration patterns* (used in Ch 2) - https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

**Production stories**
- LangChain blog, *Is LangGraph used in production?* - https://blog.langchain.dev/is-langgraph-used-in-production
- LangChain, *Built with LangGraph* - https://langchain.com/built-with-langgraph

**Blogs (third-party, lower authority - read critically)**
- Towards Data Science, *LangChain vs LangGraph: 4 key differences* - https://towardsdatascience.com/langchain-vs-langgraph-4-key-differences-and-when-to-use-each/
- Composio, *LangChain vs LangGraph* - https://composio.dev/blog/langchain-vs-langgraph-which-framework-for-which-agent-workflow

## Files
| File | Concept |
|---|---|
| `topics/01_state_and_nodes.py` | typed state, nodes, START/END, compile, invoke |
| `topics/02_sequential_workflow.py` | plain edges, prompt chaining, `stream` |
| `topics/03_conditional_routing.py` | router function, `add_conditional_edges` |
| `topics/04_reducers.py` | overwrite vs append vs custom reducer |
| `topics/05_loops_and_cycles.py` | cycles, stop conditions, `recursion_limit` |
| `topics/06_llm_inside_a_node.py` | an LLM call as a normal node |
| `project/ticket_triage.py` | route + loop + reducer + LLM, end to end |

## Self-check
1. What does a node return, and who merges it into state?
2. A list in state keeps losing items. What is the most likely cause and the fix?
3. Name the two exits every loop needs. What happens without the second?
4. When would you choose a fixed workflow over a free agent?

## Status
Done: theory, 6 topic scripts, 1 project (all run; topic 6 and the project verified live against Groq).

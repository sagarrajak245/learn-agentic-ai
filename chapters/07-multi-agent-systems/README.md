# Chapter 7 - Multi-agent systems and agent communication

**Goal:** know when a team of agents is worth it, and build a small one that hands over work cleanly, stops in time, and
can be debugged.

## How to use this chapter (about 75 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..07` in order, and try each **BREAK IT**. Topics 01, 03 and 04 matter most.
3. Run `project/claims_team.py` and read the trace it prints.
4. Answer the self-check questions.

Run from the repo root: `python chapters/07-multi-agent-systems/topics/01_one_agent_or_many.py`

No new packages. The topics need no API key. With a key, the project makes 9 LLM calls.

Chapter 2 showed the patterns inside one graph (router, supervisor, parallel). This chapter is about what goes wrong
*between* agents.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Agent** | an LLM loop with its own context, prompt and tools |
| **Multi-agent system** | several of them working on one goal |
| **Subagent** | an agent that is called like a tool and reports back |
| **Handoff** | control moves to another agent and stays there |
| **Contract** | the agreed form of a task and of its report |
| **A2A** | a protocol between agents of different systems |
| **Trace / span** | the record of a whole job / of one step in it |

### Do you need more than one agent?
```text
Can one agent with good tools do it?  ---yes--> one agent. Stop here.
        | no, and you have tested it
        v
Are the steps always the same?        ---yes--> a workflow (chapter 2)
        | no
        v
Does a part need its own context, its own permissions, its own team, or real parallel work?
        |                                                     | no --> improve the tools and the context first
        v yes
split off exactly that part
```

### Three shapes
| Shape | Who decides the next step | Who speaks to the user | Use when |
|---|---|---|---|
| **Pipeline** | nobody, it is fixed | the last agent | the order never changes |
| **Subagents** | the lead | the lead | the work differs per request |
| **Handoff** | the active agent | the active agent | long conversations with specialists |

### Why teams fail
| Problem | What it looks like | Answer | Topic |
|---|---|---|---|
| Missing context | every part is good, together they do not fit | decide shared things first, one writer | 03 |
| Vague task | two agents do the same, nobody does the rest | a task with goal, limits and answer format | 04 |
| Hidden failure | "Done!" with half of the data | status DONE / PARTIAL / FAILED, checked on arrival | 04 |
| No end | polite discussion without progress | several brakes and one shared budget | 06 |
| Wrong suspect | you fix the agent that crashed, not the one that caused it | one trace for all agents | 07 |

### A2A and MCP
| | MCP | A2A |
|---|---|---|
| Connects | an agent and its tools | an agent and another agent |
| You send | a function call with exact arguments | a task in a message |
| The other side | does what you called | decides itself how, and may ask back |
| Typical owner | you, or a tool vendor | another team or company |

Inside one application you usually need neither. Call a function.

### The rule to remember
**Many may read, one writes. And every handover says honestly what is missing.**

### In production (sourced)
- **Anthropic** built its research feature with a lead agent and parallel subagents. It beat a single agent by 90.2% on
  their internal research evaluation, and used about 15 times the tokens of a normal chat. They recommend it for valuable
  tasks with a lot of parallel reading.
- **Cognition** (Devin) warned in 2025 against parallel agents that take actions, because every action carries hidden
  decisions. In 2026 they describe what works for them: additional agents give advice or reviews, while the writing stays
  with one agent.
- **Researchers** studied more than 1,600 traces from 7 frameworks and found 14 ways to fail in three groups: system
  design, misalignment between agents, and missing checks of the result.

Anthropic and Cognition describe their own products. They agree more than their titles suggest: reading in parallel is
fine, writing in parallel is the problem.

## Resources
**Official docs**
- LangChain, multi-agent patterns - https://docs.langchain.com/oss/python/langchain/multi-agent
- A2A specification - https://a2a-protocol.org/latest/specification/
- A2A and MCP - https://a2a-protocol.org/latest/topics/a2a-and-mcp/
- Microsoft, AI agent design patterns - https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns
- OpenTelemetry, traces - https://opentelemetry.io/docs/concepts/signals/traces/

**Engineering articles**
- Anthropic, *How we built our multi-agent research system* - https://www.anthropic.com/engineering/multi-agent-research-system
- Cognition, *Don't build multi-agents* - https://cognition.com/blog/dont-build-multi-agents
- Cognition, *Multi-agents: what's actually working* - https://cognition.com/blog/multi-agents-working

**Research**
- Cemri et al., *Why do multi-agent LLM systems fail?* - https://arxiv.org/abs/2503.13657

## Files
| File | Concept |
|---|---|
| `topics/01_one_agent_or_many.py` | when a team costs less, and when it is only overhead |
| `topics/02_three_team_shapes.py` | pipeline, subagents, and a handoff that stays |
| `topics/03_shared_state_vs_messages.py` | two good agents whose work does not fit together |
| `topics/04_handoff_contracts.py` | honest reports, checked on arrival |
| `topics/05_a2a_vs_mcp.py` | a tiny A2A agent you can read completely |
| `topics/06_loops_and_cost.py` | four brakes against endless discussions |
| `topics/07_tracing_across_agents.py` | find the agent that caused the failure |
| `project/claims_team.py` | a claims team with contracts, one budget, one writer and one trace |

## What the project shows
```text
=== C-2: My box never arrived.
decision: human, 0 euros (order system does not answer)
   order agent    FAILED    order system does not answer
   history agent  DONE      {'earlier_claims': 0}
   policy agent   FAILED    cannot choose a rule without the order
```
One agent fails, and the claim goes to a person with a clear reason. Nobody guesses.

**What it does not do:** the checker compares only amounts of money. A letter with a wrong promise in words ("we will
send you a gift") would pass. Judging text needs an evaluation, which is chapter 8.

## Self-check
1. Name two good reasons and one bad reason to split an agent.
2. What is the difference between a subagent and a handoff, seen by the user?
3. Two agents did good work and the result is broken. What was probably missing in their tasks?
4. Why is PARTIAL more useful than a simple success flag?
5. Each agent may make 10 calls. Why can the job still cost 250 calls?
6. When would you choose A2A instead of MCP?

## Status
Done: theory, 7 topic scripts, 1 project.

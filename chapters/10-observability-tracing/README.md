# Chapter 10 - Observability and tracing

**Goal:** find one bad run among thousands, and see in its trace which step went wrong first.

## How to use this chapter (about 75 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..07` in order, and try each **BREAK IT**. Topics 01, 04 and 07 matter most.
3. Run the project and find its three bugs with the trace viewer, before you look at the code.
4. Optional: make a free Langfuse account and see the same traces there.
5. Answer the self-check questions.

Run from the repo root: `python chapters/10-observability-tracing/topics/01_trace_run_user_ids.py`

One new package, `langfuse`: run `pip install -r requirements.txt` again. No topic needs a key or an account.

Chapter 7 showed the idea of a trace for a team of agents. Here you build a real tracer and connect a real tool.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Trace** | the full story of one request |
| **Span** | one step in it, with start, end and result. Also called run (LangSmith) or observation (Langfuse) |
| **Generation** | a span that calls an LLM |
| **Session / thread** | one conversation, made of several traces |
| **Callback handler** | code that LangChain informs about every step |
| **Masking** | hiding private data before it is saved |
| **Sampling** | keeping only some of the traces |

### Logs, metrics, traces
```text
METRIC  "P95 went from 3 to 8 seconds"                      -> something is wrong        (chapter 9)
TRACE   "in this run, get_order was tried 3 times"          -> where it is wrong         (this chapter)
LOG     "connection refused by 10.0.0.7"                    -> the detail inside one step
EVAL    "this case must work from now on"                   -> it does not come back     (chapter 8)
```

### What to record
| Step | Record | Topic |
|---|---|---|
| Whole run | trace ID, user, tenant, session, app version, question, answer | 01 |
| Every step | name, parent, start, duration, status | 02, 05 |
| LLM call | model asked and answered, tokens, stop reason, prompt version | 03 |
| Tool call | masked arguments, beginning of the result, status | 04 |

### From symptom to cause
| Symptom | Look at | Usual repair |
|---|---|---|
| wrong tool | which tools were offered, their descriptions | clearer descriptions, fewer tools |
| invented fact | is the fact in a tool result? | say what to do if a tool finds nothing |
| endless loop | the RESULT of the repeated call | an error text that helps, plus a limit |
| cut off answer | stop reason "length" | higher limit or shorter task |
| slow run | self time, gaps, stairs | parallel steps, a smaller context, fewer retries |

### The rule to remember
**Read the trace from the top, and stop at the first wrong step. And mask before you save, not later.**

### In production (sourced)
- **Anthropic** writes about its multi-agent research system that "full production tracing" let them find out why agents
  failed. They watch patterns of decisions and interactions, without reading the content of single conversations.
- **W3C** defines the `traceparent` header, so that a trace can continue in another service, even from another company.
- **OpenTelemetry** describes head and tail sampling. Only tail sampling can keep every trace with an error, but it is
  harder to run.

**Langfuse or LangSmith?** Langfuse is open source, and you can run it on your own server for free. LangSmith is the
shortest way if you use LangGraph anyway. Both build on the same callbacks, so changing later is possible.

## Resources
**Official docs**
- Langfuse, data model - https://langfuse.com/docs/observability/data-model
- Langfuse, SDK - https://langfuse.com/docs/observability/sdk/overview
- Langfuse with LangChain - https://langfuse.com/integrations/frameworks/langchain
- Langfuse, masking - https://langfuse.com/docs/observability/features/masking
- LangSmith with LangGraph - https://docs.langchain.com/langsmith/trace-with-langgraph
- LangGraph, observability - https://docs.langchain.com/oss/python/langgraph/observability
- OpenTelemetry, traces - https://opentelemetry.io/docs/concepts/signals/traces/
- OpenTelemetry, sampling - https://opentelemetry.io/docs/concepts/sampling/
- W3C, trace context - https://www.w3.org/TR/trace-context/

**Engineering article**
- Anthropic, *How we built our multi-agent research system* - https://www.anthropic.com/engineering/multi-agent-research-system

## Files
| File | Concept |
|---|---|
| `topics/01_trace_run_user_ids.py` | one trace through two services |
| `topics/02_agent_and_node_names.py` | names for people, and how callbacks work |
| `topics/03_model_and_token_usage.py` | another model answered, and an answer was cut off |
| `topics/04_tool_arguments_and_outcomes.py` | record tool calls without private data |
| `topics/05_latency_and_errors.py` | waterfall, self time and sampling |
| `topics/06_langfuse_and_langsmith.py` | the real Langfuse SDK, offline or with your account |
| `topics/07_debugging_with_traces.py` | wrong tool, hallucination, infinite loop |
| `project/tracer.py` | a tracer for LangGraph in about 100 lines |
| `project/shop_agent.py` | an agent with three bugs |
| `project/trace_viewer.py` | list, filter, tree and hints |

## Try the project
```bash
python chapters/10-observability-tracing/project/shop_agent.py            # 4 runs, 3 bugs
python chapters/10-observability-tracing/project/trace_viewer.py          # the list with hints
python chapters/10-observability-tracing/project/trace_viewer.py <id>     # one trace as a tree
```
The first answer is right. The second and the third sound just as good, and they are wrong. Without traces, only an angry
customer would tell you.

**What it does not do:** the hints are simple rules and can be wrong. One file is fine for learning, but many processes
need a real trace store. And nothing deletes old traces here, which a real system must do.

## Self-check
1. A user complains about yesterday. Which IDs do you need to find the run?
2. A trace ends in the middle, at a call to another service. What is probably missing?
3. Why should you never put an order number into the name of a span?
4. A parent step takes 9 seconds and has a self time of 0. Is it the problem?
5. Name two places, besides the question, where private data gets into a trace.
6. The agent repeats a call 5 times. Why do you look at the tool result first?

## Status
Done: theory, 7 topic scripts, 1 project.

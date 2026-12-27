# Chapter 4 - Context engineering

**Goal:** decide on purpose what the model sees in each call, so that long chats and long agent runs stay correct,
fast and affordable.

## How to use this chapter (about 60 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..07` in order, and try each **BREAK IT**. Topics 02, 04 and 05 matter most.
3. Run `project/long_support_chat.py` and compare the three strategies.
4. Answer the self-check questions.

Run from the repo root: `python chapters/04-context-engineering/topics/01_context_is_not_history.py`

No new packages. No API key is needed: topics 05 and 07 and the project use Groq if a key is set.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Context** | everything the model sees in one call: instructions, tools, facts, documents, history, question |
| **State** | everything your app knows. Context is a small selection from it |
| **Context window** | the most tokens a model can handle in one call, answer included |
| **Token budget** | the limit you set yourself, well below the window |
| **Context rot** | answers get less reliable as the input gets longer |
| **Compaction** | replacing old context with something shorter, such as a summary |

### Why not just send the whole conversation?
| Problem | What happens |
|---|---|
| Cost | every call pays for all old messages again, so the total grows with the square of the turns |
| Quality | long inputs are used less reliably, and facts in the middle are the easiest to miss |
| Stale facts | the old address and the new address are both in the prompt |
| Hard limit | one day the call fails, usually for your most active user |

Full history is fine for short chats. The mistake is having no plan for the long ones.

### Pick the lightest tool that works
| Technique | Keeps | Loses | Extra LLM call | Use when |
|---|---|---|---|---|
| **Select** (01) | what this step needs | nothing, the state still has it | no | always |
| **Trim** (03) | the newest messages | everything older | no | old turns really do not matter |
| **Clear tool results** (04) | the calls and a pointer | raw output, until fetched again | no | agents with many tool calls; try this first |
| **Summarize** (05) | the meaning | details and exact wording | yes | long chats where early turns still matter |
| **Notes / state keys** (project) | exact facts | nothing you chose to store | no | ids, amounts, addresses, decisions |
| **Sub-agent** (Ch 2) | a short result | the path to it | yes | large side tasks such as research |

They combine well. The project uses state keys + cleared tool results + a summary + recent turns.

### The rule to remember
**Exact values go into state, soft meaning goes into the summary, raw data stays outside behind a pointer.**

### Prompt order
Stable text first, changing text last. Providers can then reuse the start of the prompt from a cache. Compacting on
every turn would keep changing that start, so compact rarely and in big steps.

### In production (sourced)
- **Anthropic** describes how Claude Code compacts: it keeps architectural decisions, unresolved bugs and
  implementation details, drops redundant tool outputs, and continues with the summary plus the five most recently
  accessed files. Its sub-agents often return only 1,000 to 2,000 tokens.
- **Manus** calls the cache hit rate the most important metric for a production agent. It uses the file system as
  external context and keeps compression restorable.
- **Microsoft Agent Framework** ships truncation, sliding window, tool-result and summarization strategies that can be
  chained, and treats a tool call and its result as one unit. The feature is marked experimental in Python.

Anthropic and Manus describe their own products. Their numbers are a starting point, not a target for your app.

## Resources
**Official docs**
- LangChain short-term memory (trim, delete, summarize) - https://docs.langchain.com/oss/python/langchain/short-term-memory
- Microsoft Agent Framework, compaction - https://learn.microsoft.com/agent-framework/agents/conversations/compaction
- Groq prompt caching - https://console.groq.com/docs/prompt-caching
- Claude cookbook, context engineering tools - https://platform.claude.com/cookbook/tool-use-context-engineering-context-engineering-tools

**Engineering articles**
- Anthropic, *Effective context engineering for AI agents* - https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Manus, *Lessons from building Manus* - https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

**Research**
- Chroma, *Context Rot* - https://research.trychroma.com/context-rot
- Liu et al., *Lost in the Middle* - https://arxiv.org/abs/2307.03172

## Files
| File | Concept |
|---|---|
| `topics/01_context_is_not_history.py` | state vs context, one context builder per step |
| `topics/02_why_full_history_is_costly.py` | the cost curve, and stale facts |
| `topics/03_trim_the_window.py` | sliding window without breaking tool calls |
| `topics/04_clear_old_tool_results.py` | replace old results with a pointer you can load again |
| `topics/05_summarize_old_turns.py` | compaction in a graph with `RemoveMessage` |
| `topics/06_token_budget.py` | required and optional parts, room for the answer |
| `topics/07_prompt_order_and_caching.py` | stable text first |
| `project/long_support_chat.py` | the same chat played with three strategies |

## What the project shows
```text
strategy   total input  last call  compactions  facts remembered
full            11,681      1,620            0  3/3
window           3,253        137            0  0/3
managed          2,488        263            2  3/3
```
One live run on Groq with `openai/gpt-oss-120b`. Input tokens are estimates, and the managed total includes its two
summary calls. Your numbers will differ a little, because the summary is written by the model.

Be fair to `full`: it also remembered everything, because 12 turns is a short chat. Here it loses on cost only. This
project does not measure context rot; see the Chroma report for that.

## Self-check
1. What is the difference between state and context?
2. A chat grows from 20 to 40 turns with full history. What happens to the total input cost, and why?
3. Why can cutting the history at "the last 6 messages" break an API call?
4. The user changes the delivery address. Why is a state key safer than a summary?
5. Why is a timestamp on the first line of the system prompt expensive?
6. Your summary runs on every turn. Name two things that get worse.

## Status
Done: theory, 7 topic scripts, 1 project.

# Chapter 13 - Token economics

**Goal:** know what one solved task costs, make it cheaper without making it worse, and be sure that no bug can burn your
money over night.

## How to use this chapter (about 75 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..06` in order, and try each **BREAK IT**. Topics 03 and 05 matter most.
3. Run the cost lab, then change the price of a mistake with `--repair`.
4. Answer the self-check questions.

Run from the repo root: `python chapters/13-token-economics/topics/01_where_tokens_go.py`

No API key needed. Only `cost_lab.py --ask` makes a real call.

Chapter 4 made the context smaller, and chapter 9 measured the cost per completed task. Here you decide what to do with
these numbers.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Cached input** | the start of the prompt was seen before, so it is cheaper |
| **Hit rate** | cached input tokens / all input tokens |
| **Router** | chooses the model BEFORE the work |
| **Cascade** | small model first, a check, and the big model only if the check fails |
| **Reservation** | book the worst case before the call, and give back the rest |
| **Ledger** | a table with one line per call: who, why, how much |
| **Batch** | results later (up to a day or more), for a lower price |

### In which order to save
```text
1. measure          which node and which part is the biggest?
2. fewer calls      rules in code, no loops, saved answers
3. less input       short tool results, fewer tools, a shorter prompt
4. cached input     stable text first
5. less output      low reasoning effort, short answers
6. smaller model    only with evals, step by step
7. batch            for everything that can wait
```
Steps 1 to 5 usually keep the quality, but check it with your evals. Step 6 changes it, so it comes late.

### Router or cascade?
| Situation | Choose |
|---|---|
| you can see in the task if it is hard | router |
| code can check the answer (tests, schema, sums) | cascade |
| neither, and mistakes are expensive | the big model for all |
| neither, and mistakes are cheap | the small model for all |

### Common mistakes
| Mistake | Better |
|---|---|
| looking at the price per token | look at the price per SOLVED task, plus repairs |
| optimizing before measuring | one line per call, then the biggest number |
| checking the budget after the call | reserve the worst case before |
| one limit for everything | per task, per user, per day |
| no maximum for the output | always set it, or there is no worst case |
| one saved answer for all users | the user is a part of the key |
| hidden retries of the SDK | switch them off or count them |

### The rule to remember
**The cheapest token is the one you do not send. The most expensive answer is the wrong one.**

### In production (sourced)
- **Manus** calls the cache hit rate the most important metric of a production agent, and reports about 100 input tokens
  for each output token.
- **Groq:** cached input costs 50% less and does not count for the rate limits. Batch costs 50% less too, but the two
  discounts cannot be combined.
- **RouteLLM** (research) reports costs more than 2 times lower in some cases, and **FrugalGPT** (research) up to 98% lower.
  Both are results on benchmarks. Measure your own case before you promise such numbers.

## Resources
**Caching and prices**
- Groq, prompt caching - https://console.groq.com/docs/prompt-caching
- Groq, batch - https://console.groq.com/docs/batch
- Groq, reasoning - https://console.groq.com/docs/reasoning
- Groq, prices of gpt-oss-120b - https://console.groq.com/docs/model/openai/gpt-oss-120b
- Anthropic, prompt caching - https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- OpenAI, prompt caching - https://developers.openai.com/api/docs/guides/prompt-caching

**Routing, research**
- FrugalGPT - https://arxiv.org/abs/2305.05176
- RouteLLM - https://arxiv.org/abs/2406.18665

**Practice**
- Manus, context engineering - https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
- OWASP, unbounded consumption - https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/

## Files
| File | Concept |
|---|---|
| `topics/01_where_tokens_go.py` | cost by node, tokens by part |
| `topics/02_prompt_caching.py` | when a cache saves money, and when it costs money |
| `topics/03_model_routing.py` | the router that loses against "always the big model" |
| `topics/04_cascade.py` | a cascade is only as good as its check |
| `topics/05_budgets_and_limits.py` | 20 parallel calls against one limit |
| `topics/06_cheaper_for_the_same_work.py` | from 78 to 7 dollars with the same model |
| `project/budgeted_llm.py` | one door for all calls: reserve, call, settle, ledger |
| `project/cost_lab.py` | six strategies, compared in tokens and in total cost |

## Try the project
```bash
python chapters/13-token-economics/project/cost_lab.py
python chapters/13-token-economics/project/cost_lab.py --repair 0.02
python chapters/13-token-economics/project/cost_lab.py --ask "Where is my order?"
```
The last strategy has the smallest token bill and by far the biggest total cost. With `--repair 0.02`, another strategy
wins.

**What it does not do:** the quality and token numbers of the lab are invented, only the prices are real (Groq, December
2026). The worst case uses 3 characters per token, which can be too low for code or for languages other than English. And
the ledger is one SQLite file, so several servers would need a shared database.

## Self-check
1. Why can a cache make your bill higher?
2. A router saves 35% of the token cost. What else must you know before you switch it on?
3. Why must the check and the reservation be ONE step?
4. A call ends with a timeout. Do you give the reserved money back?
5. When is a cascade better than a router?
6. Which three levels of limits do you need, and what does each one stop?

## Status
Done: theory, 6 topic scripts, 1 project.

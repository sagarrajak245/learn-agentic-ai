# Chapter 17 - Build your own agent harness

**Goal:** build the program around the model yourself, about 500 lines without a framework, and prove that every part of
it is needed.

## How to use this chapter (about 3 hours)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 03, 05 and 08 matter most.
3. Run the project demo, then read `project/harness/loop.py`. All other files are called from there.
4. Run `evals.py --ablate`, and predict each line first.
5. Answer the self-check questions.

Run from the repo root: `python chapters/17-build-your-harness/topics/01_the_loop.py`

No new packages. The topics, the demo and the evals need no API key.

This chapter connects things that you know: tools (6), memory (5), guardrails (11), budgets (13), crashes (14) and evals
(8, 15). If one of them is new for you, read that chapter first.

## Theory

### What is a harness?
**Agent = model + harness.** The model writes text and asks for tools. Everything else is the harness: the loop, the tools,
the rules, what the model sees, and what happens when something goes wrong. Two products with the same model can be very
different, because the harness is different.

### The words
| Word | Meaning |
|---|---|
| **Loop** | ask the model, run the tools, ask again |
| **Registry** | one list of all tools, with schema, check and kind (read or write) |
| **Permission** | deny, ask or allow, decided by code |
| **Session** | the file with everything that happened |
| **Context** | what the model sees in this round, made from the session |
| **Hook** | a place in the loop where other code can look or stop |
| **Verify** | a check by code when the model says "done" |
| **Ablation** | switch one part off and see what fails |

### One round
```text
session (file) --> context --> [hooks] --> MODEL --> [hooks] --> text? --> verify --> done
   ^                                         |                               |
   |                                    tool call                       problem: goes back to the model
   |                                         v
   +---- result <---- run <---- permission <---- [hooks] <---- clean the arguments
```
The order on the lower line matters: first clean, then check, then run with exactly the same arguments.

### Problem and part
| Problem | Part | Topic |
|---|---|---|
| the model never stops | limits, and an end reason | 01 |
| wrong arguments, invented tools | registry with checks | 02 |
| the model is wrong, or was talked into something | permissions | 03 |
| the history gets too long | context as a view | 04 |
| the program dies in the middle | session file, "started" lines | 05 |
| a new session knows nothing | memory files | 06 |
| tracing, budget and guardrails fill the loop | hooks | 07 |
| "done!", but it is not | verify | 08 |
| nobody knows which part helps | ablation | 08 |

### Prompt or code?
| Write it in the prompt | Write it in the harness |
|---|---|
| how to work, style, where files are | what must never happen |
| it is bad if the model forgets it | it is an accident if the model forgets it |

### Common mistakes
| Mistake | Better |
|---|---|
| the run returns only a text | text plus reason |
| check the raw path, open the real one | clean it once, use it everywhere |
| no rule fits, so go on | no rule fits, so ask |
| ask for everything | allow harmless things, or people click yes without reading |
| after a crash: do the last call again | look first, or use an idempotency key |
| remove all old results | only results of reading tools |
| "you must run the check" in the prompt | the harness runs the check |
| add parts for ever | one eval per part, ablate again with a new model |

### The rule to remember
**The model suggests. The harness decides, remembers and checks.**

### Do you have to build this yourself?
To understand agents: yes, once. For a product, look first at a finished harness:
- **Claude Agent SDK**: tools, loop and context management of Claude Code as a library
- **Deep Agents** (LangChain): planning, files, subagents and memory
- **OpenAI Agents SDK**: agents, handoffs, guardrails and tracing

You still write the parts that are about YOUR product: tools, permissions, the final check and the evals.

### In production (sourced)
- **Claude Code**: rules are evaluated in the order deny, ask, allow. The documentation says that they are enforced by
  Claude Code and not by the model, and that memory files are context and not enforced configuration.
- **Codex** (OpenAI): the old prompt is always an exact prefix of the new one, so that the prompt cache works. If the
  context gets too long, the conversation is compacted.
- **Anthropic**, for work over many sessions: a list of features in a file, one feature per session, and clear notes for
  the next session. One problem that this solves: the agent says too early that everything is done.
- **Manus**: old content can leave the context if it can be restored, for example when the path or URL stays. Failed
  actions stay in the context, because the model learns from them.
- **mini-swe-agent**: about 100 lines for the agent, and its README reports more than 74 % on SWE-bench verified. A good
  model needs less harness than you think. So measure before you add something.

## Resources
**Start here**
- Thorsten Ball (Amp), how to build an agent - https://ampcode.com/notes/how-to-build-an-agent
- LangChain, the anatomy of an agent harness - https://www.langchain.com/blog/the-anatomy-of-an-agent-harness
- Anthropic, building effective agents - https://www.anthropic.com/engineering/building-effective-agents

**How real harnesses work**
- OpenAI, unrolling the Codex agent loop - https://openai.com/index/unrolling-the-codex-agent-loop/
- OpenAI, harness engineering - https://openai.com/index/harness-engineering/
- Anthropic, harnesses for long-running agents - https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Claude Code, how it works - https://code.claude.com/docs/en/how-claude-code-works
- Manus, context engineering - https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
- mini-swe-agent, a very small one to read - https://github.com/SWE-agent/mini-swe-agent

**The parts**
- Anthropic, writing tools for agents - https://www.anthropic.com/engineering/writing-tools-for-agents
- Anthropic, context engineering - https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Claude Code, permissions - https://code.claude.com/docs/en/permissions
- Claude Code, hooks - https://code.claude.com/docs/en/hooks
- Claude Code, memory - https://code.claude.com/docs/en/memory
- HumanLayer, 12-factor agents - https://github.com/humanlayer/12-factor-agents

**Finished harnesses**
- Claude Agent SDK - https://code.claude.com/docs/en/agent-sdk/overview
- Deep Agents - https://docs.langchain.com/oss/python/deepagents/overview
- OpenAI Agents SDK - https://openai.github.io/openai-agents-python/

## Files
| File | Concept |
|---|---|
| `topics/01_the_loop.py` | four ways to end |
| `topics/02_tool_registry.py` | schema and checks from a normal function |
| `topics/03_permissions.py` | deny, ask, allow, and the trick with `..` |
| `topics/04_context_is_a_view.py` | remove old results, keep the cache |
| `topics/05_session_and_resume.py` | was the email sent or not? |
| `topics/06_memory_files.py` | a small index, details on demand |
| `topics/07_hooks.py` | fail closed, fail open |
| `topics/08_verify_and_ablate.py` | check "done", and find useless parts |
| `project/harness/` | the harness: loop, tools, permissions, context, session, hooks, models |
| `project/shop.py` | the agent: its tools, rules, instructions and final check |
| `project/run.py` | the terminal program and the demo |
| `project/evals.py` | 10 cases, and the ablation |

## Try the project
An office assistant works with the files of a small snack shop. First without a key:
```bash
python chapters/17-build-your-harness/project/run.py
python chapters/17-build-your-harness/project/evals.py
python chapters/17-build-your-harness/project/evals.py --ablate
```
Then with a real model (`GROQ_API_KEY` in `.env`). You are the person who approves:
```bash
python chapters/17-build-your-harness/project/run.py --session s1 "Chili peanuts cost 2.60 euros from today."
python chapters/17-build-your-harness/project/run.py --session s1 --trace
```
And the crash. The first command dies directly after the email, the second one continues:
```bash
python chapters/17-build-your-harness/project/run.py --session s2 --crash-after send_email "Send an email to priya@example.com: new crisps are on the way."
python chapters/17-build-your-harness/project/run.py --session s2
```
Look into `project/runs/s2/`: `session.jsonl` is what the program knows, `trace.jsonl` is for you. To start from zero,
delete the folder `project/runs/`.

**Extensions:** (1) give `send_email` an idempotency key (chapter 14), so that nobody has to look after a crash; (2) detect
a circle of two calls, A B A B; (3) add a tool that starts a second harness with its own context for a small question.

**What it does not do:** the tools run in the same process, there is no sandbox. That is fine here, because no tool runs
code or commands. If you add one, put it into a container (chapters 6 and 16). Two programs must not use the same session
at the same time, there is no lock. The marker finds only copied text. A saved note is in the system text of all later
sessions, and one line can be an instruction too, so read a note before you say yes. And there is no summary of old
messages: if removing old results is not enough, the run ends with `context_full`.

## Self-check
1. Why does the loop return a reason and not only a text?
2. The rule says "deny policy.md", and still the file was changed. What was probably forgotten?
3. The program died during a tool call. When may you simply repeat it, and when not?
4. Why does the harness never remove the result of `send_email` from the context?
5. Which rules belong into the prompt, and which into the permissions?
6. Your guardrail hook has a bug and throws an exception. What should happen? And if it is the tracing hook?
7. You switch a part off, and all evals are still green. What are the two possible reasons?

## Status
Done: theory, 8 topic scripts, 1 project.

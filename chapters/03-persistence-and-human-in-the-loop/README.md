# Chapter 3 - Persistence, durability and human-in-the-loop

**Goal:** build a run that can stop for any reason (a crash, a deploy, a person who answers tomorrow) and continue
without losing work or repeating anything dangerous.

## How to use this chapter (about 60 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..06` in order, and try each **BREAK IT**. Topics 03, 05 and 06 matter most.
3. Do the crash demo in `project/refund_agent.py`.
4. Answer the self-check questions.

Run from the repo root: `python chapters/03-persistence-and-human-in-the-loop/topics/01_checkpoints_and_threads.py`

Already installed the requirements for an earlier chapter? Run `pip install -r requirements.txt` again: this chapter
adds the SQLite checkpointer. No API key is needed. Only the project calls an LLM, and it has a fake fallback.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Checkpoint** | a saved copy of the state, written after each step |
| **Checkpointer** | where checkpoints go: memory (tests), SQLite (local), Postgres (production) |
| **Thread** | one conversation or job, named by `thread_id`. Same id = continue |
| **Interrupt** | a pause inside a node that waits for outside input |
| **Resume** | `Command(resume=answer)` after an interrupt, or `invoke(None, config)` after a crash |
| **Durable execution** | completed work is kept, so a run can continue later |

### What happens when...
| Situation | What LangGraph does | What you must do |
|---|---|---|
| A node raises an error | keeps earlier checkpoints, and the results of parallel nodes that succeeded | call `invoke(None, config)` to continue |
| The server restarts | nothing by itself; the state is safe in the database | have a worker find unfinished threads and resume them (Ch 14) |
| The user returns tomorrow | loads the thread and waits at the same interrupt | store the `thread_id`, and check who owns it |
| The process dies in the middle of a node | runs that **whole node** again | make its side effects idempotent |

### The one rule to remember
**Checkpoints are saved between nodes, never inside one.** So a node can run more than once, both after a crash and
after an interrupt. Three habits follow:
1. Put nothing dangerous above `interrupt()`; keep the approval and the action in separate nodes.
2. One important side effect per node.
3. Send a stable idempotency key with every side effect.

### Durability modes
You choose when checkpoints are written: `graph.invoke(..., durability=...)`.
| Mode | When it saves | Trade-off |
|---|---|---|
| `"exit"` | only when the run ends or stops | fastest; a process crash loses the steps in between |
| `"async"` (default) | in the background, during the next step | fast; small risk of losing the latest checkpoint |
| `"sync"` | before the next step starts | slowest; safest. The project uses this |

### When a human should approve
Gate actions that are hard to undo, cost money, or speak to customers. Let small, reversible ones pass by rule: the
project auto-approves refunds up to 50. Too many approvals teach people to click "yes" without reading.

### In production (sourced)
- **AWS** describes a healthcare prior-authorization workflow with several agents, a human review step and a final
  submission in one fault-tolerant function, using callbacks for reviews that take hours or days.
- **Microsoft** documents agents whose completed LLM calls are not repeated after a failure, and shows a workflow that
  is checkpointed while it waits for a person.
- **Akka** makes the point behind the second row of the table above: saved state alone is not enough, something has to
  restart the work.

These are vendors describing their own platforms. The ideas carry over to LangGraph; the products differ.

## Resources
**Official docs**
- Persistence - https://docs.langchain.com/oss/python/langgraph/persistence
- Checkpointers (history, replay, fault tolerance, durability) - https://docs.langchain.com/oss/python/langgraph/checkpointers
- Interrupts - https://docs.langchain.com/oss/python/langgraph/interrupts
- Human-in-the-loop for LangChain agents - https://docs.langchain.com/oss/python/langchain/human-in-the-loop

**Engineering articles**
- AWS, *Building fault-tolerant multi-agent AI workflows* - https://aws.amazon.com/blogs/compute/building-fault-tolerant-multi-agent-ai-workflows-with-aws-lambda-durable-functions/
- Microsoft, *Durable Task for AI agents* - https://learn.microsoft.com/azure/durable-task/sdks/durable-task-for-ai-agents
- Microsoft, *Building AI agents that wait for humans* - https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/building-ai-agents-that-wait-for-humans/4496310
- Akka, *An agent fails mid-task* - https://akka.io/guides/agent-fails-mid-task
- Akka, *An agent waits for a human* - https://akka.io/guides/agent-waits-for-a-human
- Inngest, *Durable execution for AI agents* - https://www.inngest.com/blog/durable-execution-key-to-harnessing-ai-agents

## Files
| File | Concept |
|---|---|
| `topics/01_checkpoints_and_threads.py` | state that survives in a file, one thread per job |
| `topics/02_state_history_and_time_travel.py` | inspect every step, fix the past, continue from there |
| `topics/03_interrupt_and_resume.py` | pause and resume, and why the node restarts from line 1 |
| `topics/04_approval_gate.py` | approve / edit / reject, with a safe default |
| `topics/05_crash_and_resume.py` | retry vs resume; finished parallel work is kept |
| `topics/06_side_effects_and_idempotency.py` | how a resume can charge twice, and the fix |
| `project/refund_agent.py` | all of it, across real process restarts |

## The crash demo
```text
python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py start A-100
python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py approve A-100 --by priya --crash
python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py status A-100
python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py resume A-100
```
The process is killed after the money moves but before LangGraph can record it. After `resume`:
```text
log   : order loaded -> LLM assessment made -> approved by priya -> refund: already paid earlier, nothing sent -> customer notified
ledger: [('refund:A-100', 900)]
```
One LLM call, one approval, one payment. Use `reset` to start over.

## Self-check
1. A node sends an email and then calls `interrupt()`. How many emails go out, and why?
2. What is the difference between `invoke(None, config)` and `invoke({...}, config)` on a thread that crashed?
3. Three parallel nodes, one fails. What runs again on resume?
4. Why is `uuid4()` inside the node a bad idempotency key?
5. The server restarted. Who restarts the unfinished runs?

## Status
Done: theory, 6 topic scripts, 1 project.

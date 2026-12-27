# Chapter 14 - Reliable execution

**Goal:** your agent may die at any moment, and still every job is finished, nobody is paid twice, and nothing gets lost
silently.

## How to use this chapter (about 2 hours)
1. Read the theory below (10 min).
2. Run and read `topics/01..09` in order, and try each **BREAK IT**. Topics 01, 04 and 08 matter most.
3. Run the demo, then start the server and two workers yourself, and kill one with Ctrl+C.
4. Answer the self-check questions.

Run from the repo root: `python chapters/14-reliable-execution/topics/01_idempotency.py`

New packages (`fastapi`, `uvicorn`, `httpx`): run `pip install -r requirements.txt` once more. No API key needed. Only
`worker.py --live` calls a real model.

The ideas are older than LLMs. But agents need them more than others: they run for minutes, they call many services, and
their actions cost money.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Idempotent** | doing it twice has the same effect as doing it once |
| **At least once** | the queue repeats a job until it is confirmed, so it can come twice |
| **ACK** | "done, you can forget this job" |
| **Lease** | the job is yours for some seconds, then somebody else may take it |
| **Fencing token** | a number that tells the storage which worker is the newest |
| **Dead-letter queue** | the jobs that never work, for people |
| **Compensation** | an action that makes a finished step good again |

### The question to ask after every line
**"What if the process dies right here?"**
```text
pay the money
      <-- dies here: paid, but nobody knows. The next worker pays again, if there is no idempotency key
save "paid"
      <-- dies here: fine, the next worker continues with the letter
send the email
```

### Problem and tool
| Problem | Tool | Topic |
|---|---|---|
| the same request comes twice | idempotency key | 01 |
| a short error | retry with backoff and jitter | 02 |
| a long error | circuit breaker | 03 |
| the work takes minutes, or the worker dies | queue, ACK after the work, lease | 04 |
| a job that never works | dead-letter queue | 05 |
| two workers change the same thing | one statement, version, or lock | 06 |
| database and message must fit together | outbox | 07 |
| several companies, no common transaction | saga | 08 |
| the user wants to see something | SSE with saved events | 09 |

### The path of a job in the project
```text
browser --POST--> server.py --> jobs.db <-- worker.py (1, 2, 3 ...) --> payment company, LLM, email
   ^                               |
   +-------- SSE: saved events ----+
```

### Common mistakes
| Mistake | Better |
|---|---|
| a random key for every try | one key for one intention |
| ACK before the work | ACK after the work, plus idempotency |
| retries in the SDK, in the code and in the queue | retry in one layer |
| retrying a 400 | only errors that can go away |
| a lease shorter than the work | longer, or renew it |
| a dead-letter queue that nobody reads | an alarm and an owner |
| the job lives in the web request | the page can be closed, the job goes on |

### The rule to remember
**Exactly once does not exist. At least once plus idempotency is what you build.**

### Do you have to build this yourself?
For one step list like here, a table is enough. For long processes with many branches, look at an engine for durable
execution, for example Temporal. It saves every step and replays the code after a crash, and it still asks you for
idempotent activities. LangGraph checkpoints (chapter 3) save the state of the graph too, but they do not restart a dead
process: you still need a queue and a worker.

### In production (sourced)
- **Stripe** saves the first answer for each idempotency key, also a 500 error, and refuses the same key with other
  content. Keys can be removed after 24 hours.
- **AWS** describes how retries multiply: five layers with three tries each increase the load on the database 243 times.
  Their advice is to retry in one place.
- **Microsoft** says that the steps of a compensation should be idempotent, because the compensation can fail too.

## Resources
**Retries and idempotency**
- Stripe, idempotent requests - https://docs.stripe.com/api/idempotent_requests
- AWS, making retries safe - https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/
- AWS, timeouts, retries, backoff - https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
- Groq, rate limits - https://console.groq.com/docs/rate-limits

**Patterns**
- Microsoft, circuit breaker - https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
- Microsoft, compensating transaction - https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction
- Microsoft, saga - https://learn.microsoft.com/en-us/azure/architecture/patterns/saga
- Transactional outbox - https://microservices.io/patterns/data/transactional-outbox.html
- Martin Kleppmann, distributed locking - https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html

**Tools**
- Redis Streams - https://redis.io/docs/latest/develop/data-types/streams/
- AWS SQS, dead-letter queues - https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- PostgreSQL, SELECT with SKIP LOCKED - https://www.postgresql.org/docs/current/sql-select.html
- Temporal, activities - https://docs.temporal.io/activities
- FastAPI - https://fastapi.tiangolo.com/
- MDN, server-sent events - https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events

## Files
| File | Concept |
|---|---|
| `topics/01_idempotency.py` | the server side of a key: four rules |
| `topics/02_retries_with_backoff.py` | 200 clients come back at once, or not |
| `topics/03_circuit_breaker.py` | stop calling a service that is down |
| `topics/04_queue_and_ack.py` | when to say ACK, and how long a lease should be |
| `topics/05_dead_letter_queue.py` | poison messages, repair, send back |
| `topics/06_locks_and_concurrency.py` | lost updates, versions, fencing |
| `topics/07_transactional_outbox.py` | save and send without a gap |
| `topics/08_saga.py` | cancel the flight if the payment fails |
| `topics/09_progress_streaming.py` | SSE and the reconnect |
| `project/store.py` | queue, saved steps, events, dead letters |
| `project/outside.py` | the fake payment company and email service |
| `project/worker.py` | works step by step, and can be killed |
| `project/server.py` | FastAPI: accept, state, live events |
| `project/demo.py` | breaks everything and checks the facts |

## Try the project
First the demo, it needs about 20 seconds:
```bash
python chapters/14-reliable-execution/project/demo.py
```
Then by hand. Terminal 1:
```bash
python chapters/14-reliable-execution/project/server.py
```
Open http://127.0.0.1:8014/docs, choose `POST /refunds`, "Try it out", and send a refund for `A-100` with a key of at least
8 characters. Send it a second time: you get the same job. Then, in terminal 2:
```bash
python chapters/14-reliable-execution/project/worker.py --crash-after pay
python chapters/14-reliable-execution/project/worker.py
```
The second worker waits until the lease of the first one is over (20 seconds), and then continues after the payment. To
start from zero, stop everything and delete the two `.db` files in the project folder.

**What it does not do:** there is no login, anybody can read every job (chapter 12). SQLite is the queue, which is good for
one machine. With several servers, use Postgres, or Redis Streams as the queue. The project has no circuit breaker. And if
a job dies for good after the payment, a person has to decide: there is no automatic compensation.

## Self-check
1. Why must the key and the action be saved in one transaction?
2. A worker dies after paying and before saving. What exactly happens next, and why is it safe?
3. Your lease is 30 seconds and an LLM call needs 40. What goes wrong?
4. Why do you need jitter if you already have backoff?
5. When do you need an outbox, and when not?
6. In a saga, why do you put the email at the end?
7. The user closes the browser. What happens to the job, and what if they come back?

## Status
Done: theory, 9 topic scripts, 1 project.

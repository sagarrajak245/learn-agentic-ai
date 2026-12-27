# Chapter 9 - Monitoring

**Goal:** see how your agent does with real users, and notice a problem before the users tell you.

## How to use this chapter (about 60 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..07` in order, and try each **BREAK IT**. Topics 01, 02 and 06 matter most.
3. Run the project and find out why version v2 must go back, although its customers look happy.
4. Answer the self-check questions.

Run from the repo root: `python chapters/09-monitoring/topics/01_latency_percentiles.py`

No new packages and no API key needed. The data is made up, so you see every problem at once.

**Evaluation or monitoring?** Evaluation (chapter 8) asks *before* the release: does it work on my cases? Monitoring asks
*after* the release: does it work for real users, now? You need both. Real failures from here become new cases there.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Metric** | a number over time, for example P95 latency |
| **Trace** | the full story of one run (chapter 7) |
| **Percentile** | P95 = 95% of the runs are at or below this value |
| **SLO** | the goal you promise yourself, for example 95% good ends |
| **Error budget** | what may fail without breaking the goal |
| **Alert** | a message that a person must act now or soon |

A metric tells you **that** something is wrong. A trace tells you **why**.

### The seven numbers
| Number | Question | If it gets worse, look at | Topic |
|---|---|---|---|
| P50 / P95 / P99 latency | How long do people wait? | the slowest step, number of steps | 01 |
| Success and failure rate | How do the tasks end? | type of task, version | 02 |
| Tokens per run | Where does the context grow? | big tool results | 03 |
| Cost per completed task | What does one solved task cost? | failures, not only the token price | 04 |
| Tool failure rate | Which tool is ill? | the kind of failure | 05 |
| Retry rate | What are the retries hiding? | the system behind the tool | 06 |
| Human intervention rate | How often must people help or repair? | reasons, corrections, come-backs | 07 |

### How a good alert looks
```text
Are users hurt now?   ---yes--> PAGE:   wake somebody up
        | no
        v
Will it hurt soon?    ---yes--> TICKET: look at it tomorrow
        | no
        v
Only show it on the dashboard. No alert.
```
Every alert needs a limit, a minimum number of runs, and a sentence that says what to do.

### Common mistakes
| Mistake | Better |
|---|---|
| looking at the average | percentiles, and the number of runs behind them |
| averaging the P95 of several servers | combine the raw data, then calculate |
| counting HTTP 200 as success | count how the task really ended |
| saving only the good runs | record in `finally` |
| saving questions and answers "just in case" | numbers only, content only on purpose and protected |
| an alert for everything | few alerts, each with an action |

### The rule to remember
**Measure how tasks end, not how servers feel. And a hidden retry is a hidden problem.**

### In production (sourced)
- **Google's SRE book** names four golden signals: latency, traffic, errors and saturation. It says to keep the latency of
  failed requests apart from successful ones, and that every page should be actionable.
- **Intercom** charges for its agent per resolution. If the customer writes again within 48 hours of the first answer, the
  resolution is taken back. So "solved" is decided later, by the customer.
- **Amazon** describes a system with five layers and three retries in each: the load on the database can grow 243 times.
  Their practice is to retry at a single point.
- **OpenTelemetry** works on common names for the metrics of LLM applications. They are still marked as "Development", so
  they can change. Its instrumentations should not record the content of messages by default.

## Resources
**Books and official docs**
- Google SRE book, monitoring distributed systems - https://sre.google/sre-book/monitoring-distributed-systems/
- Google SRE book, service level objectives - https://sre.google/sre-book/service-level-objectives/
- Prometheus, histograms and summaries - https://prometheus.io/docs/practices/histograms/
- OpenTelemetry, conventions for GenAI - https://github.com/open-telemetry/semantic-conventions-genai
- LangChain, messages and token usage - https://docs.langchain.com/oss/python/langchain/messages
- Groq, model page with prices - https://console.groq.com/docs/model/openai/gpt-oss-120b

**Engineering articles**
- Amazon, *Timeouts, retries and backoff with jitter* - https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter
- Intercom, what counts as a resolution - https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions

## Files
| File | Concept |
|---|---|
| `topics/01_latency_percentiles.py` | why averages lie, and why crashes make a chart look better |
| `topics/02_success_and_failure_rate.py` | 99.5% HTTP 200, and refunds that fail |
| `topics/03_token_consumption.py` | one big tool result is paid again and again |
| `topics/04_cost_per_completed_task.py` | the cheap model that is expensive |
| `topics/05_tool_failure_rate.py` | the tool that never "fails" does the most damage |
| `topics/06_retry_frequency.py` | users see 100%, the system gets worse every day |
| `topics/07_human_intervention_rate.py` | the number for the marketing slide, and the real one |
| `project/shop_agent.py` | an agent that records every run, also the crashed ones |
| `project/dashboard.py` | numbers per version, and alerts with an action |

## Try the project
```bash
python chapters/09-monitoring/project/shop_agent.py      # 400 simulated runs per version
python chapters/09-monitoring/project/dashboard.py       # numbers and alerts
python chapters/09-monitoring/project/shop_agent.py --live 3    # optional: 3 real runs, about 6 LLM calls
```
Look at the two versions. The good end is about the same, so no customer complains. But v2 waits, repeats and pays much
more: its tool fails in 3 of 10 attempts, and only the retries hide it.

**From our own live run:** of 3 real runs, one worked (21 seconds), one lost the connection, and one hit the rate limit of
the free plan. Without the recorder we would only have seen "Sorry, something went wrong".

**What it does not do:** one file on one computer is fine for learning. A real system sends the numbers to a monitoring
service, checks them all the time, and compares with last week. Chapter 16 shows how such a service is deployed.

## Self-check
1. Your average latency gets better after a release. Name one bad reason for that.
2. Two servers report their P95. How do you get the P95 of both together?
3. The success rate is 100% and the retry rate doubled. Is everything fine?
4. Why divide the cost by completed tasks and not by calls?
5. When is a task really "resolved"?
6. What is wrong with the alert "CPU is at 80%"?

## Status
Done: theory, 7 topic scripts, 1 project.

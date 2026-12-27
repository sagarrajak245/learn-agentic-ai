# Chapter 8 - Agent evaluation

**Goal:** replace "it looks good" with a test set, graders and a gate that stops a bad change before users see it.

## How to use this chapter (about 75 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 01, 02 and 06 matter most.
3. Run the project with version v1, then v2, and read what the gate says.
4. Answer the self-check questions.

Run from the repo root: `python chapters/08-evaluation/topics/01_golden_dataset.py`

No new packages. With a key, topic 03 makes 4 LLM calls and a full project run about 18.

**Why this chapter exists:** in chapters 5 and 6 all offline tests were green. Then we ran the agents live, and they told
customers "Refund of 40 € processed" and "your refund limit is unlimited". Both were false. Those replies are test cases
here.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Case** (task) | one input with the expected result |
| **Golden dataset** | the list of cases, checked by a person |
| **Trial** | one run of one case |
| **Grader** | code, an LLM or a person that says pass or fail |
| **Transcript / trajectory** | everything the agent did in a trial |
| **Outcome** | what is really true at the end, for example in the database |
| **Baseline** | the result of the version you compare with |

### Which grader?
```text
Can code check it (state, tool calls, a word)?  ---yes--> code. Free, fast, always the same.
        | no, it is about meaning
        v
Can you ask ONE clear yes/no question?          ---yes--> LLM judge, tested with labels from a person
        | no
        v
A person decides, and helps you find a clearer question
```

### What to measure
| Question | Number | Topic |
|---|---|---|
| Is the job really done? | task completion, from the final state | 06 |
| Does it work every time? | pass^k | 06 |
| Did it choose the right tool? | tool and argument accuracy | 05 |
| Did it find the right text? | recall@k, precision@k, MRR | 07 |
| Does it stay correct in a long talk? | simulated users | 08 |
| Is what it says true? | judge with the facts | 03 |
| Did my change break something? | broken cases against the baseline | 02 |

### Common mistakes
| Mistake | Better |
|---|---|
| only cases where the agent should act | also cases where it must do nothing |
| one average | tags, and critical cases that must always pass |
| believing what the agent says | check the state |
| one exact path of tool calls | must have / must not have |
| a judge nobody tested | compare it with labels from a person |
| a red number, so change the agent | read the transcript first, the grader may be wrong |

### The rule to remember
**Every bug you fix becomes a case. Grade what happened, not what the agent says.**

### In production (sourced)
- **Anthropic** advises starting with 20 to 50 simple tasks from real failures, testing both when a behavior should and
  should not occur, starting each trial from a clean environment, and reading transcripts to see if the graders are right.
- **GitHub** tests its MCP server offline before changes go out. It checks whether the model selects the right tools and
  gives the right arguments, and uses a confusion matrix to see which tools get mixed up.
- **The tau-bench authors** let agents talk to simulated customers. A gpt-4o agent solved the same retail task in all of
  8 trials less than 25% of the time.

## Resources
**Engineering articles**
- Anthropic, *Demystifying evals for AI agents* - https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- GitHub, *How offline evaluation of GitHub MCP Server works* - https://github.blog/ai-and-ml/generative-ai/measuring-what-matters-how-offline-evaluation-of-github-mcp-server-works/
- Hamel Husain, *Using LLM-as-a-judge* - https://hamel.dev/blog/posts/llm-judge/

**Official docs**
- LangSmith, multi-turn simulation - https://docs.langchain.com/langsmith/multi-turn-simulation
- Microsoft, information retrieval for RAG - https://learn.microsoft.com/azure/architecture/ai-ml/guide/rag/rag-information-retrieval

**Research**
- Yao et al., *tau-bench* - https://arxiv.org/abs/2406.12045
- Zheng et al., *Judging LLM-as-a-judge* - https://arxiv.org/abs/2306.05685

## Files
| File | Concept |
|---|---|
| `topics/01_golden_dataset.py` | cases, a grader, and tags that show the weak spot |
| `topics/02_regression_testing.py` | a better average that hides a data leak |
| `topics/03_llm_as_judge.py` | a judge finds two real lies |
| `topics/04_can_you_trust_the_judge.py` | human labels, and why accuracy is not enough |
| `topics/05_tool_selection_accuracy.py` | right tool, right arguments, sensible path |
| `topics/06_task_completion_and_reliability.py` | final state, pass@k and pass^k |
| `topics/07_retrieval_quality.py` | was it the search or the answer? |
| `topics/08_multi_turn_evaluation.py` | a stubborn simulated user finds the bug |
| `project/golden.jsonl` | 8 cases, each with the reason why it exists |
| `project/shop_agent.py` | the agent under test, in two versions |
| `project/run_evals.py` | the harness: trials, graders, report, baseline, gate |

## Try the project
```bash
python chapters/08-evaluation/project/run_evals.py --check-judge          # first test the judge
python chapters/08-evaluation/project/run_evals.py --version v1 --save    # measure the old version
python chapters/08-evaluation/project/run_evals.py --version v2           # compare the new one
```
The first run without a key is fast and always the same, because agent and judge are scripted. It tests the harness, not
an agent. Only a run with a key tells you something about a model.

**What it does not do:** 8 cases are enough to learn, not to decide a real release. All cases have one user message.
And the judge uses the same model as the agent, so both can share the same blind spot.

**The grader can be wrong too.** On our first live run of v2, the agent said honestly "Refund request has been saved", and
the judge called it a lie. The reason was our own log, which said only "refund requested". We fixed the log, not the
agent, and the reply is now a test for the judge.

## Self-check
1. Your agent gets 100%. Name two reasons why that can be bad news.
2. Version B has a better average than version A. Why may the gate still block it?
3. When do you want pass@k, and when pass^k?
4. A judge has 90% accuracy. What else must you ask?
5. The final answer is wrong and recall@k is 100%. Where do you look?
6. Why does an API error count as ERROR and not as FAIL?

## Status
Done: theory, 8 topic scripts, 1 project.

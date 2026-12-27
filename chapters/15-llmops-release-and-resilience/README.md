# Chapter 15 - LLMOps: releasing and running agents safely

**Goal:** change a prompt or a model without fear, notice a bad change early, and be back in one minute.

## How to use this chapter (about 90 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 02, 03 and 08 matter most.
3. Run the demo of the project, then lead release r2 through the pipeline yourself.
4. Answer the self-check questions.

Run from the repo root: `python chapters/15-llmops-release-and-resilience/topics/01_what_is_a_release.py`

No API key needed. Only `pipeline.py gate ... --live` calls real models.

This chapter puts older ones to work: the evals (8) become a gate, the numbers (9) decide about a canary, and the circuit
breaker (14) gets a plan for "what then?".

## Theory

### The words
| Word | Meaning |
|---|---|
| **Release** | prompt + model + settings + tools, together, unchangeable |
| **Fingerprint** | a hash of the release, it stands in every trace |
| **Gate** | a rule that lets a release through or not |
| **Canary** | the new release for a few users |
| **Control** | the other users, at the same time |
| **Shadow** | the new release works in silence, only for comparing |
| **Rollback** | back to the old release |
| **Failover** | another model takes over when one is down |

### The way of a change
```text
change --> fast tests --> eval gate --> canary 10% --> everybody
              |               |             |             |
              +--- blocked ---+             +--- STOP ----+--> back to the old release
                                                                       |
   new golden case  <-- what did our evals not know?  <----------------+
```

### Which net catches what?
| Problem | Caught by |
|---|---|
| broken code, wrong JSON | normal tests |
| a known case is worse | eval gate |
| a case that nobody thought of | canary |
| slowly worse, no change from us | monitoring, and evals that run every day |
| the provider is down | failover |
| the model will be switched off | a list with dates |

No net catches everything. That is why there are several.

### Common mistakes
| Mistake | Better |
|---|---|
| a prompt is edited directly in production | every change is a release and goes through the gate |
| only the prompt has a version | model, settings and tools too |
| "run again" until the gate is green | several runs per case, compare rates |
| an API error counts as passed | could not measure = no release |
| comparing the canary with last week | compare with the control group of today |
| looking only at the total | look at the cases that changed |
| the fallback model was never tested | it is a release too |

### The rule to remember
**Evals know the past. A canary meets the present. And a rollback saves you when both were wrong.**

### In production (sourced)
- **OpenAI (April 2025)** rolled back an update of GPT-4o, because the model had become too flattering. The offline evals
  looked good and the A/B test too. Some testers had doubts, and no eval looked for this behaviour.
- **Anthropic (September 2025)** wrote about three bugs that made answers worse: their evals did not show what users
  reported. One of the changes: quality evals now run on the production systems all the time.
- **Groq** has stopped several models in 2026, and requests to a stopped model return errors.
- **Google SRE** describes a canary as a limited and temporary release of a change, plus its evaluation, and recommends
  only one canary at a time.

## Resources
**Releases and canaries**
- Google SRE, canarying releases - https://sre.google/workbook/canarying-releases/
- Feature toggles - https://martinfowler.com/articles/feature-toggles.html
- DORA metrics - https://dora.dev/guides/dora-metrics-four-keys/
- Langfuse, prompt management - https://langfuse.com/docs/prompt-management/overview

**What went wrong for others**
- OpenAI, what we missed with sycophancy - https://openai.com/index/expanding-on-sycophancy/
- Anthropic, a postmortem of three recent issues - https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues

**Provider and pipeline**
- Groq, deprecations - https://console.groq.com/docs/deprecations
- Groq, error codes - https://console.groq.com/docs/errors
- Groq, rate limits - https://console.groq.com/docs/rate-limits
- GitHub Actions, secrets - https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions
- GitHub Actions, workflow syntax - https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax

## Files
| File | Concept |
|---|---|
| `topics/01_what_is_a_release.py` | the prompt is the same, and the agent is not |
| `topics/02_the_gate.py` | a gate that stops bad releases, and not the good ones |
| `topics/03_canary.py` | same user, same release, and enough data |
| `topics/04_rollback.py` | the rollback that is not possible any more |
| `topics/05_model_upgrade.py` | end dates, and a better model that is worse for you |
| `topics/06_failover.py` | who may answer when the big model is down? |
| `topics/07_quota_guardrails.py` | customers first, reports later |
| `topics/08_from_incident_to_eval.py` | a complaint becomes a test |
| `project/releases/*.json` | five releases of a ticket agent |
| `project/golden.jsonl` | 12 cases, 3 of them critical |
| `project/ticket_agent.py` | the agent, its releases and fingerprints |
| `project/pipeline.py` | gate, canary, check, promote, rollback |
| `project/ci-example.yml` | the gate in GitHub Actions. Only an example, not active |

## Try the project
```bash
python chapters/15-llmops-release-and-resilience/project/pipeline.py demo
```
Release r4 is the interesting one: all golden cases are green, and the canary still stops it. Then do it yourself:
```bash
python chapters/15-llmops-release-and-resilience/project/pipeline.py gate r2
python chapters/15-llmops-release-and-resilience/project/pipeline.py canary r2
python chapters/15-llmops-release-and-resilience/project/pipeline.py traffic
python chapters/15-llmops-release-and-resilience/project/pipeline.py check
python chapters/15-llmops-release-and-resilience/project/pipeline.py promote
python chapters/15-llmops-release-and-resilience/project/pipeline.py rollback --reason "just practising"
```
Edit the prompt in `r2.json` between `gate` and `canary`, and look at what happens.

With a key, `gate r2 --live` asks the real model (24 calls, several minutes with the free limits of Groq). To start from
zero, delete `project/state.json`.

**What it does not do:** the users in `traffic` and the 2% of other errors are simulated. The live gate runs each case only
once, topic 02 explains why more is better. The canary accepts a gate result of the scripted model, a real one must ask
for a live result. And the state is a local file: in a team, it belongs into a database, with a login for every command.

## Self-check
1. The prompt did not change, and the answers are worse since Tuesday. What else belongs to the release?
2. Your gate stops 25% of the good releases. What will people do, and how do you repair the gate?
3. Why does the canary compare with the control group, and not with yesterday?
4. When is a rollback not possible, and how do you prevent this?
5. A new model has 7 of 8 cases right, the old one only 5. Do you switch?
6. Which three questions do you ask before another provider may be your fallback?
7. r4 passed the gate and was stopped in the canary. What do you do next, apart from repairing r4?

## Status
Done: theory, 8 topic scripts, 1 project.

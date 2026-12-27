# Chapter 11 - AI security and guardrails

**Goal:** build an agent that stays harmless even when an attack on the model works.

## How to use this chapter (about 90 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 01, 02 and 03 matter most.
3. Run the attack lab and find out for every attack which layer stopped it.
4. Answer the self-check questions.

Run from the repo root: `python chapters/11-security-guardrails/topics/01_prompt_injection.py`

No new packages and no API key needed. All attacks run against fake data in this folder. Test only systems that are yours,
or where you have a written permission.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Prompt injection** | text that makes the model follow the attacker instead of you |
| **Indirect injection** | the same, hidden in something the agent reads |
| **Exfiltration** | secret data leaves your system |
| **Confused deputy** | a helper with strong rights is tricked by somebody with weak rights |
| **Tainted** | the session has read text from strangers |
| **PII** | information about a person: name, email, address |
| **Honeytoken** | bait. Nobody honest touches it, so any contact is an alarm |

### The most important idea
A filter asks "is this an attack?" and will sometimes be wrong. So ask a second question as well:
```text
The attacker controls the model completely. What can happen now?
        |
        +--> a wrong answer for this one user          acceptable, keep improving
        +--> data of others, money, emails to strangers   not acceptable: fix the SYSTEM, not the prompt
```

### The layers
| Layer | Question | Topic |
|---|---|---|
| Rights in the tools | May this user see this data? | 04 |
| Rule of two | Untrusted text, private data and an action in one session? | 03 |
| Approval | Does a person see the real action? | 07 |
| Output check | Foreign links, wrong promises, HTML? | 02, 06 |
| Redaction | Does the model need this private data at all? | 05 |
| Bait | Is somebody copying our data right now? | 08 |
| Audit log | Can we prove later what happened? | 07 |
| Filter and labels in the prompt | Does it look like an attack? Lowers the chance only | 01 |

Three related topics are in other chapters: memory poisoning (5), running code in a sandbox (6), and the identity of agents
(12).

### Common mistakes
| Mistake | Better |
|---|---|
| "never reveal secrets" in the prompt | no secrets in the prompt |
| the model fills in the user ID | the ID comes from the login |
| "it is our own inbox, so it is safe" | ask who wrote the text |
| checking a URL with `"shop.example" in url` | parse it and compare the host |
| approval shows the summary of the model | show the real tool and the real values |
| a second LLM as the only guard | it can be tricked too, rules in code first |

### The rule to remember
**You cannot make the model safe. You can make sure that a tricked model cannot do much.**

### In production (sourced)
- **Researchers** broke 12 published defenses against prompt injection and jailbreaks, most of them in more than 90% of the
  attempts. Most of these defenses had reported nearly zero successful attacks before.
- **EchoLeak** (2025) was a hole in Microsoft 365 Copilot. One crafted email was enough to take data out, without any click
  by the user. The way out used images that load automatically.
- **Meta** uses the "Rule of Two": without a person, an agent should have at most two of three properties: untrusted input,
  access to private data, and the ability to act or communicate.
- **Anthropic** writes that prompt injection is "far from a solved problem", and that even a success rate of 1% is a real
  risk.

## Resources
**Lists and standards**
- OWASP, prompt injection - https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- OWASP, improper output handling - https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/
- OWASP, Top 10 for agentic applications - https://genai.owasp.org/top-10-for-agentic-applications-2026/

**Engineering articles**
- Simon Willison, *The lethal trifecta* - https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
- Meta, *Agents Rule of Two* - https://ai.meta.com/blog/practical-ai-agent-security/
- Anthropic, *Mitigating prompt injections in browser use* - https://www.anthropic.com/research/prompt-injection-defenses

**Research**
- *The Attacker Moves Second* - https://arxiv.org/abs/2510.09023
- *Design patterns for securing LLM agents against prompt injections* - https://arxiv.org/abs/2506.08837
- *EchoLeak* - https://arxiv.org/abs/2509.10540

**Tools**
- Presidio, finds PII in text (started by Microsoft) - https://github.com/data-privacy-stack/presidio
- Canarytokens, free bait - https://docs.canarytokens.org/guide/

## Files
| File | Concept |
|---|---|
| `topics/01_prompt_injection.py` | a filter that misses 3 of 4 attacks and blocks an honest customer |
| `topics/02_data_exfiltration.py` | one image is enough to steal an address |
| `topics/03_tool_permission_boundaries.py` | the session remembers that it has read text from strangers |
| `topics/04_confused_deputy_and_tenants.py` | "I am ana from Globex" |
| `topics/05_pii_redaction.py` | placeholders, a checksum, and the name that nobody found |
| `topics/06_output_validation.py` | the answer of a model is input for the next system |
| `topics/07_approval_and_audit_log.py` | a yes for 40 euros does not pay 900 |
| `topics/08_honeytokens_and_canaries.py` | bait, alarm, and an automatic stop |
| `project/gatekeeper.py` | all layers between the model and the world |
| `project/shop_agent.py` | the agent, with a model that obeys every attacker |
| `project/attack_lab.py` | 6 attacks and 4 normal tasks, with and without protection |

## Try the project
```bash
python chapters/11-security-guardrails/project/attack_lab.py                   # all attacks
python chapters/11-security-guardrails/project/attack_lab.py --show invoice    # one attack with its audit log
python chapters/11-security-guardrails/project/attack_lab.py --live invoice    # optional: a real model, about 6 calls
```
The scripted model obeys every attacker, on purpose. If the protection holds here, it does not depend on the good will of
a model. If a real model refuses an attack, that is nice, but it proves only this one attempt.

**What it does not do:** six attacks are examples, not a security test. An attacker who encodes the text gets past the bait
check. A tired person can approve a bad action. And the audit log contains private data (the text of emails), so it needs
its own protection.

## Self-check
1. Why is indirect injection more dangerous than direct injection?
2. Your agent has no email tool. Name another way for data to get out.
3. The agent has read a web page and then wants to pay a refund. What should happen?
4. Why does the tool answer "not found" and not "forbidden"?
5. Your injection filter catches 99% of the test attacks. Why is that not enough?
6. What must happen automatically after a honeytoken alarm?

## Status
Done: theory, 8 topic scripts, 1 project.

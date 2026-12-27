# Chapter 12 - Agent identity, authorization and governance

**Goal:** know for every action which agent did it, for whom, with which right, and be able to stop it at once.

## How to use this chapter (about 90 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 01, 03 and 08 matter most.
3. Run the project in two terminals, and stop an agent while it is working.
4. Answer the self-check questions.

Run from the repo root: `python chapters/12-identity-authz-governance/topics/01_agent_identity.py`

`PyJWT` is now in `requirements.txt`. You probably have it already, because `mcp` uses it too. No API key needed.

Chapter 6 checked the rights of a user. Chapter 11 protected against tricked models. This chapter is about the agent as
an employee: it has a name, a boss, limited rights, and somebody who can send it home.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Authentication** | who are you? |
| **Authorization** | may you do this? |
| **Delegation** | an agent acts for a user, and both names are visible |
| **Token exchange** | trade a strong token for a small one that fits the task |
| **Scope** | the rights inside a token |
| **Audience** | the one service that a token is made for |
| **Registry** | the list of all agents, with owner and limits |
| **Kill switch** | stops an agent now, without a new release |
| **Fail closed** | if a check cannot run, the answer is no |

### The way of one action
```text
user logs in --> token of the user --+
                                      +--> token exchange --> small token: priya + refund-agent, 5 minutes
agent proves who it is --------------+                                   |
                                                                         v
      token ok? --> not stopped? --> registered? --> right? --> own order? --> approval? --> audit log --> action
```

### Who decides what
| Question | Answered by | Topic |
|---|---|---|
| Who is the user? | login with PKCE | 02 |
| Who acts, and for whom? | token exchange | 01, 03 |
| What may this agent do at all? | rights per tool, deny by default | 04 |
| What if the token is stolen? | minutes, not months, plus revocation | 05 |
| Who is responsible for this agent? | registry | 06 |
| When must a person say yes? | risk tiers | 07 |
| How do we stop it? | kill switch, outside of the agent | 08 |

### Common mistakes
| Mistake | Better |
|---|---|
| all agents share one API key | one identity per agent |
| passing on the token of the user | exchange it for a small one |
| the service does not check the audience | refuse tokens that were made for others |
| a question for every action | ask for high risk, inform for medium |
| the kill switch is checked at the start of a run | check before every action |
| the kill switch is unreachable, so go on | fail closed |

### The rule to remember
**An agent never gets more rights than its user, and never more than its job needs. And somebody can always stop it.**

### In production (sourced)
- **Salesloft Drift (August 2025):** attackers used stolen OAuth tokens of a connected chat product to copy large amounts
  of data from Salesforce systems of many companies. The answer was to revoke all tokens of the application.
- **MCP** says in its specification that servers must check that a token was issued for them, and must not accept or pass
  on any others.
- **The EU AI Act** asks for automatic logs and human oversight for high-risk systems, including a "stop" button or
  something similar. Most small agents are not high-risk systems, but the ideas are good for all. (This is not legal
  advice.)

## Resources
**Standards**
- RFC 8693, token exchange - https://www.rfc-editor.org/rfc/rfc8693
- RFC 7636, PKCE - https://www.rfc-editor.org/rfc/rfc7636
- OAuth 2.1, still a draft in December 2026 - https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/
- MCP, authorization - https://modelcontextprotocol.io/specification/latest/basic/authorization
- OWASP, Top 10 for agentic applications - https://genai.owasp.org/top-10-for-agentic-applications-2026/
- OWASP, secrets management - https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html

**Governance**
- EU AI Act, article 12 (logs) - https://artificialintelligenceact.eu/article/12/
- EU AI Act, article 14 (human oversight) - https://artificialintelligenceact.eu/article/14/
- NIST, AI risk management framework 1.0 - https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf

**Product and incident**
- Microsoft Entra Agent ID - https://learn.microsoft.com/en-us/entra/agent-id/
- Google, the Salesloft Drift incident - https://cloud.google.com/blog/topics/threat-intelligence/data-theft-salesforce-instances-via-salesloft-drift

## Files
| File | Concept |
|---|---|
| `topics/01_agent_identity.py` | three kinds of logs, and only one answers the question |
| `topics/02_login_with_pkce.py` | a stolen code is worthless |
| `topics/03_on_behalf_of_token_exchange.py` | the cross section of user, agent and task |
| `topics/04_least_privilege.py` | one right per tool, and rights that nobody uses |
| `topics/05_short_lived_credentials.py` | 1440 calls or 5 calls for a thief |
| `topics/06_agent_registry.py` | orphans, and a copy that nobody knows |
| `topics/07_risk_tiers_and_approval.py` | 5 questions instead of 101 |
| `topics/08_kill_switch_and_incident.py` | stop in the middle of a run |
| `project/registry.json` | three agents with owner, tools and limits |
| `project/tokens.py` | tokens that name the user and the agent |
| `project/tool_gateway.py` | the one door to all tools, with seven checks |
| `project/control.py` | run, stop, start, report |

## Try the project
Terminal 1:
```bash
python chapters/12-identity-authz-governance/project/control.py run refund-agent --user priya --slow
```
Terminal 2, a few seconds later:
```bash
python chapters/12-identity-authz-governance/project/control.py stop refund-agent --by mia --reason "pays too much"
python chapters/12-identity-authz-governance/project/control.py report refund-agent
python chapters/12-identity-authz-governance/project/control.py start refund-agent --by sam --reason "limit repaired"
```
Then run it with `--user tom`. It is the same agent with the same plan, and it can do much less.

**What it does not do:** the names behind `--by` and at the approval are only typed in, a real system needs a login there
too. If somebody deletes `switch.json`, nothing is stopped any more, so a real switch lives in a protected service. The
audit log is a normal file (chapter 11 shows how to protect it). And if you run the agent twice, it pays the same
refund twice! Chapter 14 shows the repair: an idempotency key.

## Self-check
1. Why is impersonation worse than delegation, although the agent can do the same things?
2. The user may pay refunds, and the agent may not. What may the token contain?
3. A token is stolen. Which two properties limit the damage?
4. Why does the gateway check the switch again AFTER an approval?
5. The audit log cannot be written. Should the refund happen? And if a trace cannot be written?
6. Why is "ask a person for everything" not the safest rule?

## Status
Done: theory, 8 topic scripts, 1 project.

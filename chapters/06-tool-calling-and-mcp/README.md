# Chapter 6 - Tool calling, MCP and agent-computer interfaces

**Goal:** give an agent tools that it uses correctly, that fail safely, and that cannot do more than the user is allowed
to do.

## How to use this chapter (about 90 min)
1. Read the theory below (10 min).
2. Run and read `topics/01..08` in order, and try each **BREAK IT**. Topics 04, 06 and 07 matter most.
3. Read `project/shop_server.py`, then `project/agent.py`, and run the agent.
4. Answer the self-check questions.

Run from the repo root: `python chapters/06-tool-calling-and-mcp/topics/01_tool_calling_loop.py`

Run `pip install -r requirements.txt` again: this chapter adds the MCP SDK. No API key is needed. With a key, the project
demo makes about 12 requests, and free Groq accounts have a daily limit.

## Theory

### The words
| Word | Meaning |
|---|---|
| **Tool call** | the model's written request to run a function. Your code decides if and how it runs |
| **JSON Schema** | the standard description of the shape of data, used for tool arguments and structured output |
| **Agent-computer interface** | everything the model uses to act: tool names, descriptions, results, errors. Design it like a UI |
| **MCP** | a standard for how apps find and call tools |
| **Host / client / server** | the app with the model / its connection / the program that offers the tools |
| **Authentication** | who are you? |
| **Authorization** | may you do this action on this object? |
| **Sandbox** | a place where code can run without reaching your files or network |

### The path of a tool call
```text
model writes a call -> known tool? -> arguments valid? -> user allowed? -> person approves? -> run with a timeout
                                                                                                    |
model reads the result <- clean and shorten <- error turned into useful text <----------------------+
```
Every arrow is a place where a demo works and production fails.

### Which way of giving tools?
| Way | Use when |
|---|---|
| **Normal function in your app** | only your own agent needs it. Simplest, start here |
| **MCP server, stdio** | several apps on one machine need it, or somebody else already wrote it |
| **MCP server, HTTP** | several users or teams share it. Needs real authentication |
| **Code execution** | many small steps or large data. Powerful, and needs a real sandbox |

### Who is responsible for what in MCP?
| Side | Decides |
|---|---|
| **Server** | what the *user* may do: identity, ownership, limits. It must not trust the agent |
| **Host** | what the *model* may do for the user: allowed tools, approvals, timeouts, steps |

You need both. The server cannot know that a web page tricked the model, and the host cannot know who owns an order.

### Three rules to remember
1. **The model proposes, your code runs it.** So every check belongs in code, not in the prompt.
2. **A timeout means "I do not know", not "it failed".**
3. **Never take the model's word that something was done.** Record what really happened.

### In production (sourced)
- **Anthropic** advises few tools built around a goal (`schedule_event` instead of `list_users` + `list_events` +
  `create_event`) and errors that say how to fix the call. Claude Code limits a tool response to 25,000 tokens by default.
- **Anthropic** also reports that searching for tools, instead of loading all definitions, cut tokens by 85% in its
  example, and raised Opus 4's accuracy on its MCP tests from 49% to 74%.
- **Claude Code's sandbox** uses file and network isolation together, because one without the other can be escaped. In
  internal use it reduced permission prompts by 84%.
- **The MCP project** states that tool annotations are hints: clients must not trust them unless they trust the server.

These numbers come from the vendor's own tests.

## Resources
**Official docs**
- MCP Python SDK v2, what is new - https://py.sdk.modelcontextprotocol.io/whats-new/
- MCP security best practices - https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices
- MCP tool annotations - https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/
- Groq, local tool calling - https://console.groq.com/docs/tool-use/local-tool-calling
- Groq, structured outputs - https://console.groq.com/docs/structured-outputs
- OWASP, authorization cheat sheet - https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html

**Engineering articles**
- Anthropic, *Writing tools for agents* - https://www.anthropic.com/engineering/writing-tools-for-agents
- Anthropic, *Advanced tool use* - https://www.anthropic.com/engineering/advanced-tool-use
- Anthropic, *Code execution with MCP* - https://www.anthropic.com/engineering/code-execution-with-mcp
- Anthropic, *Claude Code sandboxing* - https://www.anthropic.com/engineering/claude-code-sandboxing
- AWS, *Timeouts, retries and backoff with jitter* - https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/

Many MCP tutorials still show version 1 of the Python SDK. If you see `FastMCP` or `ClientSession`, check the date.

## Files
| File | Concept |
|---|---|
| `topics/01_tool_calling_loop.py` | the agent loop by hand, with a step limit |
| `topics/02_structured_output.py` | a schema for the answer, and one retry with the error |
| `topics/03_tool_selection.py` | good descriptions, and showing only a few tools |
| `topics/04_validate_arguments_and_results.py` | shape vs business rules, useful errors, short results |
| `topics/05_timeouts_and_retries.py` | what is safe to retry, and the payment that happened anyway |
| `topics/06_authentication_vs_authorization.py` | role and ownership checks on every call |
| `topics/07_mcp_server_and_client.py` | a complete MCP server and client in one file |
| `topics/08_sandboxed_execution.py` | a first layer for running code, and why it is not a sandbox yet |
| `project/shop_server.py` | MCP server with identity, ownership and limits |
| `project/agent.py` | LangGraph agent with allowed tools, approval, timeout and a receipt |

## Try the project
```text
python chapters/06-tool-calling-and-mcp/project/agent.py
python chapters/06-tool-calling-and-mcp/project/agent.py --user priya --role customer "Where is A-100?"
python chapters/06-tool-calling-and-mcp/project/agent.py --user sam --role support "Refund 40 euros for order A-100"
```
The last one stops and asks you to approve.

### What went wrong in the first version
Customers had no refund tool, which is correct. A customer asked for a refund, and on a live run the model answered:
**"Refund of 40 € processed for order A-300."** No refund tool was called and no money moved. Three changes:

| Change | Why |
|---|---|
| a `request_refund` tool that says "nothing was paid yet" | the model has something true to report |
| a prompt rule: say it is done only if a tool result says so | helps, but it is only a wish |
| `agent.py` prints the real changes itself | works even when the model is wrong |

Missing permission protects your data. It does not stop the model from talking.

## Self-check
1. Who runs a tool: the model, the provider, or you?
2. A reply matches the schema perfectly. What can still be wrong?
3. A refund call timed out. Why is a retry dangerous, and what makes it safe?
4. Why is `user_id` a bad tool argument?
5. A server marks its tool as read-only. Can you skip the approval?
6. A sandbox blocks the network but not the files, and the output goes back to the model. What can go wrong?

## Status
Done: theory, 8 topic scripts, 1 project (server + agent).

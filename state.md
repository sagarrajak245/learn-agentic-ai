status: ACTIVE
summary: Level-1 learning repo for production-grade agentic AI (LangGraph main). Revision/upskilling for an experienced (2 yrs) agent builder, not a beginner.
project: D:\python projects\agents-practise\agent-practice-level-1 (git init on main, nothing committed yet)

## Setup facts
- Python 3.11.2 venv at .venv (per-folder venvs; level-2 and build-my-mcp are separate folders)
- LLM keys via .env (XAI_API_KEY / GROQ_API_KEY / GOOGLE_API_KEY, all blank). "grok" may mean xAI Grok or Groq: UNKNOWN, ask.
- 18 chapter folders in chapters/ (see chapters/README.md for order)

## Learning method (user decision, apply to EVERY chapter)
Each chapter folder = README.md + topics/ + project/.
1. Chapter README = how to use the chapter + THEORY first:
   - short definition per topic, why/when to use it (e.g. LangGraph vs LangChain, when LangGraph)
   - production-grade examples of how real products use it (e.g. Spotify/GitHub-style agents) - only claims that can be sourced
   - curated resource links: Anthropic, Microsoft, GitHub, official docs, plus a few Medium/Substack/HN pieces. Links must be web-verified, never invented.
2. Every code file starts with a short "fundamentals" comment block: what concept, why, resources to read.
3. topics/: small functions / tiny scripts to see each concept work. Comment every part in plain language (10th-grade readable, assumes basic LangChain/LangGraph knowledge).
4. project/: one small, simple project per chapter tying it together, commented step by step ("this part does X").
5. Where tiny functions don't fit a chapter, skip topics/ and go straight to a small project.
Order inside a chapter: theory -> small functions -> project -> next chapter.
Before each chapter: agree what to learn and what to build.

## Schedule
- Today (~3 hours): chapters 1-4 (langgraph-fundamentals, orchestration-patterns, persistence-and-human-in-the-loop, context-engineering), one at a time.

## Open questions
- Project language: user said "TypeScript" once, but the repo/venv is Python and they also said "Python script". Assumed Python unless told otherwise.
- Grok = xAI or Groq?
- Commit style: per-chapter commits on a feature branch vs main (ask before first commit).

## Decisions (2026-12-05)
- Python only. LLM = Groq, model openai/gpt-oss-120b (LLM_PROVIDER=groq in .env). GROQ_API_KEY is set; live calls verified.
- Commits OK per chapter on branch `chapters` (initial commit on main).
- Known: langchain-groq + gpt-oss has reported issues with with_structured_output (strict param) and tool_choice; test in Ch 6, fall back to groq SDK.
- Scripts must run offline (fake replies) when no key.
- Versions: langgraph 1.2.25, langchain-core 1.9.1, langchain-groq 1.2.1.

## Progress
- Ch 1 DONE and committed (README theory + 6 topics + ticket_triage project, verified live).

## Progress (cont.)
- Ch 2 DONE (7 topics + research_brief project, verified offline and live).

## Next session
Chapter 3 (persistence-and-human-in-the-loop): checkpointing (SqliteSaver), interrupts + approval, durable resume, failure mid-node. Then Ch 4 context-engineering. NOTE: user has an uncommitted personal edit in ch1 topics/01_state_and_nodes.py - never commit it unasked; run git diff before every commit.

"""
CHAPTER 9 PROJECT, part 1 - A shop agent that records what it does

Every run writes ONE line to runs.jsonl: how long, how many tokens, which tools, how it ended.

Design choices to notice:
  * Raw facts are saved (tokens, milliseconds), not results (dollars, percentiles). You can calculate new numbers later.
  * No question, no answer and no customer id is saved. Metrics do not need personal data.
  * The line is written in `finally`, so a crash is recorded too. Otherwise the worst runs are missing.
  * If the recorder itself fails, the customer still gets the answer.
  * The OUTCOME is decided by code, by comparing the answer with the order. The agent is not asked.
  * The clock is a parameter. With the simulated clock, 800 runs with timeouts take no real time.

Two versions:
  v1  the tool returns the status of the order
  v2  "small improvement": the tool returns the complete order history, and it is slower and fails more often

Run:
  python project/shop_agent.py            simulate 400 runs of v1 and 400 runs of v2 (no key needed)
  python project/shop_agent.py --live 3   3 real runs of v1 on Groq (about 6 LLM calls)
"""
import argparse
import json
import os
import random
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

RUNS = Path(__file__).parent / "runs.jsonl"
MAX_STEPS, MAX_ATTEMPTS = 4, 3
ORDERS = {"A-100": "delayed, arrives Friday", "A-300": "delivered on Monday"}
FACT = {"A-100": "friday", "A-300": "monday"}  # the word a correct answer must contain
PROMPT = "You are the assistant of a snack shop. Look up the order, then answer in one sentence with status and day."
TOOL = {"type": "function", "function": {
    "name": "get_order", "description": "Get the status of one order. The id looks like A-100.",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}}}


class SimulatedClock:
    """Time that only moves when we say so."""

    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class RealClock:
    now, sleep = staticmethod(time.perf_counter), staticmethod(time.sleep)


# ---------------------------------------------------------------- MODEL AND TOOL
def scripted_model(messages: list, clock, rng: random.Random) -> AIMessage:
    size = sum(len(m.content) for m in messages) // 4 + 100  # rough number of tokens, only for the simulation
    clock.sleep(rng.uniform(0.4, 1.2) + size / 5000)
    if rng.random() < 0.004:
        raise ConnectionError("model API down")
    usage = {"input_tokens": size, "output_tokens": 60, "total_tokens": size + 60}
    if isinstance(messages[-1], ToolMessage):
        answer = messages[-1].content.split(" | ")[0]
        return AIMessage(f"Your order: {answer}.", usage_metadata=usage)
    call = {"name": "get_order", "args": {"order_id": messages[-1].content.split()[-1]}, "id": "1"}
    return AIMessage("", tool_calls=[call], usage_metadata=usage)


def groq_model(messages: list, clock, rng) -> AIMessage:
    from langchain_groq import ChatGroq

    # max_retries=0: hidden retries inside a library would be missing in our numbers
    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0, max_retries=0)
    return llm.bind_tools([TOOL]).invoke(messages)


def get_order(order_id: str, version: str, clock, rng: random.Random, live: bool) -> str:
    if not live:  # the simulated order system
        clock.sleep(rng.uniform(0.1, 0.3))
        if rng.random() < (0.02 if version == "v1" else 0.30):
            clock.sleep(2)
            raise TimeoutError
    if order_id not in ORDERS:
        return "ERROR unknown order"
    history = " | " + "2026-12-01 packed in warehouse 7; " * 120 if version == "v2" else ""
    return ORDERS[order_id] + history


# ---------------------------------------------------------------- THE AGENT, WITH MEASUREMENTS
def call_tool(call: dict, record: dict, version: str, clock, rng, live: bool) -> str | None:
    """Tries up to MAX_ATTEMPTS times. Every attempt is recorded. None means: it failed every time."""
    if call["name"] != "get_order":
        record["tools"].append({"name": "unknown tool", "attempt": 1, "ms": 0, "result": "unknown"})
        return "ERROR this tool does not exist"
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start, output = clock.now(), None
        try:
            output = get_order(call["args"].get("order_id", ""), version, clock, rng, live)
            result = "bad arguments" if output.startswith("ERROR") else "ok"
        except TimeoutError:
            result = "timeout"
        ms = round((clock.now() - start) * 1000)
        record["tools"].append({"name": "get_order", "attempt": attempt, "ms": ms, "result": result})
        if output is not None:
            return output
        clock.sleep(0.2 * 2 ** attempt * rng.uniform(0.5, 1.5))  # wait longer each time, with jitter
    return None


def run(order_id: str, version: str, clock, rng: random.Random, live: bool = False) -> str:
    name = os.getenv("LLM_MODEL", "openai/gpt-oss-120b") if live else "scripted"
    record = {"run_id": uuid.uuid4().hex[:8], "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "version": version, "model": name, "outcome": "error", "ms": 0, "llm": [], "tools": []}
    model = groq_model if live else scripted_model
    messages, begin = [SystemMessage(PROMPT), HumanMessage(f"Where is my order {order_id}")], clock.now()
    try:
        for _ in range(MAX_STEPS):
            start = clock.now()
            reply = model(messages, clock, rng)
            usage = reply.usage_metadata or {}
            record["llm"].append({
                "ms": round((clock.now() - start) * 1000), "in": usage.get("input_tokens", 0),
                "cached": (usage.get("input_token_details") or {}).get("cache_read", 0) or 0,
                "out": usage.get("output_tokens", 0)})
            messages.append(reply)
            if not reply.tool_calls:
                fact = FACT.get(order_id)  # without a fact we cannot check the answer, and we say so
                right = fact is not None and fact in reply.content.lower()
                record["outcome"] = "resolved" if right else "wrong" if fact else "unknown"
                return reply.content
            for call in reply.tool_calls:
                output = call_tool(call, record, version, clock, rng, live)
                if output is None:
                    record["outcome"] = "escalated"
                    return "I cannot reach the order system. A colleague will answer you."
                messages.append(ToolMessage(output, tool_call_id=call["id"]))
        record["outcome"] = "gave up"
        return "I could not solve this. A colleague will answer you."
    except Exception as e:  # model API down, rate limit
        record["error"] = type(e).__name__  # only the type: messages can contain private data
        return "Sorry, something went wrong. Please try again later."
    finally:
        record["ms"] = round((clock.now() - begin) * 1000)
        save(record)


def save(record: dict) -> None:
    try:
        with RUNS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError as e:  # monitoring must never break the product
        print("WARNING run not recorded:", type(e).__name__, file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description="Shop agent that records its runs")
    parser.add_argument("--live", type=int, metavar="N", help="N real runs of v1 on Groq")
    args = parser.parse_args()
    if args.live is not None:
        if args.live < 1:
            parser.error("--live needs a number above 0")
        if not os.getenv("GROQ_API_KEY"):
            parser.error("--live needs GROQ_API_KEY in .env")
        for i in range(args.live):
            print(run(list(ORDERS)[i % len(ORDERS)], "v1", RealClock(), random.Random(), live=True))
    else:
        RUNS.unlink(missing_ok=True)  # the simulation always starts with an empty file
        rng = random.Random(9)
        for version in ("v1", "v2"):
            for _ in range(400):
                run(rng.choice(list(ORDERS)), version, SimulatedClock(), rng)
    print(f"recorded in {RUNS.name}. Now run dashboard.py")


if __name__ == "__main__":
    main()

# BREAK IT: move save(record) from `finally` to the line before `return reply.content`. Run the simulation and the
# dashboard again: the good end is 100% now, because all bad runs are missing.

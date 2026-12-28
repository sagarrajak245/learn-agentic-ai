"""
FUNDAMENTALS - The context is a view, the log is the truth

The model remembers nothing. In every round, the harness builds the complete input again: system text, notes, history.
So keep two things apart:
  LOG      everything that happened. Lines are only added
  CONTEXT  what the model gets in THIS round. It is made from the log, and may be shorter

The cheapest way to make it shorter: replace old tool results by a note. The CALL stays, so the model knows that it can
ask again. Do this only for tools that read. If "email sent" disappears, the model may send it again.
(Chapter 4 has the other way: a summary, written by a model. It costs a call and can lose facts.)

Remove rarely, but then a lot. Each removal changes old text, and the prompt cache only works up to the first change
(chapter 13).

Read first:
  - Anthropic, context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
  - Manus, lessons: https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

Run:  python topics/04_context_is_a_view.py
"""
import _common  # noqa: F401

LIMIT = 1000  # tokens
READS = {"read_file"}
NOTE = "[removed, call the tool again if you need it]"


def tokens(messages: list[dict]) -> int:
    return sum(len(str(m)) for m in messages) // 4


def build(log: list[dict], removed: set[int], target: float = 0.5) -> list[dict]:
    """`removed` has the positions that are replaced already. It stays between the rounds."""
    def view():
        return [{**m, "text": NOTE} if i in removed else m for i, m in enumerate(log)]

    if tokens(view()) > LIMIT:
        old = [i for i, m in enumerate(log) if m.get("tool") in READS and i not in removed]
        for i in old[:-1]:  # the newest result stays
            removed.add(i)
            if tokens(view()) <= LIMIT * target:
                break
    return view()


def same_beginning(a: list[dict], b: list[dict]) -> int:
    """How many messages the cache can use again."""
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


if __name__ == "__main__":
    log = [{"role": "user", "text": "Compare all price lists, and tell Tom about it."}]
    removed: set[int] = set()
    before: list[dict] = []
    for step in range(1, 13):
        name, result = ("send_email", "sent to tom") if step == 3 else ("read_file", f"list {step}: " + "x" * 600)
        log += [{"role": "call", "text": f"{name} {step}"}, {"role": "tool", "tool": name, "text": result}]
        context = build(log, removed)
        print(f"round {step:2}: log {tokens(log):5} tokens, context {tokens(context):4}, "
              f"from the cache: {same_beginning(before, context):2} of {len(context):2} messages, removed {len(removed)}")
        before = context
    print("the model still knows:", [m["text"] for m in context if m.get("tool") == "send_email"])

# BREAK IT: call build(log, removed, target=1.0), so only the minimum is removed. From round 7 on, old text changes in
# EVERY round, and the cache helps much less. Then add "send_email" to READS: the model does not know about the email.
